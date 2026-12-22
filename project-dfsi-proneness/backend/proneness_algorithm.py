"""Deterministic DFSI and nearby-dam aggregation."""

import math

import pandas as pd

from backend import config
from backend.utils.district_lookup import DistrictLookup

_dams_df = None


def _load_dams():
	global _dams_df
	if _dams_df is None:
		_dams_df = pd.read_csv(config.DAMS_CSV)
		_dams_df.columns = [column.strip() for column in _dams_df.columns]
	return _dams_df


def _find_column(df, candidates):
	lower_map = {column.lower(): column for column in df.columns}
	for candidate in candidates:
		if candidate.lower() in lower_map:
			return lower_map[candidate.lower()]
	return None


def _haversine_km(lat1, lon1, lat2, lon2):
	radius = 6371.0
	p1, p2 = math.radians(lat1), math.radians(lat2)
	dphi = math.radians(lat2 - lat1)
	dlambda = math.radians(lon2 - lon1)
	value = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
	return 2 * radius * math.asin(math.sqrt(value))


def _nearby_dams(lat, lon, radius_km=None):
	df = _load_dams()
	radius_km = config.DAM_SEARCH_RADIUS_KM if radius_km is None else radius_km
	lat_col = _find_column(df, ["Lat", "Latitude"])
	lon_col = _find_column(df, ["Lon", "Longitude", "Long"])
	name_col = _find_column(df, ["Dam_Name", "Name"])
	usage_col = _find_column(df, ["Main_Usage", "Usage"])
	condition_col = _find_column(df, ["Condition", "Status", "Structural_Status"])
	if lat_col is None or lon_col is None:
		return []

	results = []
	for _, row in df.iterrows():
		try:
			dam_lat, dam_lon = float(row[lat_col]), float(row[lon_col])
		except (TypeError, ValueError):
			continue
		distance = _haversine_km(lat, lon, dam_lat, dam_lon)
		if distance <= radius_km:
			usage = row.get(usage_col) if usage_col else None
			condition = row.get(condition_col) if condition_col else None
			results.append({
				"name": row.get(name_col, "Unknown") if name_col else "Unknown",
				"distance_km": round(distance, 2),
				"main_usage": usage,
				"condition": condition,
				"is_flood_control": usage in config.FLOOD_CONTROL_USAGE_VALUES,
				"is_poor_condition": condition in config.POOR_CONDITION_VALUES,
			})
	return sorted(results, key=lambda item: item["distance_km"])


def _classify_dfsi(score):
	if score is None:
		return "UNKNOWN"
	if score >= config.DFSI_HIGH_THRESHOLD:
		return "HIGHLY PRONE"
	if score >= config.DFSI_MODERATE_THRESHOLD:
		return "MODERATELY PRONE"
	return "LOW PRONE"


def _recommendation(label):
	return {
		"HIGHLY PRONE": "Long-term infrastructure reinforcement required. Prioritise flood-resistant construction and early warning systems.",
		"MODERATELY PRONE": "Monitor seasonal risk closely. Maintain drainage infrastructure and review evacuation plans annually.",
		"LOW PRONE": "Standard precautions apply. No immediate structural action required.",
		"UNKNOWN": "Insufficient data to assess long-term proneness for this location.",
	}.get(label, "")


def compute_proneness(lat: float, lon: float, district_lookup: DistrictLookup):
	resolved = district_lookup.resolve_district(lat, lon)
	district, state = resolved["district"], resolved["state"]
	if not resolved["resolved"]:
		return {
			"lat": lat,
			"lon": lon,
			"resolved": False,
			"message": "Coordinate does not fall within any indexed Indian district (likely ocean, outside India, or a shapefile coverage gap).",
		}

	dfsi_score = district_lookup.get_dfsi(district, state)
	label = _classify_dfsi(dfsi_score)
	impact = district_lookup.get_flood_impact(district)
	dams = _nearby_dams(lat, lon)
	return {
		"lat": lat,
		"lon": lon,
		"resolved": True,
		"district": district,
		"state": state,
		"dfsi_score": dfsi_score,
		"proneness_label": label,
		"recommendation": _recommendation(label),
		"historical_event_count": district_lookup.get_historical_event_count(district, state),
		"flood_impact": impact,
		"nearby_dams": dams,
		"nearby_dams_count": len(dams),
	}
