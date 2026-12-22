"""
risk_algorithm.py

Heuristic 3-component score (Terrain/Hydro/Atmospheric) + the trained
pan-India XGBoost model's own prediction with SHAP breakdown.

Read the module-level note at the top of this document before trusting
any `pan_india_model` output -- it uses PROXY features (see
build_proxy_feature_row below), not the model's true native feature
space, because that space is 20 synthetic Kaggle-competition scores with
no direct real-world derivation.
"""

import json
from datetime import date, datetime

import joblib
import numpy as np
import pandas as pd
import requests
import shap

from backend import config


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


def _elevation_score(elevation_m, terrain_max, frac):
    if elevation_m is None:
        elevation_m = config.ELEVATION_SCORE_CUTOFF_M
    score_frac = max(0.0, min(1.0, 1.0 - (elevation_m / config.ELEVATION_SCORE_CUTOFF_M)))
    return score_frac * (terrain_max * frac)


def _clay_score(clay_pct, terrain_max, frac):
    score_frac = max(0.0, min(1.0, clay_pct / config.CLAY_SCORE_CUTOFF_PCT))
    return score_frac * (terrain_max * frac)


def _hydro_score(rain_sum_7d, hydro_max):
    frac = max(0.0, min(1.0, rain_sum_7d / config.HYDRO_SATURATION_MM))
    return frac * hydro_max


def _atmospheric_score(pressure_hpa, atm_max):
    if pressure_hpa is None:
        return atm_max * 0.3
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
    return date(config.FALLBACK_PROXY_YEAR, today.month, min(today.day, 28)), True


def build_proxy_feature_row(rain_sum_7d, elevation_m, dfsi_score, feature_stats):
    """Shared by live scoring AND the two real-world validation scripts.
    Only 3 of 20 features get real signal -- the rest default to their
    training-set mean (feature_stats[feat] = (min, max, mean))."""
    row = {}
    for feat in config.FEATURE_COLUMNS:
        fmin, fmax, fmean = feature_stats[feat]
        row[feat] = fmean

    if "MonsoonIntensity" in feature_stats and rain_sum_7d is not None:
        fmin, fmax, _ = feature_stats["MonsoonIntensity"]
        frac = max(0.0, min(1.0, rain_sum_7d / config.MONSOON_PROXY_SATURATION_MM))
        row["MonsoonIntensity"] = fmin + frac * (fmax - fmin)

    if "TopographyDrainage" in feature_stats and elevation_m is not None:
        fmin, fmax, _ = feature_stats["TopographyDrainage"]
        frac = max(0.0, min(1.0, 1.0 - (elevation_m / 500.0)))
        row["TopographyDrainage"] = fmin + frac * (fmax - fmin)

    if "IneffectiveDisasterPreparedness" in feature_stats and dfsi_score is not None:
        fmin, fmax, _ = feature_stats["IneffectiveDisasterPreparedness"]
        frac = max(0.0, min(1.0, dfsi_score / config.DFSI_PROXY_MAX))
        row["IneffectiveDisasterPreparedness"] = fmin + frac * (fmax - fmin)

    return row


class PanIndiaModel:
    def __init__(self):
        print(f"[risk_algorithm] loading model: {config.MODEL_PATH}")
        self.model = joblib.load(config.MODEL_PATH)
        with open(config.MODEL_METADATA_PATH) as f:
            self.metadata = json.load(f)
        self.feature_stats = {feat: tuple(vals) for feat, vals in self.metadata["feature_stats"].items()}
        print("[risk_algorithm] building SHAP TreeExplainer ...")
        self.explainer = shap.TreeExplainer(self.model)
        print("[risk_algorithm] pan-India model ready.")

    def predict(self, feature_row: dict):
        X = pd.DataFrame([feature_row], columns=config.FEATURE_COLUMNS)
        flood_probability = max(0.0, min(1.0, float(self.model.predict(X)[0])))

        shap_values = self.explainer.shap_values(X)
        sv = np.array(shap_values[0]) if isinstance(shap_values, list) else np.array(shap_values)[0]

        bucket_totals = {b: 0.0 for b in config.SHAP_BUCKET_MAP}
        for i, feat in enumerate(config.FEATURE_COLUMNS):
            for bucket, members in config.SHAP_BUCKET_MAP.items():
                if feat in members:
                    bucket_totals[bucket] += abs(float(sv[i]))
                    break
        total = sum(bucket_totals.values())
        shap_breakdown = {b: round((v / total) * 100, 1) if total > 0 else 0.0 for b, v in bucket_totals.items()}

        return {"flood_probability": round(flood_probability, 3), "shap_breakdown_pct": shap_breakdown}


def compute_risk(lat, lon, district_lookup, elevation_lookup, rainfall_lookup, pan_india_model: PanIndiaModel,
                  explicit_date_str=None):
    scoring_date, is_proxy_date = _resolve_scoring_date(explicit_date_str)

    district, state = district_lookup.resolve(lat, lon)
    if district is None:
        return {
            "lat": lat, "lon": lon, "resolved": False,
            "message": "Coordinate does not fall within any indexed Indian district "
                       "(ocean, outside India, or a shapefile gap).",
        }

    dfsi_score = district_lookup.get_dfsi(district)
    elevation_m, elevation_source = elevation_lookup.get_elevation(lat, lon)
    clay_pct = _clay_lookup_get(district)
    pressure_hpa, pressure_source = _get_pressure_hpa(lat, lon)
    rain_features, rain_warnings = rainfall_lookup.get_lag_and_sum_features(lat, lon, scoring_date)

    terrain_score = round(
        _elevation_score(elevation_m, config.TERRAIN_MAX, config.TERRAIN_ELEVATION_FRAC) +
        _clay_score(clay_pct, config.TERRAIN_MAX, config.TERRAIN_CLAY_FRAC), 1
    )
    hydro_score = round(_hydro_score(rain_features["rain_sum_7d"], config.HYDRO_MAX), 1)
    atm_score = round(_atmospheric_score(pressure_hpa, config.ATM_MAX), 1)
    risk_score = round(min(100.0, terrain_score + hydro_score + atm_score), 1)

    proxy_row = build_proxy_feature_row(rain_features["rain_sum_7d"], elevation_m, dfsi_score, pan_india_model.feature_stats)
    model_result = pan_india_model.predict(proxy_row)

    return {
        "lat": lat, "lon": lon, "resolved": True,
        "district": district, "state": state,
        "scoring_date": scoring_date.isoformat(), "scoring_date_is_proxy": is_proxy_date,
        "risk_score": risk_score, "risk_label": _risk_label(risk_score),
        "contributing_factors": {
            "terrain": {"score": terrain_score, "max": config.TERRAIN_MAX},
            "hydrological": {"score": hydro_score, "max": config.HYDRO_MAX},
            "atmospheric": {"score": atm_score, "max": config.ATM_MAX},
        },
        "pan_india_model": {
            **model_result,
            "feature_approximation": True,
            "proxy_sourced_features": config.PROXY_SOURCED_FEATURES,
            "note": "17 of 20 model features default to the training-set mean -- only the 3 "
                    "in proxy_sourced_features are informed by this location's real data.",
        },
        "raw_inputs": {
            "elevation_m": elevation_m, "elevation_source": elevation_source,
            "clay_pct": clay_pct, "dfsi_score": dfsi_score,
            "pressure_hpa": pressure_hpa, "pressure_source": pressure_source,
            **rain_features,
        },
        "warnings": rain_warnings,
    }
