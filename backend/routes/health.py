# backend/routes/health.py
# ============================================================
# GET /api/health — server status ping
# ============================================================

import time
from flask import Blueprint, jsonify, current_app

bp = Blueprint("health", __name__)
_start_time = time.time()


@bp.route("/api/health", methods=["GET"])
def health():
    uptime_sec = round(time.time() - _start_time)

    # Check which models are loaded
    models_loaded = {
        "regression":  current_app.config.get("MODEL_REGRESSION") is not None,
        "classifier":  current_app.config.get("MODEL_CLASSIFIER") is not None,
        "wb_district": current_app.config.get("MODEL_WB")         is not None,
    }
    utilities_loaded = {
        "elevation": current_app.config.get("ELEV_LOOKUP") is not None,
        "district":  current_app.config.get("DIST_LOOKUP") is not None,
        "rainfall":  current_app.config.get("RAIN_LOOKUP") is not None,
    }

    all_ok = all(models_loaded.values()) and all(utilities_loaded.values())

    return jsonify({
        "status":           "ok" if all_ok else "degraded",
        "uptime_seconds":   uptime_sec,
        "models_loaded":    models_loaded,
        "utilities_loaded": utilities_loaded,
        "version":          "1.0.0",
        "endpoints": [
            "GET  /api/health",
            "GET  /api/flood-risk?lat=&lon=",
            "GET  /api/flood-proneness?lat=&lon=",
            "POST /api/image-process",
            "GET  /api/rainfall-history?lat=&lon=",
            "GET  /api/wb-geojson/<year>/<month>",
        ],
    }), 200
