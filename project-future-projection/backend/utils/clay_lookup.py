"""
clay_lookup.py
Same offline clay % lookup as the other WB-scope projects.
"""

import pandas as pd
from backend import config

_df = None
_district_col = None
_clay_col = None
_warned = False


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for c in candidates:
        if c.lower() in lower_map:
            return lower_map[c.lower()]
    return None


def _load():
    global _df, _district_col, _clay_col
    if _df is None:
        print(f"[clay_lookup] loading: {config.CLAY_XLSX}")
        _df = pd.read_excel(config.CLAY_XLSX)
        _df.columns = [str(c).strip() for c in _df.columns]
        _district_col = _find_column(_df, ["District", "district", "District_Name"])
        _clay_col = _find_column(_df, ["SUSCEP", "suscep", "Susceptibility", "Clay_Percent", "Clay_%", "Clay", "clay_pct"])


def get_clay_percent(district: str) -> float:
    global _warned
    _load()
    if _district_col is None or _clay_col is None or district is None:
        if not _warned:
            print(f"[clay_lookup] WARNING: expected columns not found in {config.CLAY_XLSX.name}. "
                  f"Falling back to CLAY_DEFAULT_PCT={config.CLAY_DEFAULT_PCT}.")
            _warned = True
        return config.CLAY_DEFAULT_PCT
    match = _df[_df[_district_col].astype(str).str.strip().str.lower() == district.strip().lower()]
    if match.empty:
        return config.CLAY_DEFAULT_PCT
    try:
        val = match.iloc[0][_clay_col]
        if pd.isna(val):
            return config.CLAY_DEFAULT_PCT
        if isinstance(val, str):
            val_str = val.strip().lower()
            if "very high" in val_str: return 60.0
            if "high" in val_str: return 40.0
            if "moderate" in val_str: return 25.0
            if "low" in val_str: return 10.0
            return config.CLAY_DEFAULT_PCT
        return float(val)
    except (TypeError, ValueError):
        return config.CLAY_DEFAULT_PCT
