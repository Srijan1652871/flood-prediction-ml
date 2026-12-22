"""
project-map-viewer -- standalone Flask app.

Serves pre-compiled GeoJSON files for the WB Districts layer and the
Flood History layer, plus the static frontend. No shapefiles are read at
request time -- only at build-time by scripts/convert_ifi_to_geojson.py.

Run:
    cd project-map-viewer
    python backend/app.py
Then open:
    http://localhost:5003
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, jsonify, send_from_directory

from backend import config

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

print("=" * 60)
print("project-map-viewer starting up")
print("=" * 60)
print(f"WB monthly GeoJSON dir: {config.WB_MONTHLY_GEOJSON_DIR}")
print(f"Flood history GeoJSON:  {config.FLOOD_HISTORY_GEOJSON} "
      f"({'found' if config.FLOOD_HISTORY_GEOJSON.exists() else 'MISSING -- run scripts/convert_ifi_to_geojson.py'})")


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-map-viewer",
        "flood_history_available": config.FLOOD_HISTORY_GEOJSON.exists(),
    })


@app.route("/api/map-config")
def map_config():
    """Single source of truth for the frontend's year/month dropdowns and
    initial map view, so these values only need to be correct in one place."""
    return jsonify({
        "available_years": config.AVAILABLE_YEARS,
        "monsoon_months": config.MONSOON_MONTHS,
        "month_names": config.MONTH_NAMES,
        "map_center": {"lat": config.MAP_CENTER_LAT, "lon": config.MAP_CENTER_LON},
        "default_zoom": config.MAP_DEFAULT_ZOOM,
    })


@app.route("/api/wb-geojson/<int:year>/<int:month>")
def wb_geojson(year, month):
    filepath = config.WB_MONTHLY_GEOJSON_DIR / str(year) / f"wb_flood_{year}_{month:02d}.geojson"

    if not filepath.exists():
        return jsonify({
            "error": f"No pre-compiled GeoJSON found for {year}-{month:02d}.",
            "expected_path": str(filepath),
        }), 404

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    return jsonify(data)


@app.route("/api/flood-history")
def flood_history():
    if not config.FLOOD_HISTORY_GEOJSON.exists():
        return jsonify({
            "error": "flood_history.geojson has not been generated yet. "
                     "Run scripts/convert_ifi_to_geojson.py first.",
        }), 404

    with open(config.FLOOD_HISTORY_GEOJSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    return jsonify(data)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
