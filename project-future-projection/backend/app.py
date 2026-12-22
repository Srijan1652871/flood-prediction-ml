"""
project-future-projection -- standalone Flask app.

Requires:
  - models/model_wb_districts_v2.pkl + label_encoders_wb.pkl, COPIED from
    project-wb-risk-model/models/ (same files, never regenerated here)
  - data/wb_rainfall_baselines.json, from scripts/compute_baselines.py

Run:
    cd project-future-projection
    python backend/app.py
Then open:
    http://localhost:5007
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.projection_algorithm import WBModelWrapper, load_baselines, compute_future_projection

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

print("=" * 60)
print("project-future-projection starting up")
print("=" * 60)

if not config.MODEL_PATH.exists():
    raise FileNotFoundError(
        f"{config.MODEL_PATH} not found. Copy model_wb_districts_v2.pkl and "
        f"label_encoders_wb.pkl from project-wb-risk-model/models/ into this "
        f"project's models/ folder first."
    )

district_lookup = DistrictLookup()
elevation_lookup = ElevationLookup()
rainfall_lookup = RainfallLookup()
wb_model = WBModelWrapper()
baselines = load_baselines()

print("=" * 60)
print(f"project-future-projection ready. {len(baselines)} district baselines loaded.")
print("=" * 60)


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-future-projection",
        "baseline_year": config.BASELINE_YEAR,
        "districts_with_baseline": len(baselines),
    })


@app.route("/api/future-risk")
def future_risk():
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")
    years_ahead_raw = request.args.get("years_ahead", "1")

    if lat_raw is None or lon_raw is None:
        return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400
    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400
    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400

    try:
        years_ahead = int(years_ahead_raw)
    except ValueError:
        return jsonify({"error": "'years_ahead' must be an integer."}), 400

    result = compute_future_projection(
        lat, lon, years_ahead,
        district_lookup=district_lookup,
        elevation_lookup=elevation_lookup,
        rainfall_lookup=rainfall_lookup,
        wb_model=wb_model,
        baselines=baselines,
    )
    return jsonify(result)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
