"""
project-wb-risk-model -- standalone Flask app.

Requires a trained model. If it doesn't exist yet, run in order:
    python scripts/generate_labels_from_sentinel.py
    python scripts/train_wb_model.py
    python scripts/validate_wb_model.py

Run:
    cd project-wb-risk-model
    python backend/app.py
Then open:
    http://localhost:5004
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.historical_model import HistoricalWBModel
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.satellite_lookup import SatelliteLookup
from backend.risk_algorithm import WBModel, compute_risk

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

print("=" * 60)
print("project-wb-risk-model starting up")
print("=" * 60)

if not config.MODEL_PATH.exists():
    raise FileNotFoundError(
        f"{config.MODEL_PATH} not found. Run, in order:\n"
        f"  python scripts/generate_labels_from_sentinel.py\n"
        f"  python scripts/train_wb_model.py"
    )

district_lookup = DistrictLookup()
elevation_lookup = ElevationLookup()
rainfall_lookup = RainfallLookup()
satellite_lookup = SatelliteLookup()
wb_model = WBModel()
historical_wb_model = HistoricalWBModel()
print("=" * 60)
print("project-wb-risk-model ready.")
print("=" * 60)


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-wb-risk-model",
        "model_metadata": wb_model.metadata,
    })


@app.route("/api/flood-risk")
def flood_risk():
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")
    date_raw = request.args.get("date")  # optional YYYY-MM-DD, mainly for testing specific dates

    if lat_raw is None or lon_raw is None:
        return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400

    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400

    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400

    result = compute_risk(
        lat, lon,
        district_lookup=district_lookup,
        elevation_lookup=elevation_lookup,
        rainfall_lookup=rainfall_lookup,
        satellite_lookup=satellite_lookup,
        wb_model=wb_model,
        explicit_date_str=date_raw,
    )
    return jsonify(result)

@app.route("/api/flood-probability-options", methods=["GET"])
def flood_probability_options():
    return jsonify({
        "years": list(range(2019, 2026)),
        "districts": historical_wb_model.get_districts()
    })


@app.route("/api/flood-probability", methods=["GET"])
def flood_probability():

    year_raw = request.args.get("year")
    district = request.args.get("district")

    if not year_raw:
        return jsonify({
            "error": "The 'year' parameter is required."
        }), 400

    if not district:
        return jsonify({
            "error": "The 'district' parameter is required."
        }), 400

    try:
        year = int(year_raw)
    except ValueError:
        return jsonify({
            "error": "Year must be an integer."
        }), 400

    try:
        result = historical_wb_model.predict(
            district=district,
            target_year=year
        )

        return jsonify(result), 200

    except ValueError as exc:
        return jsonify({
            "error": str(exc)
        }), 400

    except Exception as exc:
        print(
            f"[historical_model] prediction error: {exc}"
        )

        return jsonify({
            "error": str(exc)
        }), 500

if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
