# backend/routes/proneness.py
# ============================================================
# GET /api/flood-proneness?lat=22.57&lon=88.36
# Returns long-term structural flood vulnerability assessment
# ============================================================

from flask import Blueprint, request, jsonify, current_app
from backend.proneness_algorithm import compute_proneness

bp = Blueprint("proneness", __name__)


@bp.route("/api/flood-proneness", methods=["GET"])
def flood_proneness():
    try:
        lat = float(request.args.get("lat"))
        lon = float(request.args.get("lon"))
    except (TypeError, ValueError):
        return jsonify({
            "error": "Missing or invalid parameters",
            "required": "lat (float) and lon (float)",
            "example": "/api/flood-proneness?lat=22.57&lon=88.36",
        }), 400

    dist_lookup = current_app.config["DIST_LOOKUP"]
    elev_lookup = current_app.config["ELEV_LOOKUP"]
    clay_lookup = current_app.config.get("CLAY_LOOKUP")

    dist_info = dist_lookup.get(lat, lon)
    district  = dist_info["district"] if dist_info else None

    # Get clay % 
    clay_pct = 25.0
    if clay_lookup:
        clay_pct, _ = clay_lookup.get_clay_percent(lat, lon, district)

    try:
        result = compute_proneness(lat, lon, dist_lookup, elev_lookup, clay_pct)
    except Exception as e:
        return jsonify({"error": f"Proneness computation failed: {str(e)}"}), 500

    return jsonify(result), 200


@bp.route("/api/rainfall-history", methods=["GET"])
def rainfall_history():
    """
    GET /api/rainfall-history?lat=22.57&lon=88.36
    Returns 7-year monsoon rainfall history for the IMD bar chart.
    """
    try:
        lat = float(request.args.get("lat"))
        lon = float(request.args.get("lon"))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid parameters"}), 400

    rain_lookup = current_app.config["RAIN_LOOKUP"]
    try:
        history = rain_lookup.get_7year_history(lat, lon)
        average = rain_lookup.get_annual_average(lat, lon)
        return jsonify({
            "history": history,
            "average_mm": average,
            "lat": lat, "lon": lon,
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route("/api/wb-geojson/<int:year>/<int:month>", methods=["GET"])
def wb_geojson(year, month):
    """
    GET /api/wb-geojson/2024/9
    Lazy-loads a single WB district GeoJSON file.
    Called by the frontend when the user selects a year/month.
    """
    import os, json

    path = f"data/map_data/wb_monthly/{year}/wb_flood_{year}_{month:02d}.geojson"
    if not os.path.exists(path):
        return jsonify({"error": f"GeoJSON not found for {year}-{month:02d}"}), 404

    with open(path) as f:
        data = json.load(f)
    return jsonify(data), 200
