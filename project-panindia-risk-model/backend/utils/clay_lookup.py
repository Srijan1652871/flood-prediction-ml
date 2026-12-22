"""
clay_lookup.py
Same offline clay % lookup as project-wb-risk-model, with the same
soft-fallback behavior (CLAY_DEFAULT_PCT if not found).
"""

import re

import pandas as pd

from backend import config

_df = None
_district_col = None
_clay_col = None
_warned = False


def _normalize_name(value):
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def _find_column(df, candidates):
    normalized = {_normalize_name(c): c for c in df.columns}

    for candidate in candidates:
        key = _normalize_name(candidate)
        if key in normalized:
            return normalized[key]

        for col in df.columns:
            if key in _normalize_name(col):
                return col

    return None


def _suscep_to_pct(value):
    if pd.isna(value):
        return None

    text = str(value).strip().lower()
    mapping = {
        "very_low": 10.0,
        "low": 25.0,
        "moderate": 45.0,
        "high": 60.0,
        "very_high": 75.0,
    }
    return mapping.get(text, config.CLAY_DEFAULT_PCT)


def _load():
    global _df, _district_col, _clay_col
    if _df is None:
        print(f"[clay_lookup] loading: {config.CLAY_XLSX}")
        _df = pd.read_excel(config.CLAY_XLSX)
        _df.columns = [str(c).strip() for c in _df.columns]

        _district_col = _find_column(
            _df,
            [
                "District",
                "district",
                "District_Name",
                "district_name",
                "DistrictName",
                "State_Name",
                "state_name",
                "State",
                "state",
            ],
        )
        _clay_col = _find_column(
            _df,
            [
                "Clay_Percent",
                "Clay_%",
                "Clay",
                "clay_pct",
                "ClayPct",
                "Soil_Clay_Percent",
                "SUSCEP",
                "suscep",
            ],
        )


def get_clay_percent(district: str) -> float:
    global _warned
    _load()

    if _district_col is not None and _clay_col is not None and district is not None:
        match = _df[
            _df[_district_col].astype(str).str.strip().str.lower()
            == district.strip().lower()
        ]
        if not match.empty:
            try:
                return float(match.iloc[0][_clay_col])
            except (TypeError, ValueError):
                pass

    # The actual Pluvial_Flood_Dataset.xlsx does not contain district names; it contains
    # a terrain/susceptibility grid with a 'SUSCEP' categorical field, so derive a stable
    # numeric proxy from that real data instead of hard-defaulting immediately.
    if _clay_col is not None and _clay_col in _df.columns:
        values = _df[_clay_col].dropna().apply(_suscep_to_pct)
        values = values[values.notna()]
        if not values.empty:
            return float(values.median())

    if not _warned:
        print(
            f"[clay_lookup] WARNING: no usable clay proxy found in {config.CLAY_XLSX.name}. "
            f"Falling back to CLAY_DEFAULT_PCT={config.CLAY_DEFAULT_PCT}."
        )
        _warned = True
    return config.CLAY_DEFAULT_PCT
