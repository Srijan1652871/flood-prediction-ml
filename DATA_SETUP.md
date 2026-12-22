# Local data setup

The raw datasets are excluded from Git. Obtain the datasets from your authorized
sources and restore their original paths under `data-lake/`. See
[`data-lake/DATASETS.md`](data-lake/DATASETS.md) for the catalog.

## Runtime inputs

| Service | Required data under `data-lake/` |
| --- | --- |
| DFSI | `boundaries/India_District.*`, `proneness/DFSI.csv`, `proneness/District_FloodImpact.csv`, `proneness/India_Flood_Inventory_v3.csv`, `proneness/dams and reservoirs (1).csv` |
| Rainfall history | `rainfall/annual/` |
| Map viewer | `wb_monthly_geojson/` |
| WB risk | `boundaries/west_bengal_districts.*`, `proneness/DFSI.csv`, `terrain/merged/`, `soil_erosivity/`, `rainfall/annual/`, `rainfall/daily_2025/`, `flood_extent/` |
| Pan-India risk | `boundaries/India_District.*`, `proneness/DFSI.csv`, `terrain/merged/`, `soil_erosivity/`, `rainfall/annual/`, `rainfall/daily_2025/` |
| Future projection | WB boundaries, DFSI, terrain, soil and rainfall inputs |
| Image segmentation | No raw dataset needed for inference. Validation uses `flood_extent/`. |

Training and research scripts may also require `ml-training/`, `indofloods/`,
`catchments/`, or other cataloged assets. Keep all shapefile companion files
together. The map service also uses the included project-local
`project-map-viewer/data/flood_history.geojson`.

## Run locally

Copy each service's `.env.example` to `.env`, set `DATA_LAKE_PATH` if needed,
and optionally add your OpenWeatherMap key to the local `.env` only.

From the desired service directory, install `requirements.txt` and run
`python backend/app.py`. See `run.md` for ports. The WB, Pan-India and future
services use the included pretrained model artifacts. The future service also
uses its included rainfall baseline JSON.

Confirm dataset redistribution rights before sharing raw data. For a shared
download, use an authorized storage location and document access instructions.
