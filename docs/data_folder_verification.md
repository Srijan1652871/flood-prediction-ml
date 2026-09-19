# Data Folder Verification Report

**Checked against:** merged_phases.md + corrections.md path references
**Result: 4 issues found — 3 must fix before building, 1 cleanup**

---

## What is correct (no action needed)

- data/terrain/tiles/ — all 35 SRTM tiles present (n21–n27, e085–e089)
- data/terrain/merged/east_india_dem.tif — already merged, skip merge_srtm_tiles.py
- data/risk_algorithm/R-Factor Distribution.xlsx — correct filename with space
- data/risk_algorithm/MFI_India.tif — present
- data/risk_algorithm/rainfall/daily_2025/ — all 78 daily .grd files at root level, correct
- data/map_data/boundaries/IMD_SubDivisons.shp — present with all sidecar files
- data/map_data/boundaries/India_District.shp — present (with .prj you created)
- data/map_data/boundaries/Indian_states.shp — present
- data/map_data/boundaries/west_bengal_districts.shp — present (health check will now pass)
- data/map_data/flood_zones/india_flood_inventory_corrected.shp — present (health check will now pass)
- data/map_data/wb_monthly/2018/ through 2025/ — all 37 GeoJSONs in year subfolders, correct
- data/ml_training/ — all 9 CSV files present
- data/proneness_algorithm/ — all 7 CSV files present
- data/image_processing/flood_extent/ — all 8 TIF files present (2018–2025)

---

## Issue 1 — MUST FIX — gadm41_IND_2.shp is missing

**Problem:**
gadm41_IND_2.shp is not in data/map_data/boundaries/. This file is the primary
district shapefile used by district_lookup.py (corrections.md version). Without
it, Flask will throw FileNotFoundError on startup and nothing will run.

**Fix:**
You downloaded gadm41_IND_shp.zip earlier. Extract it and copy these 4 files
into data/map_data/boundaries/:

    gadm41_IND_2.cpg
    gadm41_IND_2.dbf
    gadm41_IND_2.prj
    gadm41_IND_2.shp
    gadm41_IND_2.shx

The other levels (0, 1, 3) are not needed by the code — only Level 2.

---

## Issue 2 — MUST FIX — Annual rainfall files have wrong names

**Problem:**
Your files are named:  rain_2018.grd  rain_2019.grd  ... rain_2024.grd
imdlib expects:        rain2018.grd   rain2019.grd   ... rain2024.grd

The underscore before the year causes imdlib to not find the files.
RainfallLookup._load_year() will raise FileNotFoundError for every year lookup.

**Fix:**
Rename all 7 files in data/risk_algorithm/rainfall/annual/ :

    rain_2018.grd  →  rain2018.grd
    rain_2019.grd  →  rain2019.grd
    rain_2020.grd  →  rain2020.grd
    rain_2021.grd  →  rain2021.grd
    rain_2022.grd  →  rain2022.grd
    rain_2023.grd  →  rain2023.grd
    rain_2024.grd  →  rain2024.grd

You can do this quickly in Windows with this PowerShell command
(run from inside the annual/ folder):

    Get-ChildItem rain_*.grd | Rename-Item -NewName { $_.Name -replace 'rain_','rain' }

---

## Issue 3 — MUST FIX — Misplaced annual .grd files inside daily_2025/rain/

**Problem:**
There is a subfolder data/risk_algorithm/rainfall/daily_2025/rain/ containing:

    2018.grd  2019.grd  2020.grd  2021.grd  2022.grd  2023.grd  2024.grd

These are duplicates of your annual files placed in the wrong location.
The daily_2025/ folder should only contain the 78 rain_ind0.25_25_MM_DD.grd files
at its root. The rain/ subfolder and these files inside it are not used by any code.

**Fix:**
Delete the entire data/risk_algorithm/rainfall/daily_2025/rain/ subfolder.
It is not referenced anywhere in the code and will not cause a crash (it is just
dead data), but it is confusing and wastes space. Deleting it is the clean choice.

---

## Issue 4 — MUST FIX — processed/ folder does not exist

**Problem:**
data/image_processing/processed/ is set in Config.PROCESSED_IMG_DIR and used by
image_processor.py to save overlay images. If the folder does not exist, the
image processing route will crash on first upload.

**Fix:**
Create the empty folder manually:

    data/image_processing/processed/

Just create it as an empty folder. You can put a .gitkeep file inside it if you
want Git to track it.

---

## One extra thing to note

data/image_processing/ contains MFI_India.png and R-factor_India.png.
These are PNG images (likely visualisation maps). They are not used by any code —
the code uses data/risk_algorithm/MFI_India.tif and data/risk_algorithm/R-Factor Distribution.xlsx
respectively. These PNG files are harmless but are not data files — they are just
reference images. No action needed.

---

## Summary

| # | Issue | Severity | Fix |
|---|---|---|---|
| 1 | gadm41_IND_2.shp missing from boundaries/ | MUST FIX | Copy 5 files from GADM zip |
| 2 | Annual .grd files named rain_YYYY.grd not rainYYYY.grd | MUST FIX | Rename 7 files |
| 3 | daily_2025/rain/ subfolder with misplaced files | MUST FIX | Delete that subfolder |
| 4 | data/image_processing/processed/ does not exist | MUST FIX | Create empty folder |
