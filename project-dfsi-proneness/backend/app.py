"""Standalone Flask API and static frontend for DFSI lookup."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, jsonify, request, send_from_directory

from backend import config
from backend.proneness_algorithm import compute_proneness
from backend.utils.district_lookup import DistrictLookup

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
district_lookup = DistrictLookup()


@app.route("/")
def serve_index():
	return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
	return jsonify({
		"status": "ok",
		"service": "project-dfsi-proneness",
		"districts_loaded": len(district_lookup.districts_gdf),
	})


@app.route("/api/flood-proneness")
def flood_proneness():
	lat_raw, lon_raw = request.args.get("lat"), request.args.get("lon")
	if lat_raw is None or lon_raw is None:
		return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400
	try:
		lat, lon = float(lat_raw), float(lon_raw)
	except ValueError:
		return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400
	if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
		return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400
	return jsonify(compute_proneness(lat, lon, district_lookup))


if __name__ == "__main__":
	app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
