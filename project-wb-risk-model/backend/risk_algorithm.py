"""
risk_algorithm.py

Computes the 4-component (or 3-component fallback) heuristic risk score,
AND runs the trained WB RandomForest model + real SHAP breakdown for the
WB Prediction Card. See the module-level design note at the top of this
document for why these are two deliberately separate signals.
"""

import json
from datetime import date, datetime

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
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


def _get_rfactor(district: str) -> float:
    """Lazy-loaded on first call -- matches the original architecture note
    that R-factor Distribution.xlsx loads lazily rather than at startup."""
    global _rfactor_df, _rfactor_district_col, _rfactor_col
    if _rfactor_df is None:
        print(f"[risk_algorithm] lazy-loading: {config.RFACTOR_XLSX}")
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
    # Imported lazily to avoid a circular import at module load time.
    from backend.utils.clay_lookup import get_clay_percent
    return get_clay_percent(district)


def _get_pressure_hpa(lat: float, lon: float):
    """Returns (pressure_hpa: float|None, source: str)."""
    if not config.OWM_API_KEY:
        return None, "no_key"
    try:
        resp = requests.get(
            config.OWM_URL,
            params={"lat": lat, "lon": lon, "appid": config.OWM_API_KEY},
            timeout=5,
        )
        if resp.status_code != 200:
            return None, "api_failed"
        data = resp.json()
        pressure = data.get("main", {}).get("pressure")
        return (float(pressure), "api") if pressure is not None else (None, "api_failed")
    except requests.RequestException:
        return None, "api_failed"


def _elevation_score(elevation_m, terrain_max):
    if elevation_m is None:
        elevation_m = config.ELEVATION_SCORE_CUTOFF_M
    frac = max(0.0, min(1.0, 1.0 - (elevation_m / config.ELEVATION_SCORE_CUTOFF_M)))
    return frac * (terrain_max * config.TERRAIN_ELEVATION_FRAC)


def _clay_score(clay_pct, terrain_max):
    frac = max(0.0, min(1.0, clay_pct / config.CLAY_SCORE_CUTOFF_PCT))
    return frac * (terrain_max * config.TERRAIN_CLAY_FRAC)


def _rfactor_score(rfactor, terrain_max):
    frac = max(0.0, min(1.0, (rfactor - config.RFACTOR_MIN) / (config.RFACTOR_MAX - config.RFACTOR_MIN)))
    return frac * (terrain_max * config.TERRAIN_RFACTOR_FRAC)


def _hydro_score(rain_sum_7d, hydro_max):
    frac = max(0.0, min(1.0, rain_sum_7d / config.HYDRO_SATURATION_MM))
    return frac * hydro_max


def _atmospheric_score(pressure_hpa, atm_max):
    if pressure_hpa is None:
        return atm_max * 0.3  # unknown pressure -> assume moderate risk, not zero
    frac = max(0.0, min(1.0,
        (config.ATM_PRESSURE_HIGH_HPA - pressure_hpa) / (config.ATM_PRESSURE_HIGH_HPA - config.ATM_PRESSURE_LOW_HPA)
    ))
    return frac * atm_max


def _risk_label(score):
    if score >= config.RISK_LABEL_HIGH:
        return "HIGH"
    if score >= config.RISK_LABEL_MODERATE:
        return "MODERATE"
    return "LOW"


def _resolve_scoring_date(explicit_date_str):
    if explicit_date_str:
        try:
            return datetime.strptime(explicit_date_str, "%Y-%m-%d").date(), False
        except ValueError:
            pass

    today = date.today()
    if today.year in config.TRAINING_YEARS or today.year == config.HOLDOUT_YEAR:
        return today, False

    proxy_date = date(config.FALLBACK_PROXY_YEAR, today.month, min(today.day, 28))
    return proxy_date, True


class WBModel:
    """Loads the trained RandomForest + builds the SHAP explainer once at
    startup. Requires models/model_wb_districts_v2.pkl (from
    scripts/train_wb_model.py) to already exist."""

    def __init__(self):
        print(f"[risk_algorithm] loading model: {config.MODEL_PATH}")
        self.model = joblib.load(config.MODEL_PATH)
        self.encoders = joblib.load(config.ENCODERS_PATH)
        with open(config.MODEL_METADATA_PATH) as f:
            self.metadata = json.load(f)
        print("[risk_algorithm] building SHAP TreeExplainer ...")
        self.explainer = shap.TreeExplainer(self.model)
        print("[risk_algorithm] WB model ready.")

    def district_code(self, district: str):
        return self.encoders["district_to_code"].get(district)

    def predict(self, feature_row: dict):
        X = pd.DataFrame([feature_row], columns=config.FEATURE_COLUMNS)

        flood_probability = float(self.model.predict_proba(X)[0][1])
        flood_predicted = bool(self.model.predict(X)[0])

        shap_values = self.explainer.shap_values(X)
        # SHAP's return shape varies by version -- handle the common cases.
        if isinstance(shap_values, list):
            sv = shap_values[1][0]           # older API: [class0_array, class1_array]
        else:
            arr = np.array(shap_values)
            if arr.ndim == 3:
                sv = arr[0, :, 1]             # newer API: (samples, features, classes)
            else:
                sv = arr[0]

        bucket_totals = {bucket: 0.0 for bucket in config.SHAP_BUCKET_MAP}
        for i, feature_name in enumerate(config.FEATURE_COLUMNS):
            for bucket, members in config.SHAP_BUCKET_MAP.items():
                if feature_name in members:
                    bucket_totals[bucket] += abs(float(sv[i]))
                    break

        total = sum(bucket_totals.values())
        shap_breakdown = {
            bucket: round((val / total) * 100, 1) if total > 0 else 0.0
            for bucket, val in bucket_totals.items()
        }

        return {
            "flood_predicted": flood_predicted,
            "flood_probability": round(flood_probability, 3),
            "shap_breakdown_pct": shap_breakdown,
        }


def compute_risk(lat, lon, district_lookup, elevation_lookup, rainfall_lookup, satellite_lookup,
                  wb_model: WBModel, explicit_date_str=None):
    scoring_date, is_proxy_date = _resolve_scoring_date(explicit_date_str)

    district = district_lookup.resolve(lat, lon)
    if district is None:
        return {
            "lat": lat, "lon": lon, "resolved": False,
            "message": "Coordinate does not fall within any West Bengal district polygon. "
                       "This project only covers West Bengal -- use project-panindia-risk-model elsewhere.",
        }

    dfsi_score = district_lookup.get_dfsi(district)
    elevation_m, elevation_source = elevation_lookup.get_elevation(lat, lon)
    clay_pct = _clay_lookup_get(district)
    rfactor = _get_rfactor(district)
    pressure_hpa, pressure_source = _get_pressure_hpa(lat, lon)

    rain_features, rain_warnings = rainfall_lookup.get_lag_and_sum_features(lat, lon, scoring_date)

    sat_result = satellite_lookup.get_flood_status(lat, lon)
    satellite_available = sat_result is not None

    if satellite_available:
        terrain_max, hydro_max, atm_max = config.TERRAIN_MAX_WITH_SAT, config.HYDRO_MAX_WITH_SAT, config.ATM_MAX_WITH_SAT
    else:
        terrain_max, hydro_max, atm_max = config.TERRAIN_MAX_NO_SAT, config.HYDRO_MAX_NO_SAT, config.ATM_MAX_NO_SAT

    terrain_score = round(
        _elevation_score(elevation_m, terrain_max) +
        _clay_score(clay_pct, terrain_max) +
        _rfactor_score(rfactor, terrain_max), 1
    )
    hydro_score = round(_hydro_score(rain_features["rain_sum_7d"], hydro_max), 1)
    atm_score = round(_atmospheric_score(pressure_hpa, atm_max), 1)

    components = {
        "terrain": {"score": terrain_score, "max": terrain_max},
        "hydrological": {"score": hydro_score, "max": hydro_max},
        "atmospheric": {"score": atm_score, "max": atm_max},
    }

    risk_score = terrain_score + hydro_score + atm_score
    if satellite_available:
        components["satellite"] = {"score": sat_result["satellite_score"], "max": config.SAT_MAX}
        risk_score += sat_result["satellite_score"]

    risk_score = round(min(100.0, risk_score), 1)

    district_code = wb_model.district_code(district)
    if district_code is not None:
        feature_row = {
            "district_enc": district_code,
            "year": scoring_date.year,
            "month": scoring_date.month,
            "elevation": elevation_m if elevation_m is not None else 0.0,
            "dfsi_score": dfsi_score if dfsi_score is not None else 0.0,
            **rain_features,
        }
        wb_result = wb_model.predict(feature_row)
        wb_result["district_code_used"] = district_code
    else:
        wb_result = {"error": f"District '{district}' has no encoder entry (wasn't in the training set)."}

    return {
        "lat": lat, "lon": lon, "resolved": True,
        "district": district,
        "scoring_date": scoring_date.isoformat(),
        "scoring_date_is_proxy": is_proxy_date,
        "risk_score": risk_score,
        "risk_label": _risk_label(risk_score),
        "contributing_factors": components,
        "satellite_available": satellite_available,
        "wb_model": wb_result,
        "raw_inputs": {
            "elevation_m": elevation_m,
            "elevation_source": elevation_source,
            "clay_pct": clay_pct,
            "r_factor": rfactor,
            "dfsi_score": dfsi_score,
            "pressure_hpa": pressure_hpa,
            "pressure_source": pressure_source,
            **rain_features,
        },
        "warnings": rain_warnings,
    }
