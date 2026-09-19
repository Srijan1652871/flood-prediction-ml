# backend/risk_algorithm.py
# ============================================================
# Real-time flood risk scoring algorithm.
# 3 components: Terrain (40%) + Hydrology (40%) + Atmosphere (20%)
#
# Usage:
#   from backend.risk_algorithm import compute_risk_score
#   result = compute_risk_score(params, models, config)
# ============================================================

import os
import math
import requests
import numpy as np
import pandas as pd
from functools import lru_cache
from datetime import datetime

from backend.config import Config

def get_shap_breakdown(explainer, feature_row, feature_cols):
    """
    Get SHAP explainability breakdown for the ML model.
    Buckets SHAP values into Terrain, Hydrological, and Atmospheric scores.
    """
    # Calculate SHAP values
    shap_values = explainer.shap_values(feature_row)
    
    # Random Forest shap_values is a list of arrays, one for each class. Class 1 is "Flood".
    if isinstance(shap_values, list):
        sv = shap_values[1][0]
    else:
        sv = shap_values[0]
        
    terrain_sum = 0.0
    hydro_sum = 0.0
    atm_sum = 0.0
    
    for i, col in enumerate(feature_cols):
        val = abs(float(sv[i]))
        
        # WB model features
        if col in ["elevation", "dfsi_score"]:
            terrain_sum += val
        elif "rain" in col:
            hydro_sum += val
            
        # Regression model features
        elif col in ["TopographyDrainage", "Landslides", "CoastalVulnerability"]:
            terrain_sum += val
        elif col in ["MonsoonIntensity", "RiverManagement", "DamsQuality", "Siltation", "DrainageSystems", "Watersheds", "WetlandLoss"]:
            hydro_sum += val
        else:
            atm_sum += val
            
    total_shap = terrain_sum + hydro_sum + atm_sum
    if total_shap == 0:
        return {"terrain_score": 0.0, "hydro_score": 0.0, "atm_score": 0.0}
        
    # Normalize to 40 / 40 / 20 scale
    terrain_score = round((terrain_sum / total_shap) * 40.0, 1)
    hydro_score = round((hydro_sum / total_shap) * 40.0, 1)
    atm_score = round((atm_sum / total_shap) * 20.0, 1)
    
    return {
        "terrain_score": terrain_score,
        "hydro_score": hydro_score,
        "atm_score": atm_score,
        "is_model_derived": True
    }

# ── Pre-load R-Factor Excel at module level (once) ───────────
_rfactor_df = None

def _get_rfactor_df():
    global _rfactor_df
    if _rfactor_df is None and os.path.exists(Config.RFACTOR_XLSX):
        _rfactor_df = pd.read_excel(Config.RFACTOR_XLSX)
    return _rfactor_df


# ── External API calls with LRU cache ────────────────────────

@lru_cache(maxsize=512)
def fetch_owm_data(lat_r: float, lon_r: float) -> dict:
    """
    Fetch current weather + 24h forecast from OpenWeatherMap.
    lat_r, lon_r are rounded to 2dp to maximise cache hits.
    Returns dict with rain_current, rain_forecast, pressure, country.
    """
    result = {
        "rain_current":  0.0,
        "rain_forecast": 0.0,
        "pressure":      1010.0,
        "country":       "IN",
        "source":        "api",
    }

    if not Config.OWM_API_KEY:
        result["source"] = "no_key"
        return result

    try:
        # Current weather
        r = requests.get(
            Config.OWM_CURRENT_URL,
            params={
                "lat": lat_r, "lon": lon_r,
                "appid": Config.OWM_API_KEY,
                "units": "metric",
            },
            timeout=6,
        )
        if r.status_code == 200:
            data = r.json()
            result["rain_current"] = data.get("rain", {}).get("1h", 0.0)
            result["pressure"]     = data.get("main", {}).get("pressure", 1010.0)
            result["country"]      = data.get("sys", {}).get("country", "IN")

        # 24-hour forecast (sum next 8 × 3h slots)
        f = requests.get(
            Config.OWM_FORECAST_URL,
            params={
                "lat": lat_r, "lon": lon_r,
                "appid": Config.OWM_API_KEY,
                "cnt": 8, "units": "metric",
            },
            timeout=6,
        )
        if f.status_code == 200:
            fdata = f.json()
            rain_sum = sum(
                item.get("rain", {}).get("3h", 0.0)
                for item in fdata.get("list", [])
            )
            result["rain_forecast"] = round(rain_sum, 2)

        result["source"] = "api"

    except Exception as e:
        print(f"  OWM API failed ({lat_r},{lon_r}): {e}")
        result["source"] = "api_failed"

    return result


# fetch_soil_moisture and fetch_clay_percent APIs replaced by local lookups in Phase 2.


def get_rfactor(district: str) -> float:
    """Look up rainfall erosivity R-factor for a district."""
    df = _get_rfactor_df()
    if df is None:
        return 1000.0

    # Try to find district in the Excel table
    for col in ["District", "DISTRICT", "district"]:
        if col in df.columns:
            row = df[df[col].str.strip().str.lower() ==
                     district.lower()]
            if not row.empty:
                for rcol in ["R_factor", "R-factor", "R_Factor", "Rfactor"]:
                    if rcol in row.columns:
                        return float(row.iloc[0][rcol])

    return 1000.0   # default India average


def compute_terrain_score(elevation: float,
                           clay_pct: float,
                           rfactor: float) -> float:
    """
    Terrain Proneness Score — max 40 points.

    Sub-components:
      Elevation score (0–20): below 5m = max, above 200m = 0
      Clay drainage score (0–10): above 40% = max
      R-factor score (0–10): above 2000 = max
    """
    # Elevation (inversely proportional)
    if elevation <= 0:
        elev_score = 20.0
    elif elevation < 5:
        elev_score = 20.0
    elif elevation < 15:
        elev_score = 15.0
    elif elevation < 50:
        elev_score = 10.0
    elif elevation < 200:
        elev_score = 4.0
    else:
        elev_score = 0.0

    # Clay (high clay = low drainage = more runoff)
    clay_score = min(clay_pct / 40.0, 1.0) * 10.0

    # Rainfall erosivity
    rfactor_score = min(rfactor / 2000.0, 1.0) * 10.0

    return min(elev_score + clay_score + rfactor_score, 40.0)


def compute_hydro_score(rain_current: float,
                         rain_forecast: float,
                         soil_moisture: float,
                         rain_imd_fallback: float = 0.0) -> float:
    """
    Hydrological Load Score — max 40 points.

    Sub-components:
      Rainfall score (0–25): current + 24h forecast total
      Soil moisture score (0–15): saturation level
    """
    total_rain = rain_current + rain_forecast

    # Use IMD fallback if API rain is 0 and fallback available
    if total_rain == 0 and rain_imd_fallback > 0:
        total_rain = rain_imd_fallback

    rain_score  = min(total_rain / 100.0, 1.0) * 25.0
    moist_score = min(soil_moisture / 0.8, 1.0) * 15.0

    return min(rain_score + moist_score, 40.0)


def compute_atm_score(pressure_hpa: float) -> float:
    """
    Atmospheric Trigger Score — max 20 points.
    Low pressure indicates active storm system.
    """
    if pressure_hpa < 990:
        return 20.0
    elif pressure_hpa < 998:
        return 16.0
    elif pressure_hpa < 1002:
        return 12.0
    elif pressure_hpa < 1008:
        return 6.0
    elif pressure_hpa < 1013:
        return 3.0
    else:
        return 0.0


def score_to_label(score: float) -> str:
    if score >= Config.RISK_HIGH_THRESHOLD:
        return "HIGH"
    elif score >= Config.RISK_MODERATE_THRESHOLD:
        return "MODERATE"
    else:
        return "LOW"


def score_to_alert(score: float, label: str) -> str:
    messages = {
        "HIGH":     "Immediate flood risk detected. Avoid low-lying areas and stay alert.",
        "MODERATE": "Elevated flood risk. Monitor conditions and prepare contingencies.",
        "LOW":      "No immediate flood threat. Continue monitoring weather updates.",
    }
    return messages.get(label, "")


def compute_satellite_score(flood_extent_pct, flood_pixel_value, data_available):
    if not data_available:
        return 0.0   # no penalty for locations outside WB coverage

    base = 15.0 if flood_pixel_value == 1 else 0.0
    extent_score = min(flood_extent_pct / 50.0, 1.0) * 5.0
    return min(base + extent_score, 20.0)


def compute_risk_score(lat: float, lon: float,
                       elev_lookup, rain_lookup,
                       dist_lookup, sat_lookup=None,
                       clay_lookup=None, mode="current", years_ahead=1) -> dict:
    """
    Main risk scoring function — called once per API request.
    """
    # Round to 2dp for cache key
    lat_r = round(lat, 2)
    lon_r = round(lon, 2)

    # ── Step 1: fetch all data ────────────────────────────────
    # Only fetch OWM data for atmospheric pressure now
    owm_data = fetch_owm_data(lat_r, lon_r)
    
    elevation  = elev_lookup.get(lat, lon)
    dist_info  = dist_lookup.get(lat, lon)
    district   = dist_info["district"] if dist_info else "Unknown"
    state      = dist_info["state"]    if dist_info else "Unknown"
    rfactor    = get_rfactor(district)
    
    # Offline Clay Lookup
    clay_pct = 25.0
    if clay_lookup:
        clay_pct, _ = clay_lookup.get_clay_percent(lat, lon, district)
        
    sat_info = sat_lookup.get(lat, lon) if sat_lookup else {
        "satellite_data_available": False, "flood_extent_pct": 0, "flood_pixel_value": 0, "source": ""
    }
    
    degraded_reasons = []
    if owm_data.get("source") == "api_failed":
        degraded_reasons.append("weather_api_unavailable")

    # Primary Rainfall (IMD offline dataset)
    now = datetime.now()
    if now.year > 2024:
        proxy_date = now.replace(year=2024)
    else:
        proxy_date = now
    today = proxy_date.strftime("%Y-%m-%d")
    try:
        # Current rainfall + lag features
        imd_rain_current = rain_lookup.get_daily(today, lat, lon)
        lag_features = rain_lookup.get_lag_features(today, lat, lon)
        rain_sum_3d = lag_features.get("rain_sum_3d", 0.0)
        rain_sum_7d = lag_features.get("rain_sum_7d", 0.0)
        
        # FUTURE MODE INJECTION
        if mode == "future" and state == "West Bengal":
            import json
            import os
            proj_path = "data/projections/wb_rainfall_baselines.json"
            if os.path.exists(proj_path):
                with open(proj_path, "r") as f:
                    projections = json.load(f)
                dist_proj = projections.get(district)
                if dist_proj:
                    # Current year is max year in our baselines + years_ahead
                    # x_val = 6 + years_ahead 
                    trend = dist_proj["trend_slope"] * (6 + years_ahead) + dist_proj["intercept"]
                    mean = dist_proj["mean_seasonal_rain"]
                    ratio = trend / mean if mean > 0 else 1.0
                    
                    # Scale lag features by this ratio
                    imd_rain_current *= ratio
                    rain_sum_3d *= ratio
                    rain_sum_7d *= ratio
                    
                    for k in lag_features:
                        lag_features[k] *= ratio

        # We replace NASA POWER GWETROOT proxy with T7d normalized by 200mm (example threshold)
        # Using T7d rainfall as soil moisture proxy (0.0 to 1.0)
        soil_moist_proxy = min(rain_sum_7d / 200.0, 1.0) 
        
        rain_forecast = 0.0 # IMD is historical/daily, no true forecast in offline mode
    except Exception as e:
        print("IMD Rainfall Error:", e)
        imd_rain_current = 0.0
        rain_sum_3d = 0.0
        soil_moist_proxy = 0.65
        rain_forecast = 0.0
        lag_features = {}
        degraded_reasons.append("imd_rainfall_unavailable")

    # ── Step 2: compute 3 components ─────────────────────────
    terrain_score = compute_terrain_score(elevation, clay_pct, rfactor)
    
    # Hydro score uses IMD rainfall instead of OWM
    hydro_score   = compute_hydro_score(
        imd_rain_current,
        rain_forecast,
        soil_moist_proxy,
        0.0 # no longer need fallback because IMD *is* the primary
    )
    atm_score     = compute_atm_score(owm_data["pressure"])

    data_avail = sat_info["satellite_data_available"]
    sat_score = compute_satellite_score(
        sat_info["flood_extent_pct"], 
        sat_info["flood_pixel_value"], 
        data_avail
    )
    
    # ── Step 3: Reweight if satellite data is available ────────
    if data_avail:
        terrain_score = terrain_score * (30.0 / 40.0)
        hydro_score   = hydro_score * (35.0 / 40.0)
        atm_score     = atm_score * (15.0 / 20.0)

    total_score   = terrain_score + hydro_score + atm_score + sat_score
    label         = score_to_label(total_score)
    alert         = score_to_alert(total_score, label)

    result = {
        # ── Primary outputs ───────────────────────────────────
        "risk_score":       round(total_score),
        "risk_label":       label,
        "alert_message":    alert,

        # ── Component breakdown ───────────────────────────────
        "terrain_score":    round(terrain_score, 1),
        "hydro_score":      round(hydro_score, 1),
        "atm_score":        round(atm_score, 1),
        "satellite_score":  round(sat_score, 1),
        "satellite_data_available": data_avail,
        "satellite_info":   sat_info,

        # ── Location ──────────────────────────────────────────
        "lat":              lat,
        "lon":              lon,
        "district":         district,
        "state":            state,

        # ── Raw input values (shown in frontend debug panel) ──
        "elevation_m":          round(elevation, 1),
        "clay_pct":             round(clay_pct, 1),
        "soil_moisture":        round(soil_moist_proxy, 3),
        "current_rain_mm":      round(imd_rain_current, 2),
        "forecast_rain_24h_mm": rain_forecast,
        "pressure_hpa":         owm_data["pressure"],
        "rfactor":              round(rfactor, 0),
        "data_source":          owm_data["source"],
        
        # ── Lag features (for ML model) ───────────────────────
        "lag_features":         lag_features
    }
    
    if degraded_reasons:
        result["degraded"] = True
        result["degraded_reasons"] = degraded_reasons
        
    return result
