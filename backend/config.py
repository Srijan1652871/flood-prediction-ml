# backend/config.py
# ============================================================
# Central configuration — all paths and env vars in one place.
# Usage: from backend.config import Config
# ============================================================

import os
from dotenv import load_dotenv

load_dotenv()   # reads .env file from project root


class Config:
    # ── API Keys ─────────────────────────────────────────────
    OWM_API_KEY   = os.getenv("OWM_API_KEY", "")
    FLASK_PORT    = int(os.getenv("FLASK_PORT", 5000))
    FLASK_DEBUG   = os.getenv("FLASK_ENV", "production") == "development"

    # ── Model paths ───────────────────────────────────────────
    MODEL_REGRESSION  = "models/model_regression_v1.pkl"
    MODEL_CLASSIFIER  = "models/model_classifier_india_v1.pkl"
    MODEL_WB          = "models/model_wb_districts_v2.pkl"
    ENCODERS_CLF      = "models/label_encoders_classifier.pkl"
    ENCODERS_WB       = "models/label_encoders_wb.pkl"

    # ── Terrain ───────────────────────────────────────────────
    DEM_PATH      = "data/terrain/merged/east_india_dem.tif"

    # ── Proneness data ────────────────────────────────────────
    DFSI_PATH     = "data/proneness_algorithm/DFSI.csv"
    IFI_V3_PATH   = "data/proneness_algorithm/India_Flood_Inventory_v3.csv"
    DAMS_PATH     = "data/proneness_algorithm/dams and reservoirs (1).csv"
    DFO_PATH      = "data/proneness_algorithm/dfo_flood_records.csv"
    IMPACT_PATH   = "data/proneness_algorithm/District_FloodImpact.csv"

    # ── Risk algorithm data ────────────────────────────────────
    RFACTOR_XLSX  = "data/risk_algorithm/R-factor Distribution.xlsx"
    MFI_TIF       = "data/risk_algorithm/MFI_India.tif"
    RAINFALL_ANNUAL = "data/risk_algorithm/rainfall/annual/"
    RAINFALL_DAILY  = "data/risk_algorithm/rainfall/daily_2025/"

    # ── GIS boundaries ────────────────────────────────────────
    DISTRICT_SHP  = "data/map_data/boundaries/India_District.shp"
    WB_SHP        = "data/map_data/boundaries/west_bengal_districts.shp"

    # ── Image processing ──────────────────────────────────────
    MAX_IMAGE_SIZE_MB = 10
    PROCESSED_IMG_DIR = "data/image_processing/processed/"

    # ── OpenWeatherMap endpoints ──────────────────────────────
    OWM_CURRENT_URL  = "https://api.openweathermap.org/data/2.5/weather"
    OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"

    # ── External API endpoints ────────────────────────────────
    NASA_POWER_URL   = "https://power.larc.nasa.gov/api/temporal/daily/point"
    SOILGRIDS_URL    = "https://rest.isric.org/soilgrids/v2.0/properties/query"
    OPEN_ELEV_URL    = "https://api.open-elevation.com/api/v1/lookup"

    # ── Scoring thresholds ────────────────────────────────────
    RISK_HIGH_THRESHOLD     = 60
    RISK_MODERATE_THRESHOLD = 35
    DFSI_HIGH_THRESHOLD     = 12.0
    DFSI_MODERATE_THRESHOLD = 7.0

    @classmethod
    def validate(cls):
        """Check critical config at startup."""
        issues = []
        if not cls.OWM_API_KEY:
            issues.append("OWM_API_KEY not set in .env — live rain data unavailable")
        if not os.path.exists(cls.MODEL_REGRESSION):
            issues.append(f"Missing: {cls.MODEL_REGRESSION}")
        if not os.path.exists(cls.DEM_PATH):
            issues.append(f"Missing: {cls.DEM_PATH} — run merge_srtm_tiles.py")
        for issue in issues:
            print(f"  CONFIG WARNING: {issue}")
        return len(issues) == 0
