"""
Configuration for project-map-viewer.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent  # project-map-viewer/
_env_dl = os.getenv("DATA_LAKE_PATH", "../data-lake")
DATA_LAKE_PATH = Path(_env_dl).resolve() if Path(_env_dl).is_absolute() else (BASE_DIR / _env_dl).resolve()

WB_DISTRICTS_SHP = DATA_LAKE_PATH / "boundaries" / "west_bengal_districts.shp"
INDIA_FLOOD_INVENTORY_CSV = DATA_LAKE_PATH / "proneness" / "India_Flood_Inventory_v3.csv"
WB_MONTHLY_GEOJSON_DIR = DATA_LAKE_PATH / "wb_monthly_geojson"

# Project-local, generated once by scripts/convert_ifi_to_geojson.py
FLOOD_HISTORY_GEOJSON = BASE_DIR / "data" / "flood_history.geojson"

# ---------------------------------------------------------------------------
# Map / temporal control settings
# ---------------------------------------------------------------------------
AVAILABLE_YEARS = list(range(2018, 2026))       # 2018-2025
MONSOON_MONTHS = [6, 7, 8, 9, 10]               # June - October
MONTH_NAMES = {6: "June", 7: "July", 8: "August", 9: "September", 10: "October"}

MAP_CENTER_LAT = 23.5
MAP_CENTER_LON = 87.5
MAP_DEFAULT_ZOOM = 7

# GeoJSON property key candidates -- the frontend tries these in order when
# reading each feature's district name / flood status, so small naming
# differences in your actual precompiled files don't break rendering.
DISTRICT_NAME_PROPERTY_CANDIDATES = ["district", "District", "DISTRICT", "NAME_2", "District_Name"]
FLOOD_STATUS_PROPERTY_CANDIDATES = ["flood", "Flood", "flood_status", "FLOOD"]

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5003))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
