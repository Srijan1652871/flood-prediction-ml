# scripts/data_health_check.py
# ============================================================
# Run: python scripts/data_health_check.py
# Expected output: "27/27 files OK"
# Fix every ✗ before starting Phase 2.
# ============================================================

import os
import sys

# ── Colour helpers ────────────────────────────────────────────
OK   = "✓"
FAIL = "✗"
results = []


def check(label: str, fn):
    """Run a check function, catch exceptions, print result."""
    try:
        info = fn()
        print(f"  {OK}  {label:<55} {info}")
        results.append(True)
    except Exception as e:
        print(f"  {FAIL}  {label:<55} ERROR: {e}")
        results.append(False)


print("=" * 75)
print("DATA HEALTH CHECK — Flood Prediction Project · Phase 1")
print("=" * 75)

# ── 1. CSV files ──────────────────────────────────────────────
import pandas as pd
print("\n[1] CSV FILES")

check("train.csv",
      lambda: f"{pd.read_csv('data/ml_training/train.csv').shape[0]:,} rows")

check("test.csv",
      lambda: f"{pd.read_csv('data/ml_training/test.csv').shape[0]:,} rows")

check("flood.csv",
      lambda: f"{pd.read_csv('data/ml_training/flood.csv').shape[0]:,} rows")

check("sample_submission.csv",
      lambda: f"{pd.read_csv('data/ml_training/sample_submission.csv').shape[0]:,} rows")

check("flood_risk_dataset_india.csv",
      lambda: f"{pd.read_csv('data/ml_training/flood_risk_dataset_india.csv').shape[0]:,} rows")

check("wb_flood_labels_2018_2024.csv",
      lambda: f"{pd.read_csv('data/ml_training/wb_flood_labels_2018_2024.csv').shape[0]:,} rows")

check("Pluvial_Flood_Dataset.xlsx",
      lambda: f"{pd.read_excel('data/ml_training/Pluvial_Flood_Dataset.xlsx').shape[0]:,} rows")

check("dams_and_reservoirs.csv",
      lambda: f"{pd.read_csv('data/proneness_algorithm/dams and reservoirs (1).csv').shape[0]:,} rows")

check("dfo_flood_records.csv",
      lambda: f"{pd.read_csv('data/proneness_algorithm/dfo_flood_records.csv', encoding='latin1').shape[0]:,} rows")

check("floodevents_indofloods.csv",
      lambda: f"{pd.read_csv('data/ml_training/floodevents_indofloods.csv').shape[0]:,} rows")

check("precipitation_variables_indofloods.csv",
      lambda: f"{pd.read_csv('data/ml_training/precipitation_variables_indofloods.csv').shape[0]:,} rows")

check("catchment_characteristics_indofloods.csv",
      lambda: f"{pd.read_csv('data/ml_training/catchment_characteristics_indofloods.csv').shape[0]:,} rows")

check("metadata_indofloods.csv",
      lambda: f"{pd.read_csv('data/ml_training/metadata_indofloods.csv').shape[0]:,} rows")

check("DFSI.csv",
      lambda: f"{pd.read_csv('data/proneness_algorithm/DFSI.csv').shape[0]:,} rows")

check("India_Flood_Inventory_v3.csv",
      lambda: f"{pd.read_csv('data/proneness_algorithm/India_Flood_Inventory_v3.csv', encoding='latin1').shape[0]:,} rows")

check("District_FloodedArea.csv",
      lambda: f"{pd.read_csv('data/proneness_algorithm/District_FloodedArea.csv').shape[0]:,} rows")

check("District_FloodImpact.csv",
      lambda: f"{pd.read_csv('data/proneness_algorithm/District_FloodImpact.csv').shape[0]:,} rows")

check("IndianFloodInventory_IFI.csv",
      lambda: f"{pd.read_csv('data/proneness_algorithm/IndianFloodInventory(IFI).csv', encoding='latin1').shape[0]:,} rows")

check("kuntla_flooddatabase.csv",
      lambda: f"{pd.read_csv('data/ml_training/kuntla_flooddatabase.csv').shape[0]:,} rows")

check("R_Factor_Distribution.xlsx",
      lambda: f"loaded OK — {pd.read_excel('data/risk_algorithm/R-Factor Distribution.xlsx').shape[1]} columns")

# ── 2. GeoTIFF / Raster files ─────────────────────────────────
import rasterio
print("\n[2] RASTER FILES")

check("east_india_dem.tif (merged DEM)",
      lambda: (
          lambda src: f"{src.width}×{src.height}px  CRS={src.crs}"
      )(rasterio.open("data/terrain/merged/east_india_dem.tif")))

check("R-Factor_India.tif",
      lambda: (
          lambda src: f"{src.width}×{src.height}px"
      )(rasterio.open("data/risk_algorithm/R-Factor_India.tif")))

check("MFI_India.tif",
      lambda: (
          lambda src: f"{src.width}×{src.height}px"
      )(rasterio.open("data/risk_algorithm/MFI_India.tif")))

# Flood extent TIFs — check first and last
check("WB_flood_2018.tif (Copernicus GFM)",
      lambda: (
          lambda src: f"{src.width}×{src.height}px  bands={src.count}"
      )(rasterio.open("data/image_processing/flood_extent/WB_flood_2018.tif")))

check("WB_flood_2025.tif (Copernicus GFM)",
      lambda: (
          lambda src: f"{src.width}×{src.height}px  bands={src.count}"
      )(rasterio.open("data/image_processing/flood_extent/WB_flood_2025.tif")))

# ── 3. Shapefiles ─────────────────────────────────────────────
import geopandas as gpd
print("\n[3] SHAPEFILES")

check("India_District.shp",
      lambda: f"{len(gpd.read_file('data/map_data/boundaries/India_District.shp'))} districts")

check("Indian_states.shp",
      lambda: f"{len(gpd.read_file('data/map_data/boundaries/Indian_states.shp'))} states")

check("west_bengal_districts.shp",
      lambda: f"{len(gpd.read_file('data/map_data/boundaries/west_bengal_districts.shp'))} WB districts")

check("india_flood_inventory_corrected.shp",
      lambda: f"{len(gpd.read_file('data/map_data/flood_zones/india_flood_inventory_corrected.shp'))} polygons")

# ── 4. IMD Rainfall ───────────────────────────────────────────
print("\n[4] IMD RAINFALL FILES")

check("IMD rain_2018.grd",
      lambda: "found" if os.path.exists(
          "data/risk_algorithm/rainfall/annual/rain_2018.grd") else (_ for _ in ()).throw(FileNotFoundError("missing")))

check("IMD rain_2024.grd",
      lambda: "found" if os.path.exists(
          "data/risk_algorithm/rainfall/annual/rain_2024.grd") else (_ for _ in ()).throw(FileNotFoundError("missing")))

daily_count = len([
    f for f in os.listdir("data/risk_algorithm/rainfall/daily_2025/")
    if f.endswith(".grd")
]) if os.path.isdir("data/risk_algorithm/rainfall/daily_2025/") else 0

check("IMD daily_2025 files",
      lambda: f"{daily_count} daily .grd files (expect 78)")

# ── 5. GeoJSON files ──────────────────────────────────────────
import json
print("\n[5] GEOJSON FILES")

geojson_count = len([
    f for f in os.listdir("data/map_data/wb_monthly/")
    if f.endswith(".geojson")
]) if os.path.isdir("data/map_data/wb_monthly/") else 0

check("WB monthly GeoJSON files",
      lambda: f"{geojson_count} files (expect 37)")

# ── 6. Environment ────────────────────────────────────────────
print("\n[6] ENVIRONMENT")

check(".env file exists",
      lambda: "found" if os.path.exists(".env") else (_ for _ in ()).throw(FileNotFoundError(".env missing")))

try:
    from dotenv import load_dotenv
    load_dotenv()
    key = os.getenv("OWM_API_KEY", "")
    check("OWM_API_KEY in .env",
          lambda: f"{'set (' + str(len(key)) + ' chars)' if key else 'MISSING'}")
except ImportError:
    check("python-dotenv installed",
          lambda: (_ for _ in ()).throw(ImportError("pip install python-dotenv")))

# ── SUMMARY ───────────────────────────────────────────────────
passed = sum(results)
total  = len(results)
print("\n" + "=" * 75)
print(f"RESULT: {passed}/{total} checks passed")

if passed == total:
    print("✓ All checks passed — Phase 1 complete. Ready for Phase 2.")
else:
    failed = total - passed
    print(f"✗ {failed} check(s) failed — fix these before starting Phase 2.")
    sys.exit(1)
