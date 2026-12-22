"""
image_processor.py

Deterministic OpenCV HSV water segmentation -- no trained neural network.
Three color masks target different water appearances (clear, turbid,
shadowed), combined and morphologically cleaned, then contoured.
"""

import base64

import cv2
import numpy as np

from backend import config


def process_flood_image(image_bytes: bytes):
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image -- unsupported format or corrupt file.")

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    mask_clear = cv2.inRange(hsv, np.array(config.HSV_CLEAR_LOWER), np.array(config.HSV_CLEAR_UPPER))
    mask_turbid = cv2.inRange(hsv, np.array(config.HSV_TURBID_LOWER), np.array(config.HSV_TURBID_UPPER))
    mask_dark = cv2.inRange(hsv, np.array(config.HSV_DARK_LOWER), np.array(config.HSV_DARK_UPPER))

    combined = cv2.bitwise_or(cv2.bitwise_or(mask_clear, mask_turbid), mask_dark)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    cleaned = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    overlay = img.copy()
    cv2.drawContours(overlay, contours, -1, config.OVERLAY_CONTOUR_COLOR_BGR, config.OVERLAY_CONTOUR_THICKNESS)

    total_pixels = cleaned.shape[0] * cleaned.shape[1]
    water_pixels = int(np.count_nonzero(cleaned))
    flood_extent_pct = round((water_pixels / total_pixels) * 100, 1) if total_pixels > 0 else 0.0

    success, buffer = cv2.imencode(".png", overlay)
    if not success:
        raise ValueError("Failed to encode overlay image.")
    overlay_base64 = base64.b64encode(buffer).decode("utf-8")

    return {
        "flood_extent_pct": flood_extent_pct,
        "risk_rating": _risk_rating(flood_extent_pct),
        "overlay_image_base64": overlay_base64,
        "water_pixels": water_pixels,
        "total_pixels": total_pixels,
        "contour_count": len(contours),
    }


def _risk_rating(extent_pct: float) -> str:
    if extent_pct >= config.RISK_HIGH_THRESHOLD_PCT:
        return "HIGH"
    if extent_pct >= config.RISK_MODERATE_THRESHOLD_PCT:
        return "MODERATE"
    if extent_pct >= config.RISK_LOW_THRESHOLD_PCT:
        return "LOW"
    return "MINIMAL"
