# project-map-viewer

Standalone implementation of Features 1, 2, and 9: interactive flood-map
display, location pinning/search, and temporal/layer controls for West Bengal.

## Feature explanation

This project is a map visualization service. It lets a user view district
boundaries, inspect precompiled monthly flood-status layers, switch between
years and monsoon months, display a historical flood layer, search for a
place, and click the map to pin a coordinate.

It does **not** calculate a flood-risk score, run a flood prediction model, or
provide a live warning. Risk scoring belongs to the separate risk-model
projects. The colors shown on the map are visualization indicators, not
probabilities.

## Model and training status

This sub-project does **not** train or use a machine-learning model. There is
no model artifact, training script, learned parameter, feature engineering
pipeline, or prediction endpoint. The service only serves and styles
geospatial data.

Therefore, there is no training dataset for this project. The data-lake files
described below are visualization and preprocessing inputs, not datasets used
to fit a model.

## Data-lake inputs

Paths are resolved below `DATA_LAKE_PATH`, which defaults to `../data-lake`.

### West Bengal monthly layers

`wb_monthly_geojson/{year}/wb_flood_{year}_{month}.geojson` contains the
precompiled monthly district GeoJSON served live by the backend. The
configured year range is 2018-2025 and the configured months are June through
October. Each feature normally contains properties such as `district`,
`state`, `year`, `month`, `month_name`, `flood`, `event_type`, and `notes`.

The frontend interprets `flood` values of `1`, `"1"`, or `true` as flooded and
uses red styling. Other values use green styling.

### Inputs for Flood History generation

- `boundaries/west_bengal_districts.shp` and its companion `.dbf`, `.prj`,
  `.shx`, and `.cpg` files: West Bengal district polygons.
- `proneness/India_Flood_Inventory_v3.csv`: historical flood-event inventory,
  used by the one-time conversion script.

The project does not need the full-India `India_District.shp` for its current
West Bengal-only scope.

## Full technical workflow

### 1. Optional Flood History preprocessing

The historical layer is generated before use with:

```text
python scripts/convert_ifi_to_geojson.py
```

The script:

1. Reads the West Bengal district shapefile with GeoPandas.
2. Reprojects it to EPSG:4326 when required.
3. Loads the IFI v3 CSV with pandas.
4. Finds the district column, accepting `Districts`, `District`, or
   `district`, and finds the `State` column when available.
5. Filters inventory rows to `West Bengal` when a state column exists.
6. Normalizes district names by trimming whitespace and converting to
   lowercase.
7. Counts historical inventory records for each district.
8. Joins those counts to the district polygons.
9. Adds `historical_event_count` and a boolean
   `historically_flood_prone` flag, where the count is greater than zero.
10. Writes the canonical project-local output to
    `data/flood_history.geojson`.

This generated GeoJSON is the only source for the Flood History layer. If the
IFI source changes, regenerate the file.

### 2. Backend startup

1. Run `python backend/app.py` from this project.
2. Flask serves `frontend/index.html` and exposes the map APIs.
3. The app does not read shapefiles during normal requests. It serves the
   precompiled monthly GeoJSON and the generated history GeoJSON directly.
4. The default server listens on `0.0.0.0:5003`; host, port, debug mode, and
   data-lake path can be changed through environment variables.

### 3. Frontend initialization

1. The user opens `http://localhost:5003`.
2. The page loads Leaflet from the configured CDN.
3. It calls `/api/health` to show server status.
4. It calls `/api/map-config` to populate year/month controls and set the
   initial map center at latitude `23.5`, longitude `87.5`, zoom `7`.
5. It requests the selected monthly GeoJSON and adds it as a Leaflet layer.

### 4. Monthly district layer workflow

1. The user selects a year and a monsoon month.
2. The frontend requests
   `GET /api/wb-geojson/<year>/<month>`.
3. The backend builds the expected path using a zero-padded month and loads
   the matching JSON file.
4. If the file is missing, the backend returns HTTP 404 with the expected
   path.
5. The frontend replaces the current district layer with the returned
   FeatureCollection.
6. For every feature, the frontend searches common property names for the
   flood status and styles flooded districts red and non-flooded districts
   green.
7. Changing year or month reloads the layer, so district colors reflect the
   selected time period.

### 5. Flood History layer workflow

1. The user selects **Flood History**.
2. The frontend requests `GET /api/flood-history`.
3. The backend reads `data/flood_history.geojson` if it exists.
4. If preprocessing has not been run, the backend returns HTTP 404 with an
   instruction to run `scripts/convert_ifi_to_geojson.py`.
5. The frontend styles districts with at least one historical event using a
   stronger orange fill and districts with no recorded event using a faint
   orange fill.
6. This layer is historical and is not changed by the selected year/month
   controls.

### 6. Search and map pin workflow

1. The user enters a place name, such as `Kolkata`, and selects **Search**.
2. The browser sends the query to the client-side Nominatim geocoding service.
3. When a result is returned, Leaflet pans and zooms to the result and places
   a marker.
4. When the user clicks the map, the frontend records the clicked latitude
   and longitude and displays them in the pinned-location box.
5. Pinning only displays coordinates. It does not call a risk model or
   calculate a prediction.

## API

### `GET /api/wb-geojson/<year>/<month>`

Returns the requested precompiled monthly GeoJSON FeatureCollection. The
configured valid values are years 2018-2025 and months 6-10.

### `GET /api/flood-history`

Returns the generated historical FeatureCollection, or HTTP 404 when
`data/flood_history.geojson` has not been created.

### `GET /api/map-config`

Returns the single source of truth for available years, monsoon months,
month names, initial map center, and default zoom.

### `GET /api/health`

Returns service status and whether the generated Flood History file exists:

```json
{
  "status": "ok",
  "service": "project-map-viewer",
  "flood_history_available": true
}
```

## Setup and run

1. Copy `.env.example` to `.env` and adjust `DATA_LAKE_PATH` if needed.
2. Install dependencies with `pip install -r requirements.txt`.
3. Generate the historical layer with
   `python scripts/convert_ifi_to_geojson.py`.
4. Start the service with `python backend/app.py`.
5. Open `http://localhost:5003`.

GeoPandas, pandas, and Shapely are required mainly for the one-time
conversion. The live Flask service serves JSON files and does not process
shapefiles on each request.

## Important limitations

- Monthly layers are precompiled snapshots and are not live sensor or
  satellite feeds.
- The map is West Bengal-focused and does not provide full-India coverage.
- Missing monthly files produce a 404 rather than an inferred result.
- Flood History depends on district-name normalization and the quality of
  the IFI records; unmatched spellings may produce zero counts.
- Nominatim search is a client-side external dependency and may be subject to
  service availability or usage limits.
- No model training, model inference, risk scoring, or live forecasting is
  part of this project.