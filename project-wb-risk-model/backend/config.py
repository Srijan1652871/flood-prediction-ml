"""
Configuration for project-wb-risk-model.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
_env_dl = os.getenv("DATA_LAKE_PATH", "../data-lake")
DATA_LAKE_PATH = Path(_env_dl).resolve() if Path(_env_dl).is_absolute() else (BASE_DIR / _env_dl).resolve()

# --- data-lake paths (read-only) ---
DEM_TIF = DATA_LAKE_PATH / "terrain" / "merged" / "east_india_dem.tif"
WB_DISTRICTS_SHP = DATA_LAKE_PATH / "boundaries" / "west_bengal_districts.shp"
DFSI_CSV = DATA_LAKE_PATH / "proneness" / "DFSI.csv"
CLAY_XLSX = DATA_LAKE_PATH / "soil_erosivity" / "Pluvial_Flood_Dataset.xlsx"
RFACTOR_XLSX = DATA_LAKE_PATH / "soil_erosivity" / "R-factor Distribution.xlsx"

RAINFALL_ANNUAL_DIR = DATA_LAKE_PATH / "rainfall" / "annual"
RAINFALL_DAILY_2025_DIR = DATA_LAKE_PATH / "rainfall" / "daily_2025"
RAINFALL_ANNUAL_FILENAME_TEMPLATE = "{year}.grd"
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
GRID_DTYPE = "<f4"  # flip to '<f4' if values look wrong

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
