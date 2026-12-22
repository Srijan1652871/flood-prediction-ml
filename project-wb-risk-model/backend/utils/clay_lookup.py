"""
clay_lookup.py
Offline soil clay % lookup from Pluvial_Flood_Dataset.xlsx. Falls back to
CLAY_DEFAULT_PCT if the district isn't found or the file's columns don't
match what's expected here -- soft dependency, not a hard failure point.
"""

import pandas as pd
from backend import config

_df = None
_district_col = None
_clay_col = None


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


def _load():
    global _df, _district_col, _clay_col
    if _df is None:
        print(f"[clay_lookup] loading: {config.CLAY_XLSX}")
        _df = pd.read_excel(config.CLAY_XLSX)
        _df.columns = [str(c).strip() for c in _df.columns]
        _district_col = _find_column(_df, ["District", "district", "District_Name"])
        _clay_col = _find_column(_df, ["Clay_Percent", "Clay_%", "Clay", "clay_pct"])


def get_clay_percent(district: str) -> float:
    _load()

    if _district_col is None or _clay_col is None or district is None:
        return config.CLAY_DEFAULT_PCT

    match = _df[_df[_district_col].astype(str).str.strip().str.lower() == district.strip().lower()]
    if match.empty:
        return config.CLAY_DEFAULT_PCT
    try:
        return float(match.iloc[0][_clay_col])
    except (TypeError, ValueError):
        return config.CLAY_DEFAULT_PCT
