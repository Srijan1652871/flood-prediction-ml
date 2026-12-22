"""
Configuration for project-dfsi-proneness.
All data paths are resolved relative to DATA_LAKE_PATH, which should point
at the shared data-lake/ folder described in subproject_folder_structures.md.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
_env_dl = os.getenv("DATA_LAKE_PATH", "../data-lake")
DATA_LAKE_PATH = Path(_env_dl).resolve() if Path(_env_dl).is_absolute() else (BASE_DIR / _env_dl).resolve()

BOUNDARIES_DIR = DATA_LAKE_PATH / "boundaries"
PRONENESS_DIR = DATA_LAKE_PATH / "proneness"

INDIA_DISTRICT_SHP = BOUNDARIES_DIR / "India_District.shp"
DFSI_CSV = PRONENESS_DIR / "DFSI.csv"
DISTRICT_FLOOD_IMPACT_CSV = PRONENESS_DIR / "District_FloodImpact.csv"
INDIA_FLOOD_INVENTORY_CSV = PRONENESS_DIR / "India_Flood_Inventory_v3.csv"
DAMS_CSV = PRONENESS_DIR / "dams and reservoirs (1).csv"
DFO_FLOOD_RECORDS_CSV = PRONENESS_DIR / "dfo_flood_records.csv"

SHP_STATE_COLUMN = "ST_NM"
SHP_DISTRICT_COLUMN = "DISTRICT"

DFSI_HIGH_THRESHOLD = 17.0
DFSI_MODERATE_THRESHOLD = 14.0

DAM_SEARCH_RADIUS_KM = 50.0
FLOOD_CONTROL_USAGE_VALUES = ["Flood Control", "Flood control", "flood control"]
POOR_CONDITION_VALUES = ["Poor", "Unreliable", "poor", "unreliable"]

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5001))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
