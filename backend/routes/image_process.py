# backend/routes/image_process.py
# ============================================================
# POST /api/image-process
# Accepts image upload, returns flood detection overlay
# ============================================================

from flask import Blueprint, request, jsonify
from backend.image_processor import process_flood_image
from backend.config import Config

bp = Blueprint("image_process", __name__)


@bp.route("/api/image-process", methods=["POST"])
def image_process():
    # ── Validate file upload ──────────────────────────────────
    if "image" not in request.files:
        return jsonify({
            "error": "No image file in request",
            "required": "multipart/form-data with field 'image'",
        }), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    # ── Check file type ───────────────────────────────────────
    allowed = {"jpg", "jpeg", "png", "tif", "tiff"}
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in allowed:
        return jsonify({
            "error": f"File type '{ext}' not supported",
            "allowed": list(allowed),
        }), 400

    # ── Check file size ───────────────────────────────────────
    image_bytes = file.read()
    size_mb = len(image_bytes) / (1024 * 1024)
    if size_mb > Config.MAX_IMAGE_SIZE_MB:
        return jsonify({
            "error": f"File too large ({size_mb:.1f}MB). Max {Config.MAX_IMAGE_SIZE_MB}MB.",
        }), 413

    # ── Optional coordinates ──────────────────────────────────
    try:
        lat = float(request.form.get("lat", 0.0))
        lon = float(request.form.get("lon", 0.0))
    except (TypeError, ValueError):
        lat, lon = 0.0, 0.0

    # ── Process image ─────────────────────────────────────────
    try:
        result = process_flood_image(image_bytes, lat, lon)
    except Exception as e:
        return jsonify({"error": f"Processing error: {str(e)}"}), 500

    if "error" in result:
        return jsonify(result), 500

    return jsonify(result), 200
