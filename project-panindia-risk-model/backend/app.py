"""
project-panindia-risk-model -- standalone Flask app.

Requires a trained model: run scripts/train_regression.py first.

Run:
    cd project-panindia-risk-model
    python backend/app.py
Then open:
    http://localhost:5005
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.risk_algorithm import PanIndiaModel, compute_risk

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

print("=" * 60)
print("project-panindia-risk-model starting up")
print("=" * 60)

if not config.MODEL_PATH.exists():
    raise FileNotFoundError(f"{config.MODEL_PATH} not found. Run scripts/train_regression.py first.")

district_lookup = DistrictLookup()
elevation_lookup = ElevationLookup()
rainfall_lookup = RainfallLookup()
pan_india_model = PanIndiaModel()

print("=" * 60)
print("project-panindia-risk-model ready.")
print("=" * 60)


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-panindia-risk-model",
        "model_metadata": {
            "algorithm": pan_india_model.metadata["algorithm"],
            "internal_holdout_metrics": pan_india_model.metadata["internal_holdout_metrics"],
        },
    })


@app.route("/api/flood-risk")
def flood_risk():
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")
    date_raw = request.args.get("date")

    if lat_raw is None or lon_raw is None:
        return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400
    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400
    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400

    result = compute_risk(lat, lon, district_lookup, elevation_lookup, rainfall_lookup, pan_india_model, date_raw)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
