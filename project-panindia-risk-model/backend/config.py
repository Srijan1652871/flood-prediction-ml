"""
Configuration for project-panindia-risk-model.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
_env_dl = os.getenv("DATA_LAKE_PATH", "../data-lake")
DATA_LAKE_PATH = Path(_env_dl).resolve() if Path(_env_dl).is_absolute() else (BASE_DIR / _env_dl).resolve()

DEM_TIF = DATA_LAKE_PATH / "terrain" / "merged" / "east_india_dem.tif"
INDIA_DISTRICT_SHP = DATA_LAKE_PATH / "boundaries" / "India_District.shp"
DFSI_CSV = DATA_LAKE_PATH / "proneness" / "DFSI.csv"
CLAY_XLSX = DATA_LAKE_PATH / "soil_erosivity" / "Pluvial_Flood_Dataset.xlsx"

RAINFALL_ANNUAL_DIR = DATA_LAKE_PATH / "rainfall" / "annual"
RAINFALL_DAILY_2025_DIR = DATA_LAKE_PATH / "rainfall" / "daily_2025"
RAINFALL_ANNUAL_FILENAME_TEMPLATE = "{year}.grd"
RAINFALL_DAILY_2025_FILENAME_TEMPLATE = "rain_ind0.25_25_{mm:02d}_{dd:02d}.grd"

TRAIN_CSV = DATA_LAKE_PATH / "ml-training" / "train.csv"
KAGGLE_HOLDOUT_TEST_CSV = DATA_LAKE_PATH / "ml-training" / "kaggle-holdout" / "test.csv"
KAGGLE_SAMPLE_SUBMISSION_CSV = DATA_LAKE_PATH / "ml-training" / "kaggle-holdout" / "sample_submission.csv"
INDIA_GROUNDED_CSV = DATA_LAKE_PATH / "ml-training" / "flood_risk_dataset_india.csv"
INDOFLOODS_EVENTS_CSV = DATA_LAKE_PATH / "ml-training" / "indofloods" / "floodevents_indofloods.csv"
INDOFLOODS_PRECIP_CSV = DATA_LAKE_PATH / "ml-training" / "indofloods" / "precipitation_variables_indofloods.csv"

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
GRID_DTYPE = "<f4"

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
