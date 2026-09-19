# backend/proneness_algorithm.py
# ============================================================
# Flood proneness algorithm — structural geographic vulnerability.
# Uses DFSI, IFI v3, dams CSV, and district impact data.
#
# Usage:
#   from backend.proneness_algorithm import compute_proneness
#   result = compute_proneness(lat, lon, dist_lookup)
# ============================================================

import os
import math
import pandas as pd
from functools import lru_cache

from backend.config import Config


# ── Pre-load datasets at module level (once) ─────────────────
_dams_df   = None
_dfo_df    = None
_ifi_df    = None

def _get_dams_df():
    global _dams_df
    if _dams_df is None and os.path.exists(Config.DAMS_PATH):
        _dams_df = pd.read_csv(Config.DAMS_PATH, encoding="latin1",
                               low_memory=False)
    return _dams_df

def _get_dfo_df():
    global _dfo_df
    if _dfo_df is None and os.path.exists(Config.DFO_PATH):
        _dfo_df = pd.read_csv(Config.DFO_PATH, encoding="latin1")
    return _dfo_df

def _get_ifi_df():
    global _ifi_df
    if _ifi_df is None and os.path.exists(Config.IFI_V3_PATH):
        _ifi_df = pd.read_csv(Config.IFI_V3_PATH, encoding="latin1")
    return _ifi_df


def _haversine(lat1, lon1, lat2, lon2) -> float:
    """Distance in km between two lat/lon points."""
    R   = 6371.0
    phi = math.radians
    dlat = phi(lat2 - lat1)
    dlon = phi(lon2 - lon1)
    a = (math.sin(dlat/2)**2 +
         math.cos(phi(lat1)) * math.cos(phi(lat2)) * math.sin(dlon/2)**2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def get_nearby_flood_control_dams(lat: float,
                                   lon: float,
                                   radius_km: float = 50.0) -> dict:
    """
    Count flood-control dams within radius_km.
    Returns counts for protective dams and risky (poor status) dams.
    """
    df = _get_dams_df()
    if df is None:
        return {"protective_dams": 0, "risky_dams": 0}

    # Filter for India
    col_country = next(
        (c for c in df.columns if "country" in c.lower()), None
    )
    if col_country:
        df = df[df[col_country].astype(str).str.upper().str.contains("INDIA|IND", na=False)]

    protective = 0
    risky      = 0

    lat_col = next((c for c in df.columns if c.lower() in ["lat","latitude"]), None)
    lon_col = next((c for c in df.columns if c.lower() in ["lon","long","longitude"]), None)
    use_col = next((c for c in df.columns if "use" in c.lower() or "purpose" in c.lower()), None)
    sts_col = next((c for c in df.columns if "status" in c.lower() or "condition" in c.lower()), None)

    if lat_col and lon_col:
        df = df.dropna(subset=[lat_col, lon_col])
        for _, row in df.iterrows():
            try:
                dist = _haversine(lat, lon, float(row[lat_col]), float(row[lon_col]))
                if dist <= radius_km:
                    usage  = str(row.get(use_col, "")).lower() if use_col else ""
                    status = str(row.get(sts_col, "")).lower() if sts_col else ""
                    if "flood" in usage:
                        protective += 1
                    if any(s in status for s in ["poor", "unreliable", "critical"]):
                        risky += 1
            except (ValueError, TypeError):
                continue

    return {"protective_dams": protective, "risky_dams": risky}


def get_global_event_count(country_code: str) -> int:
    """Count historical DFO flood events for a country (global fallback)."""
    df = _get_dfo_df()
    if df is None:
        return 0
    col = next((c for c in df.columns
                if "country" in c.lower() or "cc" in c.lower()), None)
    if col:
        return len(df[df[col].astype(str).str.upper() == country_code.upper()])
    return 0


def get_state_event_count(state: str) -> int:
    """Count IFI v3 flood events for a state (India-specific)."""
    df = _get_ifi_df()
    if df is None:
        return 0
    col = next((c for c in df.columns if "state" in c.lower()), None)
    if col:
        return len(df[df[col].str.strip().str.lower() == state.strip().lower()])
    return 0


def dfsi_to_label(dfsi: float | None) -> str:
    if dfsi is None:
        return "UNKNOWN"
    if dfsi >= Config.DFSI_HIGH_THRESHOLD:
        return "HIGHLY PRONE"
    elif dfsi >= Config.DFSI_MODERATE_THRESHOLD:
        return "MODERATELY PRONE"
    else:
        return "LOW PRONE"


def elevation_to_risk(elevation: float) -> str:
    if elevation < 5:
        return "VERY_HIGH"
    elif elevation < 15:
        return "HIGH"
    elif elevation < 50:
        return "MODERATE"
    else:
        return "LOW"


def clay_to_drainage_risk(clay_pct: float) -> str:
    if clay_pct >= 40:
        return "VERY_HIGH"
    elif clay_pct >= 25:
        return "HIGH"
    elif clay_pct >= 15:
        return "MODERATE"
    else:
        return "LOW"


def proneness_to_recommendation(label: str) -> str:
    recs = {
        "HIGHLY PRONE":     (
            "Long-term infrastructure reinforcement required. "
            "Prioritise flood-resistant construction, embankment maintenance, "
            "and early warning system deployment."
        ),
        "MODERATELY PRONE": (
            "Implement seasonal flood preparedness protocols. "
            "Maintain drainage systems and review emergency evacuation plans."
        ),
        "LOW PRONE":        (
            "No immediate structural flood risk. "
            "Standard monsoon preparedness is sufficient."
        ),
        "UNKNOWN":          "Insufficient data for this location.",
    }
    return recs.get(label, "")


def compute_proneness(lat: float, lon: float,
                      dist_lookup,
                      elev_lookup,
                      clay_pct: float = 25.0) -> dict:
    """
    Main proneness function — called once per /api/flood-proneness request.

    For Indian locations: uses DFSI + IFI v3 (district/state level)
    For non-Indian locations: uses DFO global event count

    Args:
        lat, lon     : user coordinates
        dist_lookup  : DistrictLookup instance
        elev_lookup  : ElevationLookup instance
        clay_pct     : soil clay % (from SoilGrids or cached value)

    Returns:
        dict with proneness_label, scores, recommendations
    """
    # ── District lookup ───────────────────────────────────────
    dist_info = dist_lookup.get(lat, lon)
    elevation = elev_lookup.get(lat, lon)

    if dist_info:
        district   = dist_info["district"]
        state      = dist_info["state"]
        dfsi_score = dist_info["dfsi"]
        fatalities = dist_info.get("total_fatalities", 0)
        flood_dur  = dist_info.get("flood_duration_avg", 0.0)
        pct_flooded= dist_info.get("percent_flooded", 0.0)
        hist_events= dist_info.get("historical_flood_events_in_state", 0)
        is_india   = True
    else:
        # Outside India — use DFO global records
        district   = "Unknown"
        state      = "Unknown"
        dfsi_score = None
        fatalities = 0
        flood_dur  = 0.0
        pct_flooded= 0.0
        hist_events= get_global_event_count("IN")  # default to IN
        is_india   = False

    # ── Dam data ──────────────────────────────────────────────
    dam_data = get_nearby_flood_control_dams(lat, lon)

    # ── Proneness label ───────────────────────────────────────
    # For India: DFSI is primary signal
    # For non-India: derive from elevation + hist events
    if is_india and dfsi_score is not None:
        label = dfsi_to_label(dfsi_score)
    else:
        # Simple heuristic for non-India
        score = 0
        if elevation < 15:
            score += 2
        if hist_events > 20:
            score += 2
        if clay_pct > 30:
            score += 1
        if score >= 4:
            label = "HIGHLY PRONE"
        elif score >= 2:
            label = "MODERATELY PRONE"
        else:
            label = "LOW PRONE"

    elev_risk   = elevation_to_risk(elevation)
    drain_risk  = clay_to_drainage_risk(clay_pct)
    recommend   = proneness_to_recommendation(label)

    return {
        # ── Primary outputs ───────────────────────────────────
        "proneness_label":    label,
        "dfsi_score":         dfsi_score,

        # ── Location ──────────────────────────────────────────
        "lat":                lat,
        "lon":                lon,
        "district":           district,
        "state":              state,

        # ── Supporting data ───────────────────────────────────
        "historical_flood_events_in_state": hist_events,
        "total_fatalities":   fatalities,
        "flood_duration_avg": round(flood_dur, 1),
        "percent_flooded":    round(pct_flooded, 2),

        # ── Risk factors ──────────────────────────────────────
        "elevation_m":        round(elevation, 1),
        "elevation_risk":     elev_risk,
        "soil_drainage_risk": drain_risk,
        "clay_pct":           round(clay_pct, 1),

        # ── Infrastructure ────────────────────────────────────
        "nearby_flood_control_dams": dam_data["protective_dams"],
        "nearby_risky_dams":         dam_data["risky_dams"],

        # ── Output ────────────────────────────────────────────
        "recommendation": recommend,
    }
