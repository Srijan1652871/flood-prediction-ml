# md-5 — `project-panindia-risk-model/` — Full Source

Standalone project. Covers Feature 3 (non-WB half), Feature 4 (non-WB half — Terrain/Hydro/Atmospheric, no satellite).

## The most important thing to understand before running this project

The XGBoost model trains on the **Kaggle Playground Series S4E5** flood-probability schema: 20 synthetic, abstract feature *scores* (`MonsoonIntensity`, `TopographyDrainage`, `DamsQuality`, `PoliticalFactors`, etc.) predicting a continuous `FloodProbability` target. These are **not** real-world measurements — there's no way to derive a true `PoliticalFactors` value from a lat/lon pin. This is a genuine, structural limitation of using this dataset for live geographic inference, and it existed in the original app too, just undocumented.

This rebuild handles it honestly instead of pretending otherwise: `build_proxy_feature_row()` in `risk_algorithm.py` gives **3 of the 20 features** a real-data-informed value (`MonsoonIntensity` from rainfall, `TopographyDrainage` from elevation, `IneffectiveDisasterPreparedness` from DFSI). **The other 17 default to their training-set mean** — a neutral "no information" baseline rather than a fabricated number. Every API response includes `feature_approximation: true` and lists which fields are real vs. defaulted, so nothing is silently presented as more precise than it is.

This also affects validation: `flood_risk_dataset_india.csv` and the INDOFLOODS files almost certainly do **not** use these same 20 synthetic columns, so `validate_against_india_grounded.py` and `validate_against_real_events.py` can only check whether the *proxy-based* score correlates with real outcomes — not a true native-feature-space accuracy number. Read each script's docstring; they say this explicitly rather than reporting a number that looks more authoritative than it is.

One more correction from earlier planning: `ml_training/kaggle_holdout/test.csv` has **no true labels** (Kaggle never distributes them) — `validate_regression.py` cannot compute a real score against it locally. It generates a submission file you can optionally upload to Kaggle yourself. The genuinely trustworthy local number is the 15% split held out *during training* in `train_regression.py`, which never touches the training data.

**Auto-generated files:** `models/model_regression_v1.pkl`, `models/model_regression_v1_metadata.json` (from `train_regression.py`); `reports/validation_report.txt`, `reports/kaggle_submission.csv` (from `validate_regression.py`); `reports/india_grounded_validation.txt` (from `validate_against_india_grounded.py`); `reports/real_event_validation.csv` (from `validate_against_real_events.py`); `reports/feature_importance_regression.png` (from `feature_importance_regression.py`).

---

## File list

```
project-panindia-risk-model/
├── .env.example                              [hand-written]
├── requirements.txt                          [hand-written]
├── README.md                                 [hand-written]
├── backend/
│   ├── __init__.py                           [hand-written — empty]
│   ├── config.py                             [hand-written]
│   ├── risk_algorithm.py                     [hand-written]
│   ├── app.py                                [hand-written]
│   └── utils/
│       ├── __init__.py                       [hand-written — empty]
│       ├── elevation_lookup.py               [hand-written]
│       ├── rainfall_lookup.py                [hand-written]
│       ├── district_lookup.py                [hand-written]
│       └── clay_lookup.py                    [hand-written]
├── scripts/
│   ├── __init__.py                           [hand-written — empty]
│   ├── train_regression.py                   [hand-written]
│   ├── validate_regression.py                [hand-written]
│   ├── validate_against_india_grounded.py    [hand-written]
│   ├── validate_against_real_events.py       [hand-written]
│   └── feature_importance_regression.py      [hand-written]
├── models/
│   ├── model_regression_v1.pkl                    [🔧 AUTO-GENERATED, not shown]
│   └── model_regression_v1_metadata.json          [🔧 AUTO-GENERATED, not shown]
├── reports/
│   ├── validation_report.txt                      [🔧 AUTO-GENERATED, not shown]
│   ├── kaggle_submission.csv                       [🔧 AUTO-GENERATED, not shown]
│   ├── india_grounded_validation.txt               [🔧 AUTO-GENERATED, not shown]
│   ├── real_event_validation.csv                   [🔧 AUTO-GENERATED, not shown]
│   └── feature_importance_regression.png           [🔧 AUTO-GENERATED, not shown]
└── frontend/
    └── index.html                            [hand-written]
```

**Data this project reads (must exist in `data-lake/`):**
`terrain/merged/east_india_dem.tif`, `boundaries/India_District.shp`, `proneness/DFSI.csv`, `soil_erosivity/Pluvial_Flood_Dataset.xlsx`, `rainfall/annual/*.grd`, `rainfall/daily_2025/*.grd`, `ml_training/train.csv`, `ml_training/kaggle_holdout/{test.csv,sample_submission.csv}`, `ml_training/flood_risk_dataset_india.csv`, `ml_training/indofloods/{floodevents_indofloods.csv,precipitation_variables_indofloods.csv}`.

**Run order:**
```
python scripts/train_regression.py
python scripts/validate_regression.py
python scripts/validate_against_india_grounded.py
python scripts/validate_against_real_events.py
python backend/app.py
```

---

### `.env.example`
**Full path:** `project-panindia-risk-model/.env.example`

```
DATA_LAKE_PATH=../data-lake
OWM_API_KEY=your_key_here
HOST=0.0.0.0
PORT=5005
FLASK_DEBUG=true
```

---

### `requirements.txt`
**Full path:** `project-panindia-risk-model/requirements.txt`

```
Flask==3.0.3
xgboost==2.0.3
scikit-learn==1.4.2
shap==0.45.1
rasterio==1.3.10
geopandas==0.14.4
shapely==2.0.4
pandas==2.2.2
numpy==1.26.4
requests==2.31.0
python-dotenv==1.0.1
joblib==1.4.2
openpyxl==3.1.2
matplotlib==3.8.4
```

---

### `backend/__init__.py`
**Full path:** `project-panindia-risk-model/backend/__init__.py`

```python
# Intentionally empty -- makes `backend` importable as a package.
```

---

### `backend/config.py`
**Full path:** `project-panindia-risk-model/backend/config.py`

```python
"""
Configuration for project-panindia-risk-model.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_LAKE_PATH = Path(os.getenv("DATA_LAKE_PATH", "../data-lake")).resolve()

DEM_TIF = DATA_LAKE_PATH / "terrain" / "merged" / "east_india_dem.tif"
INDIA_DISTRICT_SHP = DATA_LAKE_PATH / "boundaries" / "India_District.shp"
DFSI_CSV = DATA_LAKE_PATH / "proneness" / "DFSI.csv"
CLAY_XLSX = DATA_LAKE_PATH / "soil_erosivity" / "Pluvial_Flood_Dataset.xlsx"

RAINFALL_ANNUAL_DIR = DATA_LAKE_PATH / "rainfall" / "annual"
RAINFALL_DAILY_2025_DIR = DATA_LAKE_PATH / "rainfall" / "daily_2025"
RAINFALL_ANNUAL_FILENAME_TEMPLATE = "rain_ind0.25_{yy}.grd"
RAINFALL_DAILY_2025_FILENAME_TEMPLATE = "rain_ind0.25_25_{mm:02d}_{dd:02d}.grd"

TRAIN_CSV = DATA_LAKE_PATH / "ml_training" / "train.csv"
KAGGLE_HOLDOUT_TEST_CSV = DATA_LAKE_PATH / "ml_training" / "kaggle_holdout" / "test.csv"
KAGGLE_SAMPLE_SUBMISSION_CSV = DATA_LAKE_PATH / "ml_training" / "kaggle_holdout" / "sample_submission.csv"
INDIA_GROUNDED_CSV = DATA_LAKE_PATH / "ml_training" / "flood_risk_dataset_india.csv"
INDOFLOODS_EVENTS_CSV = DATA_LAKE_PATH / "ml_training" / "indofloods" / "floodevents_indofloods.csv"
INDOFLOODS_PRECIP_CSV = DATA_LAKE_PATH / "ml_training" / "indofloods" / "precipitation_variables_indofloods.csv"

MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "model_regression_v1.pkl"
MODEL_METADATA_PATH = MODELS_DIR / "model_regression_v1_metadata.json"

REPORTS_DIR = BASE_DIR / "reports"
VALIDATION_REPORT_PATH = REPORTS_DIR / "validation_report.txt"
KAGGLE_SUBMISSION_PATH = REPORTS_DIR / "kaggle_submission.csv"
INDIA_GROUNDED_REPORT_PATH = REPORTS_DIR / "india_grounded_validation.txt"
REAL_EVENT_VALIDATION_CSV = REPORTS_DIR / "real_event_validation.csv"
FEATURE_IMPORTANCE_PNG = REPORTS_DIR / "feature_importance_regression.png"

# IMD grid format -- see project-rainfall-history/README.md for validation notes
GRID_LAT_START = 6.5
GRID_LON_START = 66.5
GRID_RESOLUTION = 0.25
GRID_NLAT = 129
GRID_NLON = 135
MISSING_VALUE = -999.0
GRID_DTYPE = ">f4"

TRAINING_YEARS = [2018, 2019, 2020, 2021, 2022, 2023, 2024]
HOLDOUT_YEAR = 2025

# --- Kaggle Playground S4E5 schema -- fixed contract, do not reorder ---
FEATURE_COLUMNS = [
    "MonsoonIntensity", "TopographyDrainage", "RiverManagement", "Deforestation",
    "Urbanization", "ClimateChange", "DamsQuality", "Siltation",
    "AgriculturalPractices", "Encroachments", "IneffectiveDisasterPreparedness",
    "DrainageSystems", "CoastalVulnerability", "Landslides", "Watersheds",
    "DeterioratingInfrastructure", "PopulationScore", "WetlandLoss",
    "InadequatePlanning", "PoliticalFactors",
]
TARGET_COLUMN = "FloodProbability"
ID_COLUMN = "id"

# Only these get a real-data-informed proxy at inference time -- see README.
PROXY_SOURCED_FEATURES = ["MonsoonIntensity", "TopographyDrainage", "IneffectiveDisasterPreparedness"]

SHAP_BUCKET_MAP = {
    "environmental_climate": ["MonsoonIntensity", "ClimateChange", "WetlandLoss", "CoastalVulnerability", "Landslides"],
    "infrastructure_water_mgmt": ["TopographyDrainage", "DamsQuality", "Siltation", "DrainageSystems",
                                   "Watersheds", "DeterioratingInfrastructure", "RiverManagement"],
    "human_policy": ["Deforestation", "Urbanization", "AgriculturalPractices", "Encroachments",
                      "IneffectiveDisasterPreparedness", "InadequatePlanning", "PoliticalFactors", "PopulationScore"],
}

# --- Heuristic score (3-component -- no satellite outside West Bengal) ---
TERRAIN_MAX = 40
HYDRO_MAX = 40
ATM_MAX = 20

TERRAIN_ELEVATION_FRAC = 0.6
TERRAIN_CLAY_FRAC = 0.4
ELEVATION_SCORE_CUTOFF_M = 100.0
CLAY_SCORE_CUTOFF_PCT = 60.0
CLAY_DEFAULT_PCT = 25.0

HYDRO_SATURATION_MM = 200.0
MONSOON_PROXY_SATURATION_MM = 300.0
DFSI_PROXY_MAX = 20.0

ATM_PRESSURE_LOW_HPA = 990.0
ATM_PRESSURE_HIGH_HPA = 1013.0

RISK_LABEL_HIGH = 70
RISK_LABEL_MODERATE = 40

FALLBACK_PROXY_YEAR = 2024

OWM_API_KEY = os.getenv("OWM_API_KEY", "")
OWM_URL = "https://api.openweathermap.org/data/2.5/weather"

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5005))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
```

---

### `backend/utils/__init__.py`
**Full path:** `project-panindia-risk-model/backend/utils/__init__.py`

```python
# Intentionally empty -- makes `backend.utils` importable as a package.
```

---

### `backend/utils/elevation_lookup.py`
**Full path:** `project-panindia-risk-model/backend/utils/elevation_lookup.py`

```python
"""
elevation_lookup.py

Local DEM first, Open-Elevation API fallback for anything outside the
DEM's coverage bbox (lat 21-27N, lon 85-89E). Most of India falls
OUTSIDE this box, so the fallback is the common path for this project,
not an edge case -- every live response reports which source was used.
"""

import requests
import rasterio

from backend import config


class ElevationLookup:
    def __init__(self):
        print(f"[elevation_lookup] opening DEM: {config.DEM_TIF}")
        self.dataset = rasterio.open(config.DEM_TIF)
        self.bounds = self.dataset.bounds
        self.nodata = self.dataset.nodata
        print(f"[elevation_lookup] DEM coverage: lat {self.bounds.bottom:.2f}-{self.bounds.top:.2f}, "
              f"lon {self.bounds.left:.2f}-{self.bounds.right:.2f} -- everything outside this "
              f"uses the Open-Elevation API fallback.")

    def get_elevation(self, lat: float, lon: float):
        """Returns (elevation_m: float|None, source: str)."""
        if self.bounds.left <= lon <= self.bounds.right and self.bounds.bottom <= lat <= self.bounds.top:
            value = next(self.dataset.sample([(lon, lat)]))[0]
            if not (self.nodata is not None and value == self.nodata) and value >= -400:
                return float(value), "dem"

        try:
            resp = requests.get(
                "https://api.open-elevation.com/api/v1/lookup",
                params={"locations": f"{lat},{lon}"},
                timeout=6,
            )
            if resp.status_code == 200:
                results = resp.json().get("results", [])
                if results:
                    return float(results[0]["elevation"]), "open_elevation_api"
        except requests.RequestException:
            pass

        return None, "unavailable"
```

---

### `backend/utils/rainfall_lookup.py`
**Full path:** `project-panindia-risk-model/backend/utils/rainfall_lookup.py`

```python
"""
rainfall_lookup.py
Same IMD 0.25-degree grid reader as project-wb-risk-model -- the grid is
national coverage, so no West-Bengal-only limitation here. See
project-rainfall-history/README.md for format-validation notes.
"""

import calendar
from datetime import date, timedelta

import numpy as np

from backend import config


def _is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_year(year):
    return 366 if _is_leap(year) else 365


def _latlon_to_index(lat, lon):
    lat_idx = int(round((lat - config.GRID_LAT_START) / config.GRID_RESOLUTION))
    lon_idx = int(round((lon - config.GRID_LON_START) / config.GRID_RESOLUTION))
    lat_idx = max(0, min(config.GRID_NLAT - 1, lat_idx))
    lon_idx = max(0, min(config.GRID_NLON - 1, lon_idx))
    return lat_idx, lon_idx


class RainfallLookup:
    def __init__(self):
        self._annual_cache = {}
        self._daily_2025_cache = {}
        print("[rainfall_lookup] preloading annual grids 2018-2024 ...")
        for year in config.TRAINING_YEARS:
            self._annual_cache[year] = self._read_annual_year(year)
        print("[rainfall_lookup] ready.")

    def _read_annual_year(self, year):
        yy = str(year)[-2:]
        filepath = config.RAINFALL_ANNUAL_DIR / config.RAINFALL_ANNUAL_FILENAME_TEMPLATE.format(yy=yy)
        if not filepath.exists():
            raise FileNotFoundError(f"Missing annual rainfall file: {filepath}")
        n_days = _days_in_year(year)
        expected = n_days * config.GRID_NLAT * config.GRID_NLON
        raw = np.fromfile(filepath, dtype=config.GRID_DTYPE, count=expected)
        if raw.size != expected:
            raise ValueError(f"{filepath.name}: expected {expected} values, got {raw.size}.")
        return raw.reshape(n_days, config.GRID_NLAT, config.GRID_NLON)

    def _read_daily_2025(self, month, day):
        key = (month, day)
        if key not in self._daily_2025_cache:
            filepath = config.RAINFALL_DAILY_2025_DIR / config.RAINFALL_DAILY_2025_FILENAME_TEMPLATE.format(mm=month, dd=day)
            if not filepath.exists():
                self._daily_2025_cache[key] = None
            else:
                expected = config.GRID_NLAT * config.GRID_NLON
                raw = np.fromfile(filepath, dtype=config.GRID_DTYPE, count=expected)
                if raw.size != expected:
                    raise ValueError(f"{filepath.name}: expected {expected} values, got {raw.size}.")
                self._daily_2025_cache[key] = raw.reshape(config.GRID_NLAT, config.GRID_NLON)
        return self._daily_2025_cache[key]

    def get_daily_value(self, lat: float, lon: float, d: date):
        lat_idx, lon_idx = _latlon_to_index(lat, lon)
        if d.year in self._annual_cache:
            grid = self._annual_cache[d.year]
            day_idx = d.timetuple().tm_yday - 1
            value = grid[day_idx, lat_idx, lon_idx]
            if value <= config.MISSING_VALUE + 1.0:
                return None, "missing"
            return float(value), "imd_annual"
        if d.year == 2025:
            daily_grid = self._read_daily_2025(d.month, d.day)
            if daily_grid is None:
                return None, "missing_daily_file"
            value = daily_grid[lat_idx, lon_idx]
            if value <= config.MISSING_VALUE + 1.0:
                return None, "missing"
            return float(value), "imd_daily_2025"
        return None, "year_not_covered"

    def get_lag_and_sum_features(self, lat: float, lon: float, end_date: date):
        warnings_set = set()

        def day_value(d):
            val, source = self.get_daily_value(lat, lon, d)
            if val is None:
                warnings_set.add(f"{d.isoformat()}: {source}")
                return 0.0
            return val

        lag_t1 = day_value(end_date - timedelta(days=1))
        lag_t3 = day_value(end_date - timedelta(days=3))
        lag_t7 = day_value(end_date - timedelta(days=7))
        sum_3d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 3))
        sum_7d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 7))
        sum_14d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 14))

        features = {
            "rain_lag_t1": round(lag_t1, 2), "rain_lag_t3": round(lag_t3, 2), "rain_lag_t7": round(lag_t7, 2),
            "rain_sum_3d": round(sum_3d, 2), "rain_sum_7d": round(sum_7d, 2), "rain_sum_14d": round(sum_14d, 2),
        }
        return features, sorted(warnings_set)
```

---

### `backend/utils/district_lookup.py`
**Full path:** `project-panindia-risk-model/backend/utils/district_lookup.py`

```python
"""
district_lookup.py
All-India point-in-polygon district resolution + DFSI join.
"""

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from backend import config

SHP_STATE_COLUMN = "NAME_1"
SHP_DISTRICT_COLUMN = "NAME_2"


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for c in candidates:
        if c.lower() in lower_map:
            return lower_map[c.lower()]
    return None


class DistrictLookup:
    def __init__(self):
        print(f"[district_lookup] loading shapefile: {config.INDIA_DISTRICT_SHP}")
        self.gdf = gpd.read_file(config.INDIA_DISTRICT_SHP)
        if self.gdf.crs is not None and self.gdf.crs.to_epsg() != 4326:
            self.gdf = self.gdf.to_crs(epsg=4326)
        if SHP_STATE_COLUMN not in self.gdf.columns or SHP_DISTRICT_COLUMN not in self.gdf.columns:
            raise ValueError(
                f"Expected columns {SHP_STATE_COLUMN}/{SHP_DISTRICT_COLUMN} not found. "
                f"Available: {list(self.gdf.columns)}."
            )

        self.dfsi_df = pd.read_csv(config.DFSI_CSV)
        self.dfsi_df.columns = [c.strip() for c in self.dfsi_df.columns]
        self.dfsi_district_col = _find_column(self.dfsi_df, ["District", "district"])
        self.dfsi_score_col = _find_column(self.dfsi_df, ["DFSI", "DFSI_Score", "Severity_Index"])
        print(f"[district_lookup] ready -- {len(self.gdf)} districts loaded.")

    def resolve(self, lat: float, lon: float):
        point = Point(lon, lat)
        matches = self.gdf[self.gdf.contains(point)]
        if matches.empty:
            return None, None
        row = matches.iloc[0]
        return str(row[SHP_DISTRICT_COLUMN]), str(row[SHP_STATE_COLUMN])

    def get_dfsi(self, district: str):
        if self.dfsi_district_col is None or self.dfsi_score_col is None or district is None:
            return None
        match = self.dfsi_df[
            self.dfsi_df[self.dfsi_district_col].astype(str).str.strip().str.lower() == district.strip().lower()
        ]
        if match.empty:
            return None
        try:
            return float(match.iloc[0][self.dfsi_score_col])
        except (TypeError, ValueError):
            return None
```

---

### `backend/utils/clay_lookup.py`
**Full path:** `project-panindia-risk-model/backend/utils/clay_lookup.py`

```python
"""
clay_lookup.py
Same offline clay % lookup as project-wb-risk-model, with the same
soft-fallback behavior (CLAY_DEFAULT_PCT if not found).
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
        _clay_col = _find_column(_df, ["Clay_Percent", "Clay_%", "Clay", "clay_pct"])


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
        return float(match.iloc[0][_clay_col])
    except (TypeError, ValueError):
        return config.CLAY_DEFAULT_PCT
```

---

### `backend/risk_algorithm.py`
**Full path:** `project-panindia-risk-model/backend/risk_algorithm.py`

```python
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
```

---

### `backend/app.py`
**Full path:** `project-panindia-risk-model/backend/app.py`

```python
"""
project-panindia-risk-model -- standalone Flask app.

Requires a trained model: run scripts/train_regression.py first.

Run:
    cd project-panindia-risk-model
    python backend/app.py
Then open:
    http://localhost:5005
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.risk_algorithm import PanIndiaModel, compute_risk

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

print("=" * 60)
print("project-panindia-risk-model starting up")
print("=" * 60)

if not config.MODEL_PATH.exists():
    raise FileNotFoundError(f"{config.MODEL_PATH} not found. Run scripts/train_regression.py first.")

district_lookup = DistrictLookup()
elevation_lookup = ElevationLookup()
rainfall_lookup = RainfallLookup()
pan_india_model = PanIndiaModel()

print("=" * 60)
print("project-panindia-risk-model ready.")
print("=" * 60)


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-panindia-risk-model",
        "model_metadata": {
            "algorithm": pan_india_model.metadata["algorithm"],
            "internal_holdout_metrics": pan_india_model.metadata["internal_holdout_metrics"],
        },
    })


@app.route("/api/flood-risk")
def flood_risk():
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")
    date_raw = request.args.get("date")

    if lat_raw is None or lon_raw is None:
        return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400
    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400
    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400

    result = compute_risk(lat, lon, district_lookup, elevation_lookup, rainfall_lookup, pan_india_model, date_raw)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
```

---

### `scripts/__init__.py`
**Full path:** `project-panindia-risk-model/scripts/__init__.py`

```python
# Intentionally empty -- makes `scripts` importable as a package.
```

---

### `scripts/train_regression.py`
**Full path:** `project-panindia-risk-model/scripts/train_regression.py`

```python
"""
train_regression.py

Trains model_regression_v1.pkl (XGBoost) on train.csv (Kaggle Playground
S4E5 schema). Computes per-feature (min, max, mean) and saves them into
metadata -- these ARE what build_proxy_feature_row() uses at inference
time. If train.csv doesn't have exactly the 20 expected column names,
this fails loudly rather than silently training on the wrong columns.

Run:
    cd project-panindia-risk-model
    python scripts/train_regression.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from xgboost import XGBRegressor

from backend import config


def main():
    if not config.TRAIN_CSV.exists():
        raise FileNotFoundError(f"{config.TRAIN_CSV} not found.")

    print(f"Loading {config.TRAIN_CSV} ...")
    df = pd.read_csv(config.TRAIN_CSV)
    print(f"Loaded {len(df)} rows, columns: {list(df.columns)}")

    missing = [c for c in config.FEATURE_COLUMNS + [config.TARGET_COLUMN] if c not in df.columns]
    if missing:
        raise ValueError(
            f"train.csv is missing expected columns: {missing}. Actual columns: {list(df.columns)}. "
            f"If your file uses different names, update FEATURE_COLUMNS / TARGET_COLUMN in config.py."
        )

    feature_stats = {
        feat: (float(df[feat].min()), float(df[feat].max()), float(df[feat].mean()))
        for feat in config.FEATURE_COLUMNS
    }

    X = df[config.FEATURE_COLUMNS]
    y = df[config.TARGET_COLUMN]
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.15, random_state=42)

    print(f"Training on {len(X_train)} rows, genuine held-out validation on {len(X_val)} rows.")

    model = XGBRegressor(
        n_estimators=400, max_depth=6, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_val)
    metrics = {
        "r2": round(r2_score(y_val, y_pred), 4),
        "rmse": round(mean_squared_error(y_val, y_pred, squared=False), 4),
        "mae": round(mean_absolute_error(y_val, y_pred), 4),
    }
    print("Genuine held-out validation metrics:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, config.MODEL_PATH)
    with open(config.MODEL_METADATA_PATH, "w") as f:
        json.dump({
            "algorithm": "XGBRegressor",
            "n_estimators": 400,
            "feature_columns": config.FEATURE_COLUMNS,
            "target_column": config.TARGET_COLUMN,
            "training_rows": len(df),
            "internal_holdout_metrics": metrics,
            "feature_stats": feature_stats,
            "note": "internal_holdout_metrics is a genuine 15% held-out split never seen "
                    "during training. See validate_regression.py for the Kaggle test.csv "
                    "submission-file generation (no local score possible there -- Kaggle "
                    "doesn't distribute test labels).",
        }, f, indent=2)

    print(f"\nSaved model to {config.MODEL_PATH}")
    print(f"Saved metadata (incl. feature_stats) to {config.MODEL_METADATA_PATH}")
    print("\nNext: python scripts/validate_regression.py")


if __name__ == "__main__":
    main()
```

---

### `scripts/validate_regression.py`
**Full path:** `project-panindia-risk-model/scripts/validate_regression.py`

```python
"""
validate_regression.py

1) Reprints the genuine held-out split metrics from training.
2) Generates a Kaggle-format submission file from test.csv. IMPORTANT:
   Kaggle does not distribute test.csv's true labels -- this script
   CANNOT compute a real score against it locally. Upload
   reports/kaggle_submission.csv to the Kaggle Playground Series S4E5
   competition page yourself for the actual score.

Run:
    cd project-panindia-risk-model
    python scripts/validate_regression.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd

from backend import config


def main():
    model = joblib.load(config.MODEL_PATH)
    with open(config.MODEL_METADATA_PATH) as f:
        metadata = json.load(f)

    report_lines = [
        "Pan-India Regression Model Validation",
        "",
        "1) Genuine held-out split (never seen during training):",
        f"   R^2:  {metadata['internal_holdout_metrics']['r2']}",
        f"   RMSE: {metadata['internal_holdout_metrics']['rmse']}",
        f"   MAE:  {metadata['internal_holdout_metrics']['mae']}",
        "",
    ]

    if config.KAGGLE_HOLDOUT_TEST_CSV.exists():
        test_df = pd.read_csv(config.KAGGLE_HOLDOUT_TEST_CSV)
        missing = [c for c in config.FEATURE_COLUMNS if c not in test_df.columns]
        if missing:
            report_lines.append(f"2) SKIPPED -- test.csv missing columns: {missing}")
        else:
            X_test = test_df[config.FEATURE_COLUMNS]
            predictions = model.predict(X_test)
            id_col = config.ID_COLUMN if config.ID_COLUMN in test_df.columns else test_df.columns[0]
            submission = pd.DataFrame({id_col: test_df[id_col], config.TARGET_COLUMN: predictions})

            config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            submission.to_csv(config.KAGGLE_SUBMISSION_PATH, index=False)

            report_lines += [
                "2) Kaggle official test.csv (NO local score possible -- labels are hidden):",
                f"   Predictions generated for {len(submission)} rows.",
                f"   Prediction range: [{predictions.min():.3f}, {predictions.max():.3f}], mean {predictions.mean():.3f}",
                f"   Submission file written to {config.KAGGLE_SUBMISSION_PATH}",
                "   Upload this to Kaggle yourself for the real score against hidden labels.",
            ]
    else:
        report_lines.append("2) SKIPPED -- ml_training/kaggle_holdout/test.csv not found.")

    report_text = "\n".join(report_lines)
    print("\n" + report_text)

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.VALIDATION_REPORT_PATH, "w") as f:
        f.write(report_text)
    print(f"\nWrote {config.VALIDATION_REPORT_PATH}")


if __name__ == "__main__":
    main()
```

---

### `scripts/validate_against_india_grounded.py`
**Full path:** `project-panindia-risk-model/scripts/validate_against_india_grounded.py`

```python
"""
validate_against_india_grounded.py

Checks whether the model's PROXY-based predictions correlate with real
flood outcomes in flood_risk_dataset_india.csv (real lat/lon, balanced).
This dataset almost certainly does not use the model's 20 synthetic
Kaggle columns, so this builds the same proxy row used for live scoring
rather than attempting a direct (and wrong) column match. This is a
signal-quality check (ROC-AUC), not a native-feature-space accuracy
number -- see the module note at the top of this document.

If lat/lon or the target column aren't auto-detected, add your actual
column names to the CANDIDATES lists below.

Run:
    cd project-panindia-risk-model
    python scripts/validate_against_india_grounded.py
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.metrics import roc_auc_score

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.risk_algorithm import build_proxy_feature_row

LAT_CANDIDATES = ["Latitude", "lat", "Lat"]
LON_CANDIDATES = ["Longitude", "lon", "Lon", "Long"]
TARGET_CANDIDATES = ["FloodOccurred", "Flood_Occurred", "Flood", "flood", "target", "label"]


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for c in candidates:
        if c.lower() in lower_map:
            return lower_map[c.lower()]
    return None


def main():
    if not config.INDIA_GROUNDED_CSV.exists():
        print(f"SKIPPED -- {config.INDIA_GROUNDED_CSV} not found.")
        return

    df = pd.read_csv(config.INDIA_GROUNDED_CSV)
    print(f"Loaded {len(df)} rows. Columns: {list(df.columns)}")

    lat_col = _find_column(df, LAT_CANDIDATES)
    lon_col = _find_column(df, LON_CANDIDATES)
    target_col = _find_column(df, TARGET_CANDIDATES)

    if lat_col is None or lon_col is None:
        print("ABORTED -- could not find lat/lon columns. Add your actual names to "
              "LAT_CANDIDATES/LON_CANDIDATES at the top of this script.")
        return
    if target_col is None:
        print("ABORTED -- could not find a binary flood-occurred target column. Add your "
              "actual name to TARGET_CANDIDATES at the top of this script.")
        return

    print("Loading model + lookups ...")
    model = joblib.load(config.MODEL_PATH)
    with open(config.MODEL_METADATA_PATH) as f:
        metadata = json.load(f)
    feature_stats = {feat: tuple(vals) for feat, vals in metadata["feature_stats"].items()}

    district_lookup = DistrictLookup()
    elevation_lookup = ElevationLookup()
    rainfall_lookup = RainfallLookup()

    predictions, true_labels = [], []
    for _, row in df.iterrows():
        lat, lon = float(row[lat_col]), float(row[lon_col])
        district, _state = district_lookup.resolve(lat, lon)
        dfsi_score = district_lookup.get_dfsi(district) if district else None
        elevation_m, _source = elevation_lookup.get_elevation(lat, lon)

        rain_features, _ = rainfall_lookup.get_lag_and_sum_features(lat, lon, date(2024, 8, 28))
        proxy_row = build_proxy_feature_row(rain_features["rain_sum_7d"], elevation_m, dfsi_score, feature_stats)

        X = pd.DataFrame([proxy_row], columns=config.FEATURE_COLUMNS)
        predictions.append(float(model.predict(X)[0]))
        true_labels.append(int(row[target_col]))

    try:
        auc = roc_auc_score(true_labels, predictions)
        auc_line = f"ROC-AUC: {auc:.4f}"
    except ValueError as e:
        auc_line = f"Could not compute ROC-AUC: {e}"

    report_lines = [
        "Pan-India Model vs. India-Grounded Real-World Dataset (PROXY FEATURES)",
        f"Rows evaluated: {len(df)}",
        auc_line,
        "0.5 = no better than random. Meaningfully above 0.5 means proxy-based scoring",
        "ranks real flood locations riskier than non-flood ones, despite not using the",
        "model's true native feature space.",
    ]
    report_text = "\n".join(report_lines)
    print("\n" + report_text)

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.INDIA_GROUNDED_REPORT_PATH, "w") as f:
        f.write(report_text)
    print(f"\nWrote {config.INDIA_GROUNDED_REPORT_PATH}")


if __name__ == "__main__":
    main()
```

---

### `scripts/validate_against_real_events.py`
**Full path:** `project-panindia-risk-model/scripts/validate_against_real_events.py`

```python
"""
validate_against_real_events.py

Checks whether the model assigns elevated flood probability to REAL
historical flood events (INDOFLOODS). These are all positive events (no
negative examples), so this reports a "hit rate" -- the fraction of real
events where predicted probability exceeds an approximate baseline --
rather than precision/recall. Same proxy-features caveat as
validate_against_india_grounded.py applies.

If GaugeID or the antecedent-rainfall column aren't auto-detected, add
your actual column names to the CANDIDATES lists below.

Run:
    cd project-panindia-risk-model
    python scripts/validate_against_real_events.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd

from backend import config
from backend.risk_algorithm import build_proxy_feature_row

GAUGE_ID_CANDIDATES = ["GaugeID", "Gauge_ID", "gauge_id", "StationID"]
ANTECEDENT_RAIN_CANDIDATES = ["T7d", "T_7d", "Rain_7d", "Antecedent_7d", "P7d"]


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for c in candidates:
        if c.lower() in lower_map:
            return lower_map[c.lower()]
    return None


def main():
    if not config.INDOFLOODS_EVENTS_CSV.exists() or not config.INDOFLOODS_PRECIP_CSV.exists():
        print(f"SKIPPED -- INDOFLOODS files not found under {config.INDOFLOODS_EVENTS_CSV.parent}")
        return

    events_df = pd.read_csv(config.INDOFLOODS_EVENTS_CSV)
    precip_df = pd.read_csv(config.INDOFLOODS_PRECIP_CSV)
    print(f"Loaded {len(events_df)} events, {len(precip_df)} precipitation rows.")
    print(f"Event columns: {list(events_df.columns)}")
    print(f"Precip columns: {list(precip_df.columns)}")

    gauge_col_events = _find_column(events_df, GAUGE_ID_CANDIDATES)
    gauge_col_precip = _find_column(precip_df, GAUGE_ID_CANDIDATES)
    rain7d_col = _find_column(precip_df, ANTECEDENT_RAIN_CANDIDATES)

    if gauge_col_events is None or gauge_col_precip is None:
        print("ABORTED -- could not find a GaugeID column in one or both files. Add your "
              "actual name to GAUGE_ID_CANDIDATES at the top of this script.")
        return
    if rain7d_col is None:
        print("ABORTED -- could not find a 7-day antecedent rainfall column. Add your "
              "actual name to ANTECEDENT_RAIN_CANDIDATES at the top of this script.")
        return

    merged = events_df.merge(precip_df, left_on=gauge_col_events, right_on=gauge_col_precip, how="inner")
    print(f"Joined to {len(merged)} rows.")

    model = joblib.load(config.MODEL_PATH)
    with open(config.MODEL_METADATA_PATH) as f:
        metadata = json.load(f)
    feature_stats = {feat: tuple(vals) for feat, vals in metadata["feature_stats"].items()}
    approx_baseline = sum(v[2] for v in feature_stats.values()) / len(feature_stats)

    rows = []
    for _, row in merged.iterrows():
        rain_7d = float(row[rain7d_col]) if pd.notna(row[rain7d_col]) else 0.0
        proxy_row = build_proxy_feature_row(rain_7d, None, None, feature_stats)
        X = pd.DataFrame([proxy_row], columns=config.FEATURE_COLUMNS)
        pred = float(model.predict(X)[0])
        rows.append({"gauge_id": row[gauge_col_events], "rain_7d": rain_7d, "predicted_probability": round(pred, 3)})

    results_df = pd.DataFrame(rows)
    hit_rate = (results_df["predicted_probability"] >= approx_baseline).mean()

    print(f"\nReal-event hit rate (predicted probability >= approx. baseline {approx_baseline:.3f}): "
          f"{hit_rate:.1%} of {len(results_df)} real events")

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results_df.to_csv(config.REAL_EVENT_VALIDATION_CSV, index=False)
    print(f"Wrote {config.REAL_EVENT_VALIDATION_CSV}")


if __name__ == "__main__":
    main()
```

---

### `scripts/feature_importance_regression.py`
**Full path:** `project-panindia-risk-model/scripts/feature_importance_regression.py`

```python
"""
feature_importance_regression.py
Plots the trained XGBoost model's built-in feature_importances_.

Run:
    cd project-panindia-risk-model
    python scripts/feature_importance_regression.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backend import config


def main():
    model = joblib.load(config.MODEL_PATH)
    importances = model.feature_importances_

    pairs = sorted(zip(config.FEATURE_COLUMNS, importances), key=lambda p: p[1])
    labels = [p[0] for p in pairs]
    values = [p[1] for p in pairs]

    plt.figure(figsize=(9, 7))
    plt.barh(labels, values, color="#2563eb")
    plt.xlabel("Feature Importance")
    plt.title("Pan-India Model -- Feature Importance")
    plt.tight_layout()

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(config.FEATURE_IMPORTANCE_PNG, dpi=150)
    print(f"Wrote {config.FEATURE_IMPORTANCE_PNG}")


if __name__ == "__main__":
    main()
```

---

### `frontend/index.html`
**Full path:** `project-panindia-risk-model/frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Pan-India Flood Risk Model</title>
<style>
  :root { --bg:#f5f7fa; --card-bg:#fff; --border:#dfe3ea; --text:#1c2430; --text-muted:#667085;
          --blue:#2563eb; --green:#1a9c5d; --amber:#c98a1a; --red:#c0392b; }
  * { box-sizing: border-box; }
  body { margin:0; font-family:-apple-system,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); padding:24px 16px 60px; }
  .wrap { max-width:680px; margin:0 auto; }
  h1 { font-size:22px; margin-bottom:4px; }
  .subtitle { color:var(--text-muted); font-size:14px; margin-bottom:20px; }
  .card { background:var(--card-bg); border:1px solid var(--border); border-radius:10px; padding:20px; margin-bottom:16px; }
  label { display:block; font-size:13px; font-weight:600; margin-bottom:6px; }
  .row { display:flex; gap:12px; margin-bottom:14px; } .row > div { flex:1; }
  input { width:100%; padding:10px 12px; border:1px solid var(--border); border-radius:6px; font-size:14px; }
  button { background:var(--blue); color:white; border:none; padding:11px 18px; border-radius:6px; font-size:14px; font-weight:600; cursor:pointer; width:100%; }
  button:disabled { opacity:0.5; cursor:not-allowed; }
  .score-row { display:flex; align-items:baseline; gap:12px; margin-bottom:6px; }
  .score-num { font-size:40px; font-weight:700; }
  .badge { display:inline-block; padding:4px 12px; border-radius:999px; font-size:13px; font-weight:700; color:white; }
  .badge-HIGH{background:var(--red);} .badge-MODERATE{background:var(--amber);} .badge-LOW{background:var(--green);}
  .bar-label { display:flex; justify-content:space-between; font-size:12px; color:var(--text-muted); margin-bottom:3px; }
  .bar-track { background:#eef1f5; border-radius:5px; height:10px; margin-bottom:12px; overflow:hidden; }
  .bar-fill { height:100%; border-radius:5px; }
  .section-title { font-size:12px; text-transform:uppercase; letter-spacing:0.04em; color:var(--text-muted); margin:4px 0 10px; }
  .error-box { background:#fdecea; border:1px solid #f3c1bb; color:var(--red); padding:12px 14px; border-radius:8px; font-size:14px; }
  .warn-box { background:#fff8e6; border:1px solid #f0d9a0; color:#8a6a1a; padding:10px 12px; border-radius:8px; font-size:12px; margin-top:10px; }
  .status-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--green); margin-right:6px; }
  .status-dot.down { background:var(--red); }
  #serverStatus { font-size:12px; color:var(--text-muted); margin-bottom:20px; }
  details { margin-top:8px; } summary { cursor:pointer; font-size:13px; color:var(--blue); }
  pre { font-size:11px; background:#f5f7fa; padding:10px; border-radius:6px; overflow-x:auto; }
  .note { font-size:12px; color:var(--text-muted); margin-top:10px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Pan-India Flood Risk Model</h1>
  <div class="subtitle">Heuristic 3-component score + XGBoost regressor (Kaggle S4E5 schema, proxy-fed).</div>
  <div id="serverStatus"><span class="status-dot" id="statusDot"></span><span id="statusText">Checking server…</span></div>

  <div class="card">
    <div class="row">
      <div><label>Latitude</label><input type="number" id="lat" step="0.0001" value="19.0760"></div>
      <div><label>Longitude</label><input type="number" id="lon" step="0.0001" value="72.8777"></div>
    </div>
    <button id="checkBtn">Check Flood Risk</button>
    <div class="note">Default coordinates are Mumbai — outside the local DEM's coverage, so elevation will use the Open-Elevation API fallback.</div>
  </div>

  <div id="results"></div>
</div>

<script>
  const API_BASE = "";
  const latInput = document.getElementById("lat");
  const lonInput = document.getElementById("lon");
  const checkBtn = document.getElementById("checkBtn");
  const resultsEl = document.getElementById("results");
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");

  async function checkHealth() {
    try {
      const res = await fetch(`${API_BASE}/api/health`);
      if (!res.ok) throw new Error();
      const data = await res.json();
      statusDot.classList.remove("down");
      statusText.textContent = `Server online — held-out R²: ${data.model_metadata.internal_holdout_metrics.r2}`;
    } catch {
      statusDot.classList.add("down");
      statusText.textContent = "Server unreachable — is backend/app.py running?";
    }
  }

  function factorBar(name, comp, color) {
    const pct = comp.max > 0 ? (comp.score / comp.max) * 100 : 0;
    return `<div class="bar-label"><span>${name}</span><span>${comp.score} / ${comp.max}</span></div>
            <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${color};"></div></div>`;
  }
  function shapBar(name, pct, color) {
    return `<div class="bar-label"><span>${name}</span><span>${pct}%</span></div>
            <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${color};"></div></div>`;
  }

  function renderResult(data) {
    if (!data.resolved) {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">${data.message}</div></div>`;
      return;
    }
    const cf = data.contributing_factors;
    const shap = data.pan_india_model.shap_breakdown_pct;

    const proxyNote = `<div class="warn-box">This model uses proxy features — only ${data.pan_india_model.proxy_sourced_features.join(", ")} are informed by real data for this location; the other 17 model inputs default to the training-set average. ${data.pan_india_model.note}</div>`;
    const elevNote = data.raw_inputs.elevation_source === "open_elevation_api"
      ? `<div class="note">Elevation source: live Open-Elevation API (outside local DEM coverage)</div>`
      : data.raw_inputs.elevation_source === "dem"
      ? `<div class="note">Elevation source: local DEM</div>`
      : `<div class="note">Elevation: unavailable</div>`;

    resultsEl.innerHTML = `
      <div class="card">
        <div class="score-row"><div class="score-num">${data.risk_score}</div><span class="badge badge-${data.risk_label}">${data.risk_label}</span></div>
        <div class="note">${data.district}, ${data.state} · scored against ${data.scoring_date}</div>
        ${elevNote}
        <div class="section-title" style="margin-top:16px;">Contributing Factors</div>
        ${factorBar("Terrain Proneness", cf.terrain, "#8b5cf6")}
        ${factorBar("Hydrological Load", cf.hydrological, "#2563eb")}
        ${factorBar("Atmospheric Trigger", cf.atmospheric, "#0891b2")}
      </div>

      <div class="card">
        <div class="section-title">Pan-India XGBoost Model — Separate Signal</div>
        ${proxyNote}
        <div class="bar-label" style="margin-top:10px;"><span>Predicted Flood Probability</span><span>${(data.pan_india_model.flood_probability * 100).toFixed(1)}%</span></div>
        <div class="section-title" style="margin-top:14px;">SHAP Breakdown</div>
        ${shapBar("Environmental & Climate", shap.environmental_climate, "#0891b2")}
        ${shapBar("Infrastructure & Water Mgmt", shap.infrastructure_water_mgmt, "#8b5cf6")}
        ${shapBar("Human & Policy Factors", shap.human_policy, "#94a3b8")}
      </div>

      <div class="card">
        <details><summary>View raw input values</summary><pre>${JSON.stringify(data.raw_inputs, null, 2)}</pre></details>
        ${data.warnings.length > 0 ? `<div class="warn-box">Rainfall data gaps: ${data.warnings.join("; ")}</div>` : ""}
      </div>
    `;
  }

  async function runCheck() {
    const lat = parseFloat(latInput.value), lon = parseFloat(lonInput.value);
    if (Number.isNaN(lat) || Number.isNaN(lon)) {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">Enter valid numeric latitude and longitude.</div></div>`;
      return;
    }
    checkBtn.disabled = true; checkBtn.textContent = "Checking…";
    resultsEl.innerHTML = `<div class="card">Loading…</div>`;
    try {
      const res = await fetch(`${API_BASE}/api/flood-risk?lat=${lat}&lon=${lon}`);
      const data = await res.json();
      if (!res.ok) resultsEl.innerHTML = `<div class="card"><div class="error-box">${data.error || "Request failed."}</div></div>`;
      else renderResult(data);
    } catch {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">Could not reach the server. Is backend/app.py running on port 5005?</div></div>`;
    } finally {
      checkBtn.disabled = false; checkBtn.textContent = "Check Flood Risk";
    }
  }

  checkBtn.addEventListener("click", runCheck);
  checkHealth();
</script>
</body>
</html>
```

---

### `README.md`
**Full path:** `project-panindia-risk-model/README.md`

```markdown
# project-panindia-risk-model

Standalone service for Feature 3 (non-WB) and Feature 4 (non-WB, 3-component).

## Read this before trusting any output

This model's native feature space is the Kaggle Playground S4E5 schema —
20 synthetic scores, not real measurements. Live scoring and validation
against real datasets both use PROXY features (only 3 of 20 informed by
real data — see the top of the full-source document). Every API response
says so explicitly via `feature_approximation` and `proxy_sourced_features`.

## Setup and run order

1. `cp .env.example .env`, set `DATA_LAKE_PATH` and `OWM_API_KEY`.
2. `pip install -r requirements.txt`
3. `python scripts/train_regression.py` — trains + saves genuine held-out R²/RMSE/MAE
4. `python scripts/validate_regression.py` — reprints that metric + generates a Kaggle submission file (no local score possible against test.csv — see script docstring)
5. `python scripts/validate_against_india_grounded.py` — ROC-AUC of proxy-based scoring vs. real India-grounded outcomes
6. `python scripts/validate_against_real_events.py` — real-event hit rate against INDOFLOODS
7. `python backend/app.py`, open `http://localhost:5005`

## If a validation script says "ABORTED — could not find column X"

Open the dataset in a text editor / spreadsheet, note its actual column
names, and add them to the `_CANDIDATES` list at the top of the relevant
script. This is expected the first time you run against your real files —
the scripts are written to fail loudly and tell you exactly what to fix
rather than silently using the wrong column.

## API contract

`GET /api/flood-risk?lat={lat}&lon={lon}&date={optional YYYY-MM-DD}`

Response shape matches project-wb-risk-model's, minus the `satellite`
component and the WB Prediction Card, plus `pan_india_model.feature_approximation`
and `proxy_sourced_features`.

## Status

- [ ] `train_regression.py` run, held-out R² reviewed
- [ ] `validate_against_india_grounded.py` ROC-AUC meaningfully above 0.5
- [ ] `validate_against_real_events.py` hit rate reviewed
- [ ] Live request for a location outside the DEM bbox correctly shows `elevation_source: open_elevation_api`
- [ ] **READY** once all four above are checked
```

---

## Next

Send **`generate md-6`** for `project-image-segmentation` — already covered below in this response.
