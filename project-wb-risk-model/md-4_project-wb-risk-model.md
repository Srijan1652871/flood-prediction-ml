# md-4 — `project-wb-risk-model/` — Full Source

Standalone project. Covers Feature 3 (WB half), Feature 4 (WB half + satellite component), and the WB District Prediction Card. This is the first real ML model in the sequence.

## Two design decisions made explicit up front (read this before running anything)

**1. How the "Contributing Factors" bars relate to the Risk Score — resolved cleanly this time.**
Earlier reviews of this project flagged that showing SHAP-derived bars next to a heuristic-computed score was misleading (the bars didn't actually explain the number above them). This rebuild avoids that by keeping two honestly separate signals instead of blending them:
- `risk_score` (0–100) is the **heuristic** Terrain + Hydrological + Atmospheric + Satellite sum. `contributing_factors` in the API response is that same sum's own components — it explains `risk_score` *exactly*, by construction, because it *is* `risk_score`'s components. No black box here at all.
- `wb_model` is a **separate** block: the trained RandomForest's own `flood_predicted` / `flood_probability`, with a real SHAP breakdown explaining *that* prediction. It is not claimed to explain `risk_score` — the UI labels it distinctly ("What drives the ML model's classification") so nothing is presented as explaining a number it doesn't actually explain.

**2. Training labels are generated from real Sentinel-1 data, with one documented simplification.**
The Copernicus flood-extent rasters (`WB_flood_{year}.tif`) give one flood mask per **year**, not per month, but the model's feature schema includes `month`. `scripts/generate_labels_from_sentinel.py` resolves this by assigning `flood=1` only to the single monsoon month with the peak rainfall total for a district-year flagged as flooded, and `flood=0` to that district's other monsoon months — giving `month` real, defensible meaning without fabricating ground truth that doesn't exist. Full reasoning is in that script's docstring.

**Auto-generated files in this project:**
- `data/generated/wb_flood_labels_2018_2024_enriched.csv` — produced by `scripts/generate_labels_from_sentinel.py`
- `models/model_wb_districts_v2.pkl`, `models/model_wb_districts_v2_metadata.json`, `models/label_encoders_wb.pkl` — produced by `scripts/train_wb_model.py`
- `reports/validation_report.txt` — produced by `scripts/validate_wb_model.py`
- `reports/backtest_results.csv` — produced by `scripts/backtest_wb.py`
- `reports/feature_importance_wb.png` — produced by `scripts/feature_importance_wb.py`

None of these are shown below (they're not source code) — but every script that produces them is shown in full.

---

## File list

```
project-wb-risk-model/
├── .env.example                            [hand-written]
├── requirements.txt                        [hand-written]
├── README.md                               [hand-written]
├── backend/
│   ├── __init__.py                         [hand-written — empty]
│   ├── config.py                           [hand-written]
│   ├── risk_algorithm.py                   [hand-written]
│   ├── satellite_lookup.py                 [hand-written]
│   ├── app.py                              [hand-written]
│   └── utils/
│       ├── __init__.py                     [hand-written — empty]
│       ├── elevation_lookup.py             [hand-written]
│       ├── rainfall_lookup.py              [hand-written]
│       ├── district_lookup.py              [hand-written]
│       └── clay_lookup.py                  [hand-written]
├── scripts/
│   ├── __init__.py                         [hand-written — empty]
│   ├── generate_labels_from_sentinel.py    [hand-written]
│   ├── train_wb_model.py                   [hand-written]
│   ├── validate_wb_model.py                [hand-written]
│   ├── backtest_wb.py                      [hand-written]
│   └── feature_importance_wb.py            [hand-written]
├── data/generated/
│   └── wb_flood_labels_2018_2024_enriched.csv   [🔧 AUTO-GENERATED, not shown]
├── models/
│   ├── model_wb_districts_v2.pkl                [🔧 AUTO-GENERATED, not shown]
│   ├── model_wb_districts_v2_metadata.json      [🔧 AUTO-GENERATED, not shown]
│   └── label_encoders_wb.pkl                    [🔧 AUTO-GENERATED, not shown]
├── reports/
│   ├── validation_report.txt                    [🔧 AUTO-GENERATED, not shown]
│   ├── backtest_results.csv                     [🔧 AUTO-GENERATED, not shown]
│   └── feature_importance_wb.png                [🔧 AUTO-GENERATED, not shown]
└── frontend/
    └── index.html                          [hand-written]
```

**Data this project reads (must already exist in `data-lake/`):**
`terrain/merged/east_india_dem.tif`, `boundaries/west_bengal_districts.shp`, `proneness/DFSI.csv`, `soil_erosivity/Pluvial_Flood_Dataset.xlsx`, `soil_erosivity/R-factor Distribution.xlsx`, `rainfall/annual/rain_ind0.25_18.grd`…`_24.grd`, `rainfall/daily_2025/*.grd`, `flood_extent/WB_flood_2018.tif`…`WB_flood_2025.tif`.

**Run order (nothing works until these three have run once, in order):**
```
python scripts/generate_labels_from_sentinel.py
python scripts/train_wb_model.py
python scripts/validate_wb_model.py     # the real accuracy check — read this before trusting anything
python backend/app.py
```

---

### `.env.example`
**Full path:** `project-wb-risk-model/.env.example`

```
# Path to the shared data-lake/ folder
DATA_LAKE_PATH=../data-lake

# OpenWeatherMap key -- used ONLY for the Atmospheric Trigger component
# (live surface pressure). Get a free key at https://openweathermap.org/api
OWM_API_KEY=your_key_here

HOST=0.0.0.0
PORT=5004
FLASK_DEBUG=true
```

---

### `requirements.txt`
**Full path:** `project-wb-risk-model/requirements.txt`

```
Flask==3.0.3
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
**Full path:** `project-wb-risk-model/backend/__init__.py`

```python
# Intentionally empty -- makes `backend` importable as a package.
```

---

### `backend/config.py`
**Full path:** `project-wb-risk-model/backend/config.py`

```python
"""
Configuration for project-wb-risk-model.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_LAKE_PATH = Path(os.getenv("DATA_LAKE_PATH", "../data-lake")).resolve()

# --- data-lake paths (read-only) ---
DEM_TIF = DATA_LAKE_PATH / "terrain" / "merged" / "east_india_dem.tif"
WB_DISTRICTS_SHP = DATA_LAKE_PATH / "boundaries" / "west_bengal_districts.shp"
DFSI_CSV = DATA_LAKE_PATH / "proneness" / "DFSI.csv"
CLAY_XLSX = DATA_LAKE_PATH / "soil_erosivity" / "Pluvial_Flood_Dataset.xlsx"
RFACTOR_XLSX = DATA_LAKE_PATH / "soil_erosivity" / "R-factor Distribution.xlsx"

RAINFALL_ANNUAL_DIR = DATA_LAKE_PATH / "rainfall" / "annual"
RAINFALL_DAILY_2025_DIR = DATA_LAKE_PATH / "rainfall" / "daily_2025"
RAINFALL_ANNUAL_FILENAME_TEMPLATE = "rain_ind0.25_{yy}.grd"
RAINFALL_DAILY_2025_FILENAME_TEMPLATE = "rain_ind0.25_25_{mm:02d}_{dd:02d}.grd"

FLOOD_EXTENT_DIR = DATA_LAKE_PATH / "flood_extent"
WB_FLOOD_TIF_TEMPLATE = "WB_flood_{year}.tif"  # used for 2018-2024 (training) and 2025 (live + holdout)

# --- project-local, generated (see file list header for what makes these) ---
GENERATED_DIR = BASE_DIR / "data" / "generated"
ENRICHED_LABELS_CSV = GENERATED_DIR / "wb_flood_labels_2018_2024_enriched.csv"

MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "model_wb_districts_v2.pkl"
MODEL_METADATA_PATH = MODELS_DIR / "model_wb_districts_v2_metadata.json"
ENCODERS_PATH = MODELS_DIR / "label_encoders_wb.pkl"

REPORTS_DIR = BASE_DIR / "reports"
VALIDATION_REPORT_PATH = REPORTS_DIR / "validation_report.txt"
BACKTEST_RESULTS_PATH = REPORTS_DIR / "backtest_results.csv"
FEATURE_IMPORTANCE_PNG = REPORTS_DIR / "feature_importance_wb.png"

# --- IMD grid format -- see project-rainfall-history/README.md for validation notes ---
GRID_LAT_START = 6.5
GRID_LON_START = 66.5
GRID_RESOLUTION = 0.25
GRID_NLAT = 129
GRID_NLON = 135
MISSING_VALUE = -999.0
GRID_DTYPE = ">f4"  # flip to '<f4' if values look wrong

MONSOON_MONTHS = [6, 7, 8, 9, 10]
TRAINING_YEARS = [2018, 2019, 2020, 2021, 2022, 2023, 2024]
HOLDOUT_YEAR = 2025

# --- ML feature schema -- fixed contract, do not reorder without retraining ---
FEATURE_COLUMNS = [
    "district_enc", "year", "month", "elevation", "dfsi_score",
    "rain_lag_t1", "rain_lag_t3", "rain_lag_t7",
    "rain_sum_3d", "rain_sum_7d", "rain_sum_14d",
]

SHAP_BUCKET_MAP = {
    "terrain": ["elevation", "dfsi_score"],
    "hydrological": ["rain_lag_t1", "rain_lag_t3", "rain_lag_t7", "rain_sum_3d", "rain_sum_7d", "rain_sum_14d"],
    "context": ["district_enc", "year", "month"],
}

# --- Sentinel-1 label generation ---
FLOOD_PIXEL_THRESHOLD = 0.02   # >=2% of a district's pixels flagged flooded -> "flooded that year"
FLOOD_PIXEL_VALUE = 1          # value in WB_flood_*.tif marking a flooded pixel

# --- Heuristic score component maxima ---
TERRAIN_MAX_WITH_SAT = 30
HYDRO_MAX_WITH_SAT = 35
ATM_MAX_WITH_SAT = 15
SAT_MAX = 20

TERRAIN_MAX_NO_SAT = 40
HYDRO_MAX_NO_SAT = 40
ATM_MAX_NO_SAT = 20

TERRAIN_ELEVATION_FRAC = 0.5
TERRAIN_CLAY_FRAC = 0.25
TERRAIN_RFACTOR_FRAC = 0.25

ELEVATION_SCORE_CUTOFF_M = 100.0
CLAY_SCORE_CUTOFF_PCT = 60.0
CLAY_DEFAULT_PCT = 25.0
RFACTOR_MIN = 2000.0
RFACTOR_MAX = 9000.0
RFACTOR_DEFAULT = 5000.0

HYDRO_SATURATION_MM = 200.0

ATM_PRESSURE_LOW_HPA = 990.0
ATM_PRESSURE_HIGH_HPA = 1013.0

SAT_BASE_POINTS = 15.0
SAT_WINDOW_SIZE_PX = 100

RISK_LABEL_HIGH = 70
RISK_LABEL_MODERATE = 40

# --- Live scoring "today" fallback ---
# IMD grids only run through 2024 (annual) / Oct 2025 (daily). A live
# request with no explicit ?date= maps today's month/day onto this year
# instead, and the response flags scoring_date_is_proxy=true.
FALLBACK_PROXY_YEAR = 2024

# --- External API (Atmospheric Trigger only) ---
OWM_API_KEY = os.getenv("OWM_API_KEY", "")
OWM_URL = "https://api.openweathermap.org/data/2.5/weather"

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5004))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
```

---

### `backend/utils/__init__.py`
**Full path:** `project-wb-risk-model/backend/utils/__init__.py`

```python
# Intentionally empty -- makes `backend.utils` importable as a package.
```

---

### `backend/utils/elevation_lookup.py`
**Full path:** `project-wb-risk-model/backend/utils/elevation_lookup.py`

```python
"""
elevation_lookup.py

Point-sampling reader for the merged NASA SRTM DEM. Uses rasterio's
.sample() so the 292MB raster is never fully loaded into memory -- only
the requested pixel is read from disk per call.
"""

import rasterio
from backend import config


class ElevationLookup:
    def __init__(self):
        print(f"[elevation_lookup] opening DEM: {config.DEM_TIF}")
        self.dataset = rasterio.open(config.DEM_TIF)
        self.bounds = self.dataset.bounds
        self.nodata = self.dataset.nodata
        print(f"[elevation_lookup] ready -- coverage lat {self.bounds.bottom:.2f}-{self.bounds.top:.2f}, "
              f"lon {self.bounds.left:.2f}-{self.bounds.right:.2f}")

    def get_elevation(self, lat: float, lon: float):
        """Returns (elevation_m: float|None, source: str)."""
        if not (self.bounds.left <= lon <= self.bounds.right and self.bounds.bottom <= lat <= self.bounds.top):
            return None, "out_of_dem_coverage"

        value = next(self.dataset.sample([(lon, lat)]))[0]

        if self.nodata is not None and value == self.nodata:
            return None, "nodata"
        if value < -400:  # sanity guard against garbage reads
            return None, "nodata"

        return float(value), "dem"
```

---

### `backend/utils/rainfall_lookup.py`
**Full path:** `project-wb-risk-model/backend/utils/rainfall_lookup.py`

```python
"""
rainfall_lookup.py

Point-value + lag/sum feature computation from IMD 0.25-degree gridded
rainfall. Reads the full-year 2018-2024 annual files AND the individual
daily 2025 files. Same binary format as project-rainfall-history -- run
that project's cross_validate_rainfall.py first if you haven't already
confirmed GRID_DTYPE is correct for your files.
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
        """Returns (mm: float|None, source: str) for a single calendar date."""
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
        """
        rain_lag_t1/t3/t7  -- single-day value exactly N days before end_date
        rain_sum_3d/7d/14d -- cumulative sum over the N days ending on (and
                               including) end_date
        Returns (features: dict, warnings: list[str]).
        """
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
            "rain_lag_t1": round(lag_t1, 2),
            "rain_lag_t3": round(lag_t3, 2),
            "rain_lag_t7": round(lag_t7, 2),
            "rain_sum_3d": round(sum_3d, 2),
            "rain_sum_7d": round(sum_7d, 2),
            "rain_sum_14d": round(sum_14d, 2),
        }
        return features, sorted(warnings_set)

    def get_monthly_total(self, lat: float, lon: float, year: int, month: int):
        """Used by generate_labels_from_sentinel.py to find each district-year's
        peak-rainfall monsoon month. Annual-file years only."""
        if year not in self._annual_cache:
            return 0.0
        grid = self._annual_cache[year]
        lat_idx, lon_idx = _latlon_to_index(lat, lon)

        n_days_in_month = calendar.monthrange(year, month)[1]
        total = 0.0
        for day in range(1, n_days_in_month + 1):
            d = date(year, month, day)
            day_idx = d.timetuple().tm_yday - 1
            value = grid[day_idx, lat_idx, lon_idx]
            if value > config.MISSING_VALUE + 1.0:
                total += value
        return round(total, 2)
```

---

### `backend/utils/district_lookup.py`
**Full path:** `project-wb-risk-model/backend/utils/district_lookup.py`

```python
"""
district_lookup.py
WB-only point-in-polygon district resolution + DFSI join. Also exposes
district centroids and the full district name list, used once by
train_wb_model.py to build the encoder.
"""

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from backend import config

SHP_DISTRICT_COLUMN_CANDIDATES = ["district", "District", "DISTRICT", "NAME_2", "District_Name"]


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


class DistrictLookup:
    def __init__(self):
        print(f"[district_lookup] loading WB shapefile: {config.WB_DISTRICTS_SHP}")
        self.gdf = gpd.read_file(config.WB_DISTRICTS_SHP)
        if self.gdf.crs is not None and self.gdf.crs.to_epsg() != 4326:
            self.gdf = self.gdf.to_crs(epsg=4326)

        self.district_col = _find_column(self.gdf, SHP_DISTRICT_COLUMN_CANDIDATES)
        if self.district_col is None:
            raise ValueError(
                f"Could not find a district-name column in {config.WB_DISTRICTS_SHP}. "
                f"Available columns: {list(self.gdf.columns)}."
            )

        print(f"[district_lookup] loading DFSI.csv: {config.DFSI_CSV}")
        self.dfsi_df = pd.read_csv(config.DFSI_CSV)
        self.dfsi_df.columns = [c.strip() for c in self.dfsi_df.columns]
        self.dfsi_district_col = _find_column(self.dfsi_df, ["District", "district", "District_Name"])
        self.dfsi_score_col = _find_column(self.dfsi_df, ["DFSI", "DFSI_Score", "dfsi_score", "Severity_Index"])

        print(f"[district_lookup] ready -- {len(self.gdf)} WB district polygons loaded.")

    def resolve(self, lat: float, lon: float):
        point = Point(lon, lat)
        matches = self.gdf[self.gdf.contains(point)]
        if matches.empty:
            return None
        return str(matches.iloc[0][self.district_col])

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

    def all_district_centroids(self):
        centroids = {}
        for _, row in self.gdf.iterrows():
            name = str(row[self.district_col])
            centroid = row.geometry.centroid
            centroids[name] = (centroid.y, centroid.x)  # (lat, lon)
        return centroids

    def all_district_names(self):
        return sorted(self.gdf[self.district_col].astype(str).unique().tolist())
```

---

### `backend/utils/clay_lookup.py`
**Full path:** `project-wb-risk-model/backend/utils/clay_lookup.py`

```python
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
_warned = False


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
    global _warned
    _load()

    if _district_col is None or _clay_col is None or district is None:
        if not _warned:
            print(f"[clay_lookup] WARNING: could not find expected columns in "
                  f"{config.CLAY_XLSX.name} (found: {list(_df.columns) if _df is not None else '?'}). "
                  f"Falling back to CLAY_DEFAULT_PCT={config.CLAY_DEFAULT_PCT} for all requests.")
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

### `backend/satellite_lookup.py`
**Full path:** `project-wb-risk-model/backend/satellite_lookup.py`

```python
"""
satellite_lookup.py

Reads the Copernicus GFM WB_flood_2025.tif flood mask for the live
Satellite Flood Extent Score component. `read_year_tif()` is also
imported directly by the training/validation scripts to read the
2018-2024 (and 2025-holdout) masks for label generation.
"""

import rasterio
from rasterio.windows import Window

from backend import config


def read_year_tif(year: int):
    """Opens WB_flood_{year}.tif. Use as a context manager (`with`) or
    call .close() when done -- callers own the lifecycle."""
    filepath = config.FLOOD_EXTENT_DIR / config.WB_FLOOD_TIF_TEMPLATE.format(year=year)
    if not filepath.exists():
        raise FileNotFoundError(f"Missing flood extent file: {filepath}")
    return rasterio.open(filepath)


class SatelliteLookup:
    """Live-inference lookup against the 2025 flood mask ONLY. For
    training-time label generation across 2018-2024, use read_year_tif()
    directly (see scripts/generate_labels_from_sentinel.py)."""

    def __init__(self):
        print("[satellite_lookup] opening WB_flood_2025.tif")
        self.dataset = read_year_tif(2025)
        self.bounds = self.dataset.bounds

    def get_flood_status(self, lat: float, lon: float, window_size: int = None):
        if window_size is None:
            window_size = config.SAT_WINDOW_SIZE_PX

        if not (self.bounds.left <= lon <= self.bounds.right and self.bounds.bottom <= lat <= self.bounds.top):
            return None  # outside satellite coverage -- caller falls back to 3-component score

        row, col = self.dataset.index(lon, lat)

        point_val = next(self.dataset.sample([(lon, lat)]))[0]
        is_flood_pixel = (point_val == config.FLOOD_PIXEL_VALUE)

        half = window_size // 2
        window = Window(col - half, row - half, window_size, window_size)
        arr = self.dataset.read(1, window=window, boundless=True, fill_value=0)
        flooded_ratio = float((arr == config.FLOOD_PIXEL_VALUE).sum()) / arr.size if arr.size > 0 else 0.0

        base_points = config.SAT_BASE_POINTS if is_flood_pixel else 0.0
        extra_points = flooded_ratio * (config.SAT_MAX - config.SAT_BASE_POINTS)
        score = min(config.SAT_MAX, base_points + extra_points)

        return {
            "is_flood_pixel": bool(is_flood_pixel),
            "window_flooded_pct": round(flooded_ratio * 100, 1),
            "satellite_score": round(score, 1),
        }
```

---

### `backend/risk_algorithm.py`
**Full path:** `project-wb-risk-model/backend/risk_algorithm.py`

```python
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
```

---

### `backend/app.py`
**Full path:** `project-wb-risk-model/backend/app.py`

```python
"""
project-wb-risk-model -- standalone Flask app.

Requires a trained model. If it doesn't exist yet, run in order:
    python scripts/generate_labels_from_sentinel.py
    python scripts/train_wb_model.py
    python scripts/validate_wb_model.py

Run:
    cd project-wb-risk-model
    python backend/app.py
Then open:
    http://localhost:5004
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.satellite_lookup import SatelliteLookup
from backend.risk_algorithm import WBModel, compute_risk

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

print("=" * 60)
print("project-wb-risk-model starting up")
print("=" * 60)

if not config.MODEL_PATH.exists():
    raise FileNotFoundError(
        f"{config.MODEL_PATH} not found. Run, in order:\n"
        f"  python scripts/generate_labels_from_sentinel.py\n"
        f"  python scripts/train_wb_model.py"
    )

district_lookup = DistrictLookup()
elevation_lookup = ElevationLookup()
rainfall_lookup = RainfallLookup()
satellite_lookup = SatelliteLookup()
wb_model = WBModel()

print("=" * 60)
print("project-wb-risk-model ready.")
print("=" * 60)


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-wb-risk-model",
        "model_metadata": wb_model.metadata,
    })


@app.route("/api/flood-risk")
def flood_risk():
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")
    date_raw = request.args.get("date")  # optional YYYY-MM-DD, mainly for testing specific dates

    if lat_raw is None or lon_raw is None:
        return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400

    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400

    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400

    result = compute_risk(
        lat, lon,
        district_lookup=district_lookup,
        elevation_lookup=elevation_lookup,
        rainfall_lookup=rainfall_lookup,
        satellite_lookup=satellite_lookup,
        wb_model=wb_model,
        explicit_date_str=date_raw,
    )
    return jsonify(result)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
```

---

### `scripts/__init__.py`
**Full path:** `project-wb-risk-model/scripts/__init__.py`

```python
# Intentionally empty -- makes `scripts` importable as a package
# (validate_wb_model.py imports a helper from generate_labels_from_sentinel.py).
```

---

### `scripts/generate_labels_from_sentinel.py`
**Full path:** `project-wb-risk-model/scripts/generate_labels_from_sentinel.py`

```python
"""
generate_labels_from_sentinel.py

Builds the WB training label set from real Copernicus GFM flood-extent
rasters (2018-2024) + real IMD rainfall. See the design note at the top
of this document for exactly how `month` and `flood` are assigned --
short version: one flood mask per YEAR, so flood=1 is assigned only to
each flooded district-year's single peak-rainfall monsoon month.

Output: data/generated/wb_flood_labels_2018_2024_enriched.csv
(project-local -- does NOT write into the shared data-lake)

Run:
    cd project-wb-risk-model
    python scripts/generate_labels_from_sentinel.py
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from rasterio.mask import mask as rio_mask

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.satellite_lookup import read_year_tif


def _district_flood_fraction(tif_dataset, geometry):
    try:
        out_image, _ = rio_mask(tif_dataset, [geometry], crop=True, filled=True, nodata=0)
    except ValueError:
        return 0.0  # geometry doesn't overlap the raster at all
    band = out_image[0]
    if band.size == 0:
        return 0.0
    flooded = (band == config.FLOOD_PIXEL_VALUE).sum()
    return float(flooded) / float(band.size)


def main():
    print("Loading WB district shapefile + DFSI ...")
    district_lookup = DistrictLookup()
    print("Preloading rainfall grids ...")
    rainfall_lookup = RainfallLookup()

    district_names = district_lookup.all_district_names()
    centroids = district_lookup.all_district_centroids()

    rows = []
    for year in config.TRAINING_YEARS:
        print(f"\n=== {year} ===")
        with read_year_tif(year) as tif_dataset:
            for district in district_names:
                district_geom = district_lookup.gdf[
                    district_lookup.gdf[district_lookup.district_col] == district
                ].geometry.iloc[0]

                flood_fraction = _district_flood_fraction(tif_dataset, district_geom)
                flooded_this_year = flood_fraction >= config.FLOOD_PIXEL_THRESHOLD

                lat, lon = centroids[district]
                monthly_totals = {
                    month: rainfall_lookup.get_monthly_total(lat, lon, year, month)
                    for month in config.MONSOON_MONTHS
                }
                peak_month = max(monthly_totals, key=monthly_totals.get)
                dfsi_score = district_lookup.get_dfsi(district) or 0.0

                for month in config.MONSOON_MONTHS:
                    last_day = date(year, month, 28)  # always valid, keeps 14-day lag window in-month
                    rain_features, _ = rainfall_lookup.get_lag_and_sum_features(lat, lon, last_day)
                    flood_label = 1 if (flooded_this_year and month == peak_month) else 0

                    rows.append({
                        "district": district,
                        "year": year,
                        "month": month,
                        "dfsi_score": dfsi_score,
                        **rain_features,
                        "flood": flood_label,
                        "_lat": lat, "_lon": lon,
                    })

                print(f"  {district}: flood_fraction={flood_fraction:.3f} "
                      f"flooded={'YES' if flooded_this_year else 'no'} peak_month={peak_month}")

    print("\nFilling elevation per district (one DEM read per district, not per row) ...")
    elevation_lookup = ElevationLookup()
    elev_cache = {}
    for row in rows:
        key = row["district"]
        if key not in elev_cache:
            elev_m, _source = elevation_lookup.get_elevation(row["_lat"], row["_lon"])
            elev_cache[key] = elev_m if elev_m is not None else 0.0
        row["elevation"] = elev_cache[key]
        del row["_lat"], row["_lon"]

    df = pd.DataFrame(rows)
    config.GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.ENRICHED_LABELS_CSV, index=False)

    print(f"\nWrote {config.ENRICHED_LABELS_CSV}")
    print(f"{len(df)} rows, {int(df['flood'].sum())} positive (flood=1), "
          f"{len(df) - int(df['flood'].sum())} negative (flood=0).")


if __name__ == "__main__":
    main()
```

---

### `scripts/train_wb_model.py`
**Full path:** `project-wb-risk-model/scripts/train_wb_model.py`

```python
"""
train_wb_model.py

Trains model_wb_districts_v2.pkl on data/generated/wb_flood_labels_2018_2024_enriched.csv.
Run scripts/generate_labels_from_sentinel.py first if that file doesn't exist.

Also saves label_encoders_wb.pkl -- the SAME district encoding must be
used at both training and inference time, which is why it's saved
alongside the model rather than re-derived ad hoc later.

Run:
    cd project-wb-risk-model
    python scripts/train_wb_model.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

from backend import config
from backend.utils.district_lookup import DistrictLookup


def main():
    if not config.ENRICHED_LABELS_CSV.exists():
        raise FileNotFoundError(
            f"{config.ENRICHED_LABELS_CSV} not found. Run scripts/generate_labels_from_sentinel.py first."
        )

    df = pd.read_csv(config.ENRICHED_LABELS_CSV)
    print(f"Loaded {len(df)} rows from {config.ENRICHED_LABELS_CSV}")

    print("Building district encoder + centroids ...")
    district_lookup = DistrictLookup()
    district_names = district_lookup.all_district_names()
    district_to_code = {name: i for i, name in enumerate(district_names)}
    code_to_district = {i: name for name, i in district_to_code.items()}
    centroids = district_lookup.all_district_centroids()

    df["district_enc"] = df["district"].map(district_to_code)
    if df["district_enc"].isna().any():
        missing = df[df["district_enc"].isna()]["district"].unique()
        raise ValueError(f"Districts in training CSV not found in shapefile: {missing}")
    df["district_enc"] = df["district_enc"].astype(int)

    X = df[config.FEATURE_COLUMNS]
    y = df["flood"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print(f"Training on {len(X_train)} rows (internal 80/20 split, quick sanity check only -- "
          f"run scripts/validate_wb_model.py for the real 2025-holdout evaluation).")

    model = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",  # addresses class imbalance -- do not remove
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    metrics = {
        "internal_split_accuracy": round(accuracy_score(y_test, y_pred), 4),
        "internal_split_precision": round(precision_score(y_test, y_pred, zero_division=0), 4),
        "internal_split_recall": round(recall_score(y_test, y_pred, zero_division=0), 4),
        "internal_split_f1": round(f1_score(y_test, y_pred, zero_division=0), 4),
    }
    print("Internal 80/20 split metrics (NOT the real validation number):")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, config.MODEL_PATH)
    joblib.dump(
        {"district_to_code": district_to_code, "code_to_district": code_to_district,
         "district_centroids": centroids},
        config.ENCODERS_PATH,
    )
    with open(config.MODEL_METADATA_PATH, "w") as f:
        json.dump({
            "algorithm": "RandomForestClassifier",
            "n_estimators": 300,
            "class_weight": "balanced",
            "feature_columns": config.FEATURE_COLUMNS,
            "training_rows": len(df),
            "training_positive_rows": int(df["flood"].sum()),
            "internal_split_metrics": metrics,
            "note": "internal_split_metrics is a sanity check on a random 80/20 split of the "
                    "SAME distribution the model trained on -- NOT a substitute for "
                    "validate_wb_model.py's evaluation against the independent 2025 holdout.",
        }, f, indent=2)

    print(f"\nSaved model to {config.MODEL_PATH}")
    print(f"Saved encoders to {config.ENCODERS_PATH}")
    print(f"Saved metadata to {config.MODEL_METADATA_PATH}")
    print("\nNext: python scripts/validate_wb_model.py")


if __name__ == "__main__":
    main()
```

---

### `scripts/validate_wb_model.py`
**Full path:** `project-wb-risk-model/scripts/validate_wb_model.py`

```python
"""
validate_wb_model.py

THE REAL ACCURACY CHECK. Builds 2025 ground-truth labels from
WB_flood_2025.tif (independent of anything the model trained on) and
evaluates the trained model against them. Writes reports/validation_report.txt.

Run:
    cd project-wb-risk-model
    python scripts/validate_wb_model.py
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.satellite_lookup import read_year_tif
from scripts.generate_labels_from_sentinel import _district_flood_fraction


def _monthly_total_2025(rainfall_lookup, lat, lon, month):
    total = 0.0
    for day in range(1, 29):
        val, _source = rainfall_lookup.get_daily_value(lat, lon, date(2025, month, day))
        total += val or 0.0
    return total


def main():
    print("Loading model + encoders ...")
    model = joblib.load(config.MODEL_PATH)
    encoders = joblib.load(config.ENCODERS_PATH)

    print("Loading WB shapefile + rainfall + elevation ...")
    district_lookup = DistrictLookup()
    rainfall_lookup = RainfallLookup()
    elevation_lookup = ElevationLookup()

    district_names = district_lookup.all_district_names()
    centroids = district_lookup.all_district_centroids()

    year = config.HOLDOUT_YEAR
    rows = []
    print(f"\nBuilding real {year} holdout labels from WB_flood_{year}.tif ...")
    with read_year_tif(year) as tif_dataset:
        for district in district_names:
            district_code = encoders["district_to_code"].get(district)
            if district_code is None:
                continue  # district wasn't in training set

            geom = district_lookup.gdf[district_lookup.gdf[district_lookup.district_col] == district].geometry.iloc[0]
            flood_fraction = _district_flood_fraction(tif_dataset, geom)
            flooded_this_year = flood_fraction >= config.FLOOD_PIXEL_THRESHOLD

            lat, lon = centroids[district]
            monthly_totals = {m: _monthly_total_2025(rainfall_lookup, lat, lon, m) for m in config.MONSOON_MONTHS}
            peak_month = max(monthly_totals, key=monthly_totals.get)

            dfsi_score = district_lookup.get_dfsi(district) or 0.0
            elev_m, _ = elevation_lookup.get_elevation(lat, lon)

            for month in config.MONSOON_MONTHS:
                last_day = date(year, month, 28)
                rain_features, _ = rainfall_lookup.get_lag_and_sum_features(lat, lon, last_day)
                true_label = 1 if (flooded_this_year and month == peak_month) else 0

                rows.append({
                    "district_enc": district_code,
                    "year": year,
                    "month": month,
                    "elevation": elev_m if elev_m is not None else 0.0,
                    "dfsi_score": dfsi_score,
                    **rain_features,
                    "true_label": true_label,
                })

    holdout_df = pd.DataFrame(rows)
    X_holdout = holdout_df[config.FEATURE_COLUMNS]
    y_true = holdout_df["true_label"]
    y_pred = model.predict(X_holdout)

    metrics = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
    }
    cm = confusion_matrix(y_true, y_pred)

    report_lines = [
        f"WB Model Validation -- {config.HOLDOUT_YEAR} Sentinel-1 holdout",
        f"Rows evaluated: {len(holdout_df)}",
        f"Positive rate in holdout: {y_true.mean():.3f}",
        "",
        f"Accuracy:  {metrics['accuracy']:.4f}",
        f"Precision: {metrics['precision']:.4f}",
        f"Recall:    {metrics['recall']:.4f}",
        f"F1:        {metrics['f1']:.4f}",
        "",
        "Confusion matrix ([[TN, FP], [FN, TP]]):",
        str(cm),
        "",
        "Read this as: recall matters most for a flood-warning system --",
        "a missed flood (false negative) is worse than a false alarm.",
    ]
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

### `scripts/backtest_wb.py`
**Full path:** `project-wb-risk-model/scripts/backtest_wb.py`

```python
"""
backtest_wb.py

Reports the trained model's accuracy broken down by individual training
year (2018-2024), to spot whether performance is uneven across years.
NOT a substitute for validate_wb_model.py's independent 2025 holdout --
this runs on data the model trained on, just sliced by year, so it will
look better than the real holdout. That's expected, not a bug.

Run:
    cd project-wb-risk-model
    python scripts/backtest_wb.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score

from backend import config


def main():
    model = joblib.load(config.MODEL_PATH)
    df = pd.read_csv(config.ENRICHED_LABELS_CSV)

    rows = []
    for year in config.TRAINING_YEARS:
        year_df = df[df["year"] == year]
        if year_df.empty:
            continue
        X = year_df[config.FEATURE_COLUMNS]
        y_true = year_df["flood"]
        y_pred = model.predict(X)
        rows.append({
            "year": year,
            "rows": len(year_df),
            "positive_rows": int(y_true.sum()),
            "accuracy": round(accuracy_score(y_true, y_pred), 4),
            "precision": round(precision_score(y_true, y_pred, zero_division=0), 4),
            "recall": round(recall_score(y_true, y_pred, zero_division=0), 4),
        })

    results_df = pd.DataFrame(rows)
    print(results_df.to_string(index=False))

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results_df.to_csv(config.BACKTEST_RESULTS_PATH, index=False)
    print(f"\nWrote {config.BACKTEST_RESULTS_PATH}")


if __name__ == "__main__":
    main()
```

---

### `scripts/feature_importance_wb.py`
**Full path:** `project-wb-risk-model/scripts/feature_importance_wb.py`

```python
"""
feature_importance_wb.py

Plots the trained RandomForest's built-in feature_importances_ (Gini
importance) -- a quick global view. SHAP (used live in risk_algorithm.py)
gives a per-prediction breakdown instead, which is the more meaningful
number for an individual user's "why did I get this score" question.

Run:
    cd project-wb-risk-model
    python scripts/feature_importance_wb.py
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

    plt.figure(figsize=(8, 6))
    plt.barh(labels, values, color="#2563eb")
    plt.xlabel("Feature Importance (Gini)")
    plt.title("WB Model -- Feature Importance")
    plt.tight_layout()

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(config.FEATURE_IMPORTANCE_PNG, dpi=150)
    print(f"Wrote {config.FEATURE_IMPORTANCE_PNG}")


if __name__ == "__main__":
    main()
```

---

### `frontend/index.html`
**Full path:** `project-wb-risk-model/frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>WB Flood Risk Model</title>
<style>
  :root {
    --bg: #f5f7fa; --card-bg: #ffffff; --border: #dfe3ea;
    --text: #1c2430; --text-muted: #667085;
    --blue: #2563eb; --green: #1a9c5d; --amber: #c98a1a; --red: #c0392b;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); padding: 24px 16px 60px; }
  .wrap { max-width: 680px; margin: 0 auto; }
  h1 { font-size: 22px; margin-bottom: 4px; }
  .subtitle { color: var(--text-muted); font-size: 14px; margin-bottom: 20px; }
  .card { background: var(--card-bg); border: 1px solid var(--border); border-radius: 10px; padding: 20px; margin-bottom: 16px; }
  label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; }
  .row { display: flex; gap: 12px; margin-bottom: 14px; }
  .row > div { flex: 1; }
  input { width: 100%; padding: 10px 12px; border: 1px solid var(--border); border-radius: 6px; font-size: 14px; }
  button { background: var(--blue); color: white; border: none; padding: 11px 18px; border-radius: 6px; font-size: 14px; font-weight: 600; cursor: pointer; width: 100%; }
  button:disabled { opacity: 0.5; cursor: not-allowed; }
  .score-row { display: flex; align-items: baseline; gap: 12px; margin-bottom: 6px; }
  .score-num { font-size: 40px; font-weight: 700; }
  .badge { display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 13px; font-weight: 700; color: white; }
  .badge-HIGH { background: var(--red); } .badge-MODERATE { background: var(--amber); } .badge-LOW { background: var(--green); }
  .bar-label { display: flex; justify-content: space-between; font-size: 12px; color: var(--text-muted); margin-bottom: 3px; }
  .bar-track { background: #eef1f5; border-radius: 5px; height: 10px; margin-bottom: 12px; overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 5px; }
  .section-title { font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-muted); margin: 4px 0 10px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 6px; border-bottom: 1px solid var(--border); }
  th { color: var(--text-muted); font-weight: 600; }
  .error-box { background: #fdecea; border: 1px solid #f3c1bb; color: var(--red); padding: 12px 14px; border-radius: 8px; font-size: 14px; }
  .warn-box { background: #fff8e6; border: 1px solid #f0d9a0; color: #8a6a1a; padding: 10px 12px; border-radius: 8px; font-size: 12px; margin-top: 10px; }
  .status-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--green); margin-right: 6px; }
  .status-dot.down { background: var(--red); }
  #serverStatus { font-size: 12px; color: var(--text-muted); margin-bottom: 20px; }
  details { margin-top: 8px; } summary { cursor: pointer; font-size: 13px; color: var(--blue); }
  pre { font-size: 11px; background: #f5f7fa; padding: 10px; border-radius: 6px; overflow-x: auto; }
  .note { font-size: 12px; color: var(--text-muted); margin-top: 10px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>West Bengal Flood Risk Model</h1>
  <div class="subtitle">Heuristic 4-component score + RandomForest classifier with real SHAP explainability.</div>
  <div id="serverStatus"><span class="status-dot" id="statusDot"></span><span id="statusText">Checking server…</span></div>

  <div class="card">
    <div class="row">
      <div><label>Latitude</label><input type="number" id="lat" step="0.0001" value="25.0000"></div>
      <div><label>Longitude</label><input type="number" id="lon" step="0.0001" value="88.1333"></div>
    </div>
    <button id="checkBtn">Check Flood Risk</button>
    <div class="note">Default coordinates are near Malda, West Bengal.</div>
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
      statusDot.classList.remove("down");
      statusText.textContent = "Server online";
    } catch {
      statusDot.classList.add("down");
      statusText.textContent = "Server unreachable — is backend/app.py running?";
    }
  }

  function factorBar(name, comp, color) {
    const pct = comp.max > 0 ? (comp.score / comp.max) * 100 : 0;
    return `
      <div class="bar-label"><span>${name}</span><span>${comp.score} / ${comp.max}</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${color};"></div></div>
    `;
  }

  function shapBar(name, pct, color) {
    return `
      <div class="bar-label"><span>${name}</span><span>${pct}%</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${color};"></div></div>
    `;
  }

  function renderResult(data) {
    if (!data.resolved) {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">${data.message}</div></div>`;
      return;
    }

    const cf = data.contributing_factors;
    const factorsHtml = `
      ${factorBar("Terrain Proneness", cf.terrain, "#8b5cf6")}
      ${factorBar("Hydrological Load", cf.hydrological, "#2563eb")}
      ${factorBar("Atmospheric Trigger", cf.atmospheric, "#0891b2")}
      ${cf.satellite ? factorBar("Satellite Flood Extent", cf.satellite, "#dc2626") : ""}
    `;

    let wbHtml;
    if (data.wb_model.error) {
      wbHtml = `<div class="error-box">${data.wb_model.error}</div>`;
    } else {
      const shap = data.wb_model.shap_breakdown_pct;
      wbHtml = `
        <div class="bar-label"><span>Flood Predicted</span><span>${data.wb_model.flood_predicted ? "YES" : "no"}</span></div>
        <div class="bar-label"><span>Flood Probability</span><span>${(data.wb_model.flood_probability * 100).toFixed(1)}%</span></div>
        <div class="section-title" style="margin-top:14px;">What drives the ML model's classification (SHAP)</div>
        ${shapBar("Terrain", shap.terrain, "#8b5cf6")}
        ${shapBar("Hydrological", shap.hydrological, "#2563eb")}
        ${shapBar("Context (district/year/month)", shap.context, "#94a3b8")}
      `;
    }

    const warnBlock = data.warnings.length > 0
      ? `<div class="warn-box">Rainfall data gaps: ${data.warnings.join("; ")}</div>`
      : "";

    const proxyNote = data.scoring_date_is_proxy
      ? `<div class="warn-box">Using ${data.scoring_date} as a data proxy — no real rainfall grid exists for today's actual date yet.</div>`
      : "";

    resultsEl.innerHTML = `
      <div class="card">
        <div class="score-row">
          <div class="score-num">${data.risk_score}</div>
          <span class="badge badge-${data.risk_label}">${data.risk_label}</span>
        </div>
        <div class="note">${data.district}, West Bengal · scored against ${data.scoring_date}</div>
        ${proxyNote}
        <div class="section-title" style="margin-top:16px;">Contributing Factors (explains the score above exactly)</div>
        ${factorsHtml}
      </div>

      <div class="card">
        <div class="section-title">WB RandomForest Model — Separate Signal</div>
        <div class="note" style="margin-bottom:10px;">This is the trained ML model's own prediction, shown alongside the heuristic score above — not the same number, and not claiming to explain it.</div>
        ${wbHtml}
      </div>

      <div class="card">
        <details>
          <summary>View raw input values</summary>
          <pre>${JSON.stringify(data.raw_inputs, null, 2)}</pre>
        </details>
        ${warnBlock}
      </div>
    `;
  }

  async function runCheck() {
    const lat = parseFloat(latInput.value);
    const lon = parseFloat(lonInput.value);
    if (Number.isNaN(lat) || Number.isNaN(lon)) {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">Enter valid numeric latitude and longitude.</div></div>`;
      return;
    }

    checkBtn.disabled = true;
    checkBtn.textContent = "Checking…";
    resultsEl.innerHTML = `<div class="card">Loading…</div>`;

    try {
      const res = await fetch(`${API_BASE}/api/flood-risk?lat=${lat}&lon=${lon}`);
      const data = await res.json();
      if (!res.ok) {
        resultsEl.innerHTML = `<div class="card"><div class="error-box">${data.error || "Request failed."}</div></div>`;
      } else {
        renderResult(data);
      }
    } catch {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">Could not reach the server. Is backend/app.py running on port 5004?</div></div>`;
    } finally {
      checkBtn.disabled = false;
      checkBtn.textContent = "Check Flood Risk";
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
**Full path:** `project-wb-risk-model/README.md`

```markdown
# project-wb-risk-model

Standalone service for Feature 3 (WB half), Feature 4 (WB half + satellite),
and the WB District Prediction Card. First real ML model in the sequence.

## Setup and run order (STRICT — each step needs the previous one's output)

1. `cp .env.example .env`, set `DATA_LAKE_PATH` and `OWM_API_KEY`.
2. `pip install -r requirements.txt`
3. `python scripts/generate_labels_from_sentinel.py` — builds training labels from real Sentinel-1 data (~5-10 min, reads 7 years of rainfall + 7 flood-extent rasters)
4. `python scripts/train_wb_model.py` — trains the model, prints a quick internal sanity-check accuracy (NOT the real number)
5. `python scripts/validate_wb_model.py` — **the real accuracy check**, against the independent 2025 holdout. Read `reports/validation_report.txt` before trusting this model for anything.
6. Optional: `python scripts/backtest_wb.py` and `python scripts/feature_importance_wb.py`
7. `python backend/app.py`, open `http://localhost:5004`

## Design decisions worth understanding before you rely on this

- **Risk Score vs. WB Model are two separate signals, on purpose.** See the top of the full-source document. Don't try to make them match — they're answering different questions (a deterministic heuristic vs. a trained model's own probability).
- **Label generation simplification.** One flood mask per year, `month` assigned via peak-rainfall heuristic. See `scripts/generate_labels_from_sentinel.py`'s docstring for the full reasoning. If you want finer-grained ground truth later, this is the file to extend.
- **"Today" fallback.** IMD data doesn't extend into whatever the real current date is. Live requests without `?date=` get mapped onto 2024's calendar and flagged `scoring_date_is_proxy: true`. Pass `?date=YYYY-MM-DD` explicitly to test against real historical dates instead.
- **SHAP version compatibility.** `shap.TreeExplainer.shap_values()`'s return shape has changed across `shap` versions. `WBModel.predict()` handles both the list-of-arrays and the 3D-array cases — if you hit a shape error here, print `type(shap_values)` and its shape to see which branch you need to adjust.

## Data schema this code expects

Same column-flexibility approach as the earlier projects — see `_find_column` calls in `district_lookup.py`, `clay_lookup.py`, and `risk_algorithm.py`'s R-factor loader. If a lookup silently returns a default value (25% clay, 5000 R-factor), check your actual `.xlsx` column headers against the candidates listed in each file.

## API contract

`GET /api/flood-risk?lat={lat}&lon={lon}&date={optional YYYY-MM-DD}`

```json
{
  "lat": 25.0, "lon": 88.1333, "resolved": true,
  "district": "Malda",
  "scoring_date": "2024-09-15", "scoring_date_is_proxy": true,
  "risk_score": 82.3, "risk_label": "HIGH",
  "contributing_factors": {
    "terrain": {"score": 22.1, "max": 30},
    "hydrological": {"score": 33.0, "max": 35},
    "atmospheric": {"score": 8.2, "max": 15},
    "satellite": {"score": 19.0, "max": 20}
  },
  "satellite_available": true,
  "wb_model": {
    "flood_predicted": true, "flood_probability": 0.812,
    "shap_breakdown_pct": {"terrain": 22.5, "hydrological": 61.3, "context": 16.2},
    "district_code_used": 7
  },
  "raw_inputs": { "...": "..." },
  "warnings": []
}
```

## Status

- [ ] `validate_wb_model.py` run, `validation_report.txt` recall/precision reviewed and acceptable
- [ ] Live request for a known historically-flooded district (Malda, Murshidabad) returns HIGH
- [ ] SHAP breakdown renders without a shape-mismatch error
- [ ] **READY** once all three above are checked
```

---

## Next

This is the big one — run the full training pipeline before moving on. Once `validate_wb_model.py`'s numbers look reasonable and the frontend renders correctly, send **`generate md-5`** for `project-panindia-risk-model`.
