"""
project-rainfall-history -- standalone Flask app.

Run:
    cd project-rainfall-history
    python backend/app.py
Then open:
    http://localhost:5002
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.rainfall_lookup import RainfallLookup

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

print("=" * 60)
print("project-rainfall-history starting up")
print("=" * 60)
rainfall_lookup = RainfallLookup()


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-rainfall-history",
        "years_loaded": list(rainfall_lookup._year_grids.keys()),
    })


@app.route("/api/rainfall-history")
def rainfall_history():
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")

    if lat_raw is None or lon_raw is None:
        return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400

    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400

    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400

    result = rainfall_lookup.get_7year_history(lat, lon)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
