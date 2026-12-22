"""
validate_segmentation.py

IMPORTANT LIMITATION -- read the note at the top of this document before
trusting this IoU number. There's no real georeferenced drone/satellite
photo + ground-truth mask pair available, so this colorizes a real
Sentinel-1 binary flood mask into a synthetic BGR image, runs the actual
HSV pipeline on it, and compares the recovered mask back against the
mask it was colorized from. This proves internal consistency of the
thresholds, not real-world photo accuracy.

Run:
    cd project-image-segmentation
    python scripts/validate_segmentation.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window

from backend import config
from backend.image_processor import process_flood_image

TEST_YEARS = [2022, 2023, 2024]
WINDOW_SIZE = 400  # pixels, cropped from the center of each year's raster


def _colorize_mask(mask_2d: np.ndarray) -> np.ndarray:
    """Turns a binary water/no-water mask into a plausible-looking BGR
    image, so the real HSV pipeline has color information to work with
    rather than testing directly against the raw mask."""
    h, w = mask_2d.shape
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[mask_2d == 0] = (60, 140, 90)    # BGR -- greenish land tone
    img[mask_2d == 1] = (70, 110, 60)    # BGR -- turbid water tone (matches HSV_TURBID range)
    noise = np.random.randint(-15, 15, img.shape, dtype=np.int16)
    return np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def _iou(pred_mask_bool, true_mask_bool):
    intersection = np.logical_and(pred_mask_bool, true_mask_bool).sum()
    union = np.logical_or(pred_mask_bool, true_mask_bool).sum()
    return float(intersection) / float(union) if union > 0 else 1.0


def main():
    rows = []
    for year in TEST_YEARS:
        filepath = config.FLOOD_EXTENT_DIR / f"WB_flood_{year}.tif"
        if not filepath.exists():
            print(f"SKIPPED {year} -- {filepath} not found.")
            continue

        with rasterio.open(filepath) as ds:
            h, w = ds.height, ds.width
            row_start = max(0, h // 2 - WINDOW_SIZE // 2)
            col_start = max(0, w // 2 - WINDOW_SIZE // 2)
            window = Window(col_start, row_start, WINDOW_SIZE, WINDOW_SIZE)
            band = ds.read(1, window=window, boundless=True, fill_value=0)

        true_mask = (band == 1)
        synthetic_img = _colorize_mask(true_mask.astype(np.uint8))

        success, buffer = cv2.imencode(".png", synthetic_img)
        result = process_flood_image(buffer.tobytes())

        # Re-derive the pixel mask directly for IoU (process_flood_image only
        # returns summary stats + an overlay image, not the raw mask array).
        hsv = cv2.cvtColor(synthetic_img, cv2.COLOR_BGR2HSV)
        mask_clear = cv2.inRange(hsv, np.array(config.HSV_CLEAR_LOWER), np.array(config.HSV_CLEAR_UPPER))
        mask_turbid = cv2.inRange(hsv, np.array(config.HSV_TURBID_LOWER), np.array(config.HSV_TURBID_UPPER))
        mask_dark = cv2.inRange(hsv, np.array(config.HSV_DARK_LOWER), np.array(config.HSV_DARK_UPPER))
        combined = cv2.bitwise_or(cv2.bitwise_or(mask_clear, mask_turbid), mask_dark)
        pred_mask = combined > 0

        iou = _iou(pred_mask, true_mask)

        print(f"{year}: true water%={true_mask.mean()*100:.1f} "
              f"predicted extent%={result['flood_extent_pct']} IoU={iou:.3f}")
        rows.append({
            "year": year,
            "true_water_pct": round(true_mask.mean() * 100, 1),
            "predicted_extent_pct": result["flood_extent_pct"],
            "iou": round(iou, 3),
        })

    if rows:
        config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(config.IOU_RESULTS_CSV, index=False)
        print(f"\nWrote {config.IOU_RESULTS_CSV}")
        print("\nReminder: this IoU reflects algorithm self-consistency on synthetic")
        print("imagery, not real-world drone/satellite photo accuracy. See README.md.")
    else:
        print("\nNo test years found -- check FLOOD_EXTENT_DIR in config.py.")


if __name__ == "__main__":
    main()
