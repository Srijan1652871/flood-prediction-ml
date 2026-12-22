"""
Configuration for project-image-segmentation.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
_env_dl = os.getenv("DATA_LAKE_PATH", "../data-lake")
DATA_LAKE_PATH = Path(_env_dl).resolve() if Path(_env_dl).is_absolute() else (BASE_DIR / _env_dl).resolve()
FLOOD_EXTENT_DIR = DATA_LAKE_PATH / "flood_extent"

UPLOADS_TMP_DIR = BASE_DIR / "uploads_tmp"
SAMPLE_IMAGES_DIR = BASE_DIR / "data" / "sample_test_images"
REPORTS_DIR = BASE_DIR / "reports"
IOU_RESULTS_CSV = REPORTS_DIR / "segmentation_iou_results.csv"

MAX_UPLOAD_SIZE_MB = 10

# HSV thresholds (OpenCV convention: H 0-179, S/V 0-255)
HSV_CLEAR_LOWER = (95, 60, 60)     # clear/cyan-blue water
HSV_CLEAR_UPPER = (125, 255, 255)
HSV_TURBID_LOWER = (75, 30, 40)    # turbid/muddy flood water
HSV_TURBID_UPPER = (90, 200, 200)
HSV_DARK_LOWER = (0, 0, 0)         # shadowed water
HSV_DARK_UPPER = (179, 60, 50)

OVERLAY_CONTOUR_COLOR_BGR = (255, 255, 0)  # cyan
OVERLAY_CONTOUR_THICKNESS = 2

RISK_HIGH_THRESHOLD_PCT = 30.0
RISK_MODERATE_THRESHOLD_PCT = 15.0
RISK_LOW_THRESHOLD_PCT = 5.0
# below RISK_LOW_THRESHOLD_PCT -> MINIMAL

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5006))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
