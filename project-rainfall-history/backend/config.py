"""
Configuration for project-rainfall-history.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent  # project-rainfall-history/
_env_dl = os.getenv("DATA_LAKE_PATH", "../data-lake")
DATA_LAKE_PATH = Path(_env_dl).resolve() if Path(_env_dl).is_absolute() else (BASE_DIR / _env_dl).resolve()

RAINFALL_ANNUAL_DIR = DATA_LAKE_PATH / "rainfall" / "annual"

# Actual files in the shared data-lake:
#   2018.grd
#   2019.grd
#   ...
#   2024.grd
RAINFALL_FILENAME_TEMPLATE = "{year}.grd"

# ---------------------------------------------------------------------------
# IMD 0.25 deg gridded rainfall format
# ---------------------------------------------------------------------------

GRID_LAT_START = 6.5       # degrees N
GRID_LON_START = 66.5      # degrees E
GRID_RESOLUTION = 0.25     # degrees

GRID_NLAT = 129            # (38.5 - 6.5) / 0.25 + 1
GRID_NLON = 135            # (100.0 - 66.5) / 0.25 + 1

MISSING_VALUE = -999.0

# Byte order of the float32 values in the .grd files.
#
# '>f4' = big-endian
# '<f4' = little-endian
#
# Keep this as '>f4' initially. Byte order should only be changed if
# cross_validate_rainfall.py shows evidence that the current interpretation
# is incorrect.
GRID_DTYPE = "<f4"

# ---------------------------------------------------------------------------
# Feature 7: history years and monsoon window
# ---------------------------------------------------------------------------

HISTORY_YEARS = list(range(2018, 2025))  # 2018-2024 inclusive

MONSOON_START_MONTH_DAY = (6, 1)         # June 1
MONSOON_END_MONTH_DAY = (10, 31)         # October 31

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5002))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"