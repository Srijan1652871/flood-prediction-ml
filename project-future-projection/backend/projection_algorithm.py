"""
projection_algorithm.py

Wraps the SAME static WB model (copied from project-wb-risk-model,
never retrained here) with a rainfall-trend scaling layer, so it can be
queried for BASELINE_YEAR + 1/2/3 -- genuinely future years.

Read the design note at the top of this document for the three
deliberate decisions this module encodes: only rainfall is projected,
the trend ratio is clamped, and the model's `year` field does not make
it reason about the future -- only the scaled rainfall features do.
"""

import json
from datetime import date

import joblib
import numpy as np
import pandas as pd
import requests
import shap

from backend import config

_rfactor_df = None
_rfactor_district_col = None
_rfactor_col = None


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for c in candidates:
        if c.lower() in lower_map:
            return lower_map[c.lower()]
    return None


def _get_rfactor(district):
    global _rfactor_df, _rfactor_district_col, _rfactor_col
    if _rfactor_df is None:
        print(f"[projection_algorithm] lazy-loading: {config.RFACTOR_XLSX}")
        _rfactor_df = pd.read_excel(config.RFACTOR_XLSX)
        _rfactor_df.columns = [str(c).strip() for c in _rfactor_df.columns]
        _rfactor_district_col = _find_column(_rfactor_df, ["District", "district", "District_Name"])
        _rfactor_col = _find_column(_rfactor_df, ["R_Factor", "R-Factor", "RFactor", "R_factor"])
    if _rfactor_district_col is None or _rfactor_col is None or district is None:
        return config.RFACTOR_DEFAULT
    match = _rfactor_df[
        _rfactor_df[_rfactor_district_col].astype(str).str.strip().str.lower() == district.strip().lower()
    ]
    if match.empty:
        return config.RFACTOR_DEFAULT
    try:
        return float(match.iloc[0][_rfactor_col])
    except (TypeError, ValueError):
        return config.RFACTOR_DEFAULT


def _clay_lookup_get(district):
    from backend.utils.clay_lookup import get_clay_percent
    return get_clay_percent(district)


def _get_pressure_hpa(lat, lon):
    if not config.OWM_API_KEY:
        return None, "no_key"
    try:
        resp = requests.get(config.OWM_URL, params={"lat": lat, "lon": lon, "appid": config.OWM_API_KEY}, timeout=5)
        if resp.status_code != 200:
            return None, "api_failed"
        pressure = resp.json().get("main", {}).get("pressure")
        return (float(pressure), "api") if pressure is not None else (None, "api_failed")
    except requests.RequestException:
        return None, "api_failed"


def _elevation_score(elevation_m):
    if elevation_m is None:
        elevation_m = config.ELEVATION_SCORE_CUTOFF_M
    frac = max(0.0, min(1.0, 1.0 - (elevation_m / config.ELEVATION_SCORE_CUTOFF_M)))
    return frac * (config.TERRAIN_MAX * config.TERRAIN_ELEVATION_FRAC)


def _clay_score(clay_pct):
    frac = max(0.0, min(1.0, clay_pct / config.CLAY_SCORE_CUTOFF_PCT))
    return frac * (config.TERRAIN_MAX * config.TERRAIN_CLAY_FRAC)


def _rfactor_score(rfactor):
    frac = max(0.0, min(1.0, (rfactor - config.RFACTOR_MIN) / (config.RFACTOR_MAX - config.RFACTOR_MIN)))
    return frac * (config.TERRAIN_MAX * config.TERRAIN_RFACTOR_FRAC)


def _hydro_score(rain_sum_7d):
    frac = max(0.0, min(1.0, rain_sum_7d / config.HYDRO_SATURATION_MM))
    return frac * config.HYDRO_MAX


def _atmospheric_score(pressure_hpa):
    if pressure_hpa is None:
        return config.ATM_MAX * 0.3
    frac = max(0.0, min(1.0,
        (config.ATM_PRESSURE_HIGH_HPA - pressure_hpa) / (config.ATM_PRESSURE_HIGH_HPA - config.ATM_PRESSURE_LOW_HPA)
    ))
    return frac * config.ATM_MAX


def _risk_label(score):
    if score >= config.RISK_LABEL_HIGH:
        return "HIGH"
    if score >= config.RISK_LABEL_MODERATE:
        return "MODERATE"
    return "LOW"


def _resolve_current_date():
    today = date.today()
    if today.year in config.TRAINING_YEARS or today.year == 2025:
        return today, False
    return date(config.FALLBACK_PROXY_YEAR, today.month, min(today.day, 28)), True


def load_baselines():
    if not config.BASELINES_JSON.exists():
        raise FileNotFoundError(f"{config.BASELINES_JSON} not found. Run scripts/compute_baselines.py first.")
    with open(config.BASELINES_JSON) as f:
        return json.load(f)


def _heuristic_score(rain_sum_7d, elevation_m, clay_pct, rfactor, pressure_hpa):
    terrain = round(_elevation_score(elevation_m) + _clay_score(clay_pct) + _rfactor_score(rfactor), 1)
    hydro = round(_hydro_score(rain_sum_7d), 1)
    atm = round(_atmospheric_score(pressure_hpa), 1)
    total = round(min(100.0, terrain + hydro + atm), 1)
    return {
        "risk_score": total,
        "risk_label": _risk_label(total),
        "contributing_factors": {
            "terrain": {"score": terrain, "max": config.TERRAIN_MAX},
            "hydrological": {"score": hydro, "max": config.HYDRO_MAX},
            "atmospheric": {"score": atm, "max": config.ATM_MAX},
        },
    }


class WBModelWrapper:
    """Loads the SAME model files as project-wb-risk-model. This class
    never trains or modifies the model -- read-only, copied artifact."""

    def __init__(self):
        print(f"[projection_algorithm] loading model: {config.MODEL_PATH}")
        self.model = joblib.load(config.MODEL_PATH)
        self.encoders = joblib.load(config.ENCODERS_PATH)
        print("[projection_algorithm] building SHAP TreeExplainer ...")
        self.explainer = shap.TreeExplainer(self.model)
        print("[projection_algorithm] model ready.")

    def district_code(self, district):
        return self.encoders["district_to_code"].get(district)

    def predict(self, feature_row: dict):
        X = pd.DataFrame([feature_row], columns=config.FEATURE_COLUMNS)
        flood_probability = float(self.model.predict_proba(X)[0][1])
        flood_predicted = bool(self.model.predict(X)[0])

        shap_values = self.explainer.shap_values(X)
        if isinstance(shap_values, list):
            sv = shap_values[1][0]
        else:
            arr = np.array(shap_values)
            sv = arr[0, :, 1] if arr.ndim == 3 else arr[0]

        buckets = {
            "terrain": ["elevation", "dfsi_score"],
            "hydrological": ["rain_lag_t1", "rain_lag_t3", "rain_lag_t7", "rain_sum_3d", "rain_sum_7d", "rain_sum_14d"],
            "context": ["district_enc", "year", "month"],
        }
        bucket_totals = {b: 0.0 for b in buckets}
        for i, feat in enumerate(config.FEATURE_COLUMNS):
            for b, members in buckets.items():
                if feat in members:
                    bucket_totals[b] += abs(float(sv[i]))
                    break
        total = sum(bucket_totals.values())
        shap_breakdown = {b: round((v / total) * 100, 1) if total > 0 else 0.0 for b, v in bucket_totals.items()}

        return {
            "flood_predicted": flood_predicted,
            "flood_probability": round(flood_probability, 3),
            "shap_breakdown_pct": shap_breakdown,
        }


def compute_future_projection(lat, lon, years_ahead, district_lookup, elevation_lookup, rainfall_lookup,
                                wb_model: WBModelWrapper, baselines: dict):
    if years_ahead not in config.YEARS_AHEAD_OPTIONS:
        return {"resolved": False, "message": f"years_ahead must be one of {config.YEARS_AHEAD_OPTIONS}."}

    district = district_lookup.resolve(lat, lon)
    if district is None:
        return {
            "lat": lat, "lon": lon, "resolved": False,
            "message": "Coordinate does not fall within any West Bengal district polygon.",
        }

    baseline = baselines.get(district)
    if baseline is None:
        return {
            "lat": lat, "lon": lon, "resolved": False, "district": district,
            "message": f"No rainfall trend baseline available for '{district}'. "
                       f"Run scripts/compute_baselines.py.",
        }

    dfsi_score = district_lookup.get_dfsi(district)
    elevation_m, elevation_source = elevation_lookup.get_elevation(lat, lon)
    clay_pct = _clay_lookup_get(district)
    rfactor = _get_rfactor(district)
    pressure_hpa, pressure_source = _get_pressure_hpa(lat, lon)

    current_date, is_proxy_date = _resolve_current_date()
    current_rain_features, current_warnings = rainfall_lookup.get_lag_and_sum_features(lat, lon, current_date)

    district_code = wb_model.district_code(district)
    if district_code is None:
        return {
            "lat": lat, "lon": lon, "resolved": False, "district": district,
            "message": f"District '{district}' has no encoder entry in the copied WB model.",
        }

    # --- CURRENT score ---
    current_heuristic = _heuristic_score(current_rain_features["rain_sum_7d"], elevation_m, clay_pct, rfactor, pressure_hpa)
    current_feature_row = {
        "district_enc": district_code, "year": current_date.year, "month": current_date.month,
        "elevation": elevation_m if elevation_m is not None else 0.0,
        "dfsi_score": dfsi_score if dfsi_score is not None else 0.0,
        **current_rain_features,
    }
    current_model_result = wb_model.predict(current_feature_row)

    # --- PROJECTED score ---
    target_year = config.BASELINE_YEAR + years_ahead
    slope = baseline["slope_mm_per_year"]
    intercept = baseline["intercept"]
    projected_total_mm = max(0.0, slope * target_year + intercept)
    baseline_total_mm = baseline["baseline_total_mm_actual"]

    trend_ratio = (projected_total_mm / baseline_total_mm) if baseline_total_mm > 0 else 1.0
    trend_ratio_raw = trend_ratio
    trend_ratio = max(config.TREND_RATIO_MIN, min(config.TREND_RATIO_MAX, trend_ratio))

    scaled_rain_features = {k: round(v * trend_ratio, 2) for k, v in current_rain_features.items()}

    projected_heuristic = _heuristic_score(scaled_rain_features["rain_sum_7d"], elevation_m, clay_pct, rfactor, pressure_hpa)
    projected_feature_row = {
        "district_enc": district_code, "year": target_year, "month": current_date.month,
        "elevation": elevation_m if elevation_m is not None else 0.0,
        "dfsi_score": dfsi_score if dfsi_score is not None else 0.0,
        **scaled_rain_features,
    }
    projected_model_result = wb_model.predict(projected_feature_row)

    return {
        "lat": lat, "lon": lon, "resolved": True,
        "district": district,
        "years_ahead": years_ahead,
        "baseline_year": config.BASELINE_YEAR,
        "target_year": target_year,
        "current_date_used": current_date.isoformat(),
        "current_date_is_proxy": is_proxy_date,
        "trend": {
            "slope_mm_per_year": round(slope, 3),
            "r_squared": baseline.get("r_squared"),
            "years_used_for_fit": baseline.get("years_used"),
            "trend_ratio_applied": round(trend_ratio, 3),
            "trend_ratio_was_clamped": round(trend_ratio_raw, 3) != round(trend_ratio, 3),
        },
        "current": {
            **current_heuristic,
            "wb_model": current_model_result,
            "rain_sum_7d": current_rain_features["rain_sum_7d"],
        },
        "projected": {
            **projected_heuristic,
            "wb_model": projected_model_result,
            "rain_sum_7d": scaled_rain_features["rain_sum_7d"],
        },
        "note": "Only rainfall is trend-projected. Atmospheric Trigger and every non-rainfall "
                "input are identical between current and projected. The WB model's 'year' field "
                "is set to the target year for feature-contract completeness only -- a model "
                "trained on 2018-2024 does not meaningfully extrapolate on a raw year value "
                "beyond that range; the scaled rainfall features are what actually drive any "
                "change in the projected prediction.",
        "raw_inputs": {
            "elevation_m": elevation_m, "elevation_source": elevation_source,
            "clay_pct": clay_pct, "r_factor": rfactor, "dfsi_score": dfsi_score,
            "pressure_hpa": pressure_hpa, "pressure_source": pressure_source,
        },
        "warnings": current_warnings,
    }
