# project-dfsi-proneness

Standalone implementation of Feature 5: long-term flood vulnerability and
district flood proneness using the District Flood Severity Index (DFSI).

## Feature explanation

The service accepts a latitude and longitude and answers: **which Indian
district contains this point, how prone is that district to long-term flood
impact, and what historical and infrastructure context is available?**

The result contains:

- the resolved district and state;
- the district's DFSI score and one of `HIGHLY PRONE`, `MODERATELY PRONE`, or
  `LOW PRONE`;
- a fixed recommendation associated with that label;
- historical flood-event context;
- historical fatalities, injuries, and mean flood duration when available; and
- dams/reservoirs within 50 km, including distance, usage, and condition fields.

This is a long-term, district-level lookup. It is not a live flood warning,
rainfall forecast, inundation simulation, or real-time risk score.

## Model and training status

This sub-project does **not** train or load a machine-learning model. There is
no model file, feature vector, fitting step, learned parameter, or external
prediction API. The output is produced by a deterministic rules-and-lookup
pipeline:

1. `DFSI.csv` supplies a precomputed DFSI value for the matched district. The
	project uses that value as an input table; it does not calculate or train
	the DFSI here.
2. `backend/proneness_algorithm.py` converts the score into a label using
	fixed thresholds: score >= 17.0 is `HIGHLY PRONE`, score >= 14.0 is
	`MODERATELY PRONE`, and a lower score is `LOW PRONE`.
3. The same request gathers historical and nearby-dam context through direct
	CSV lookups and a geographic distance calculation.

Consequently, there is no training dataset for this project. The data-lake
files listed below are runtime reference datasets, not datasets used to fit a
model. A future ML implementation would need a separate training script,
training labels/features, saved model artifact, and inference path.

## Data-lake inputs

Paths are resolved below `DATA_LAKE_PATH`, which defaults to `../data-lake`
when running from this sub-project.

### Required location and scoring data

- `boundaries/India_District.shp` and its companion `.dbf`, `.prj`, and `.shx`
  files: Indian district polygons used for point-in-polygon resolution. The
  current configuration reads `ST_NM` as the state and `DISTRICT` as the
  district.
- `proneness/DFSI.csv`: precomputed district DFSI values. The implementation
  reads the first matching district name case-insensitively and uses the
  `DFSI` column as the score. State is passed into the lookup but is not used
  to disambiguate duplicate district names.

### Historical context data

- `proneness/District_FloodImpact.csv`: district-level aggregate values. The
  current implementation reads `Dist_Name`, `Human_fatality`,
  `Human_injured`, and `Mean_Flood_Duration` and returns them as fatalities,
  injuries, and mean duration.
- `proneness/India_Flood_Inventory_v3.csv`: historical flood inventory used
  for event-count context. The code attempts a district match first and
  otherwise counts records matching the state. In the current file the
  district field is named `Districts` (plural), while the implementation
  looks for `District`; therefore the normal path is the state-level fallback
  using the `State` column.

### Nearby infrastructure data

- `proneness/dams and reservoirs (1).csv`: dam/reservoir reference data. The
  code reads latitude/longitude, `MAIN_USAGE`, and status information, then
  returns records within a 50 km radius of the user coordinate.

Other files currently present under `data-lake/proneness/`, such as
`District_FloodedArea.csv`, `IndianFloodInventory(IFI).csv`,
`dfo_flood_records.csv`, and `ifi_polygons_corrected/`, are not read by the
current request path. `dfo_flood_records.csv` is defined in configuration for
future fallback use but is not loaded by `DistrictLookup`.

## Full technical workflow

### 1. Service startup

1. `python backend/app.py` imports the Flask application.
2. `DistrictLookup()` loads the district shapefile with GeoPandas and the
	DFSI, flood-impact, and flood-inventory CSVs with pandas.
3. If the shapefile CRS is not EPSG:4326, it is reprojected to EPSG:4326 so
	that longitude and latitude can be compared directly.
4. The frontend is served from `frontend/index.html`; the default server is
	`0.0.0.0:5001`.

### 2. User input and browser request

1. The user enters latitude and longitude in the web page and selects **Check
	Proneness**.
2. The browser parses both values as numbers and rejects empty or non-numeric
	input locally.
3. It sends `GET /api/flood-proneness?lat=<lat>&lon=<lon>` to the Flask
	service.
4. Flask requires both query parameters, converts them to floats, and checks
	latitude is in `[-90, 90]` and longitude is in `[-180, 180]`. Invalid
	requests receive HTTP 400 with an error message.

### 3. Coordinate-to-district resolution

1. The backend creates a Shapely point as `Point(lon, lat)`.
2. It selects district polygons whose geometry `contains` that point.
3. The first matching polygon supplies `DISTRICT` and `ST_NM`.
4. If no polygon contains the point, the response is marked `resolved: false`
	and explains that the point may be outside India, in the ocean, or in a
	coverage gap. No score or context lookup is performed in that case.

### 4. DFSI lookup and classification

1. For a resolved district, the backend finds the district-name and score
	columns in `DFSI.csv` using case-insensitive candidate column matching.
2. It compares the shapefile district name with the CSV district name after
	trimming whitespace and converting to lowercase.
3. The first matching `DFSI` value is converted to a float. Missing or
	non-numeric values produce a `null` score.
4. The score is classified with fixed rules:

	| DFSI score | Label |
	| --- | --- |
	| `>= 17.0` | `HIGHLY PRONE` |
	| `>= 14.0` and `< 17.0` | `MODERATELY PRONE` |
	| `< 14.0` | `LOW PRONE` |
	| missing | `UNKNOWN` |

5. A fixed recommendation string is selected from the label. The
	recommendation is explanatory text, not a second model prediction.

### 5. Historical context aggregation

1. `District_FloodImpact.csv` is matched by district name, again ignoring
	case and surrounding whitespace. The first matching row supplies aggregate
	fatalities, injuries, and mean flood duration.
2. The historical inventory is counted using a district match when a column
	named `District` exists and has matches. If it does not, the code counts
	records whose `State` equals the resolved state after normalization.
3. Missing impact data returns `null`; a missing count path returns `0`.

### 6. Nearby-dam calculation

1. The dam CSV is loaded lazily on the first request and then cached in
	memory.
2. The implementation finds latitude, longitude, name, usage, and condition
	columns from case-insensitive candidate names.
3. For every row with numeric coordinates, it calculates great-circle distance
	with the Haversine formula using an Earth radius of 6,371 km.
4. Rows at most 50 km from the original user coordinate are retained and
	sorted from nearest to farthest.
5. Each returned dam includes its name, rounded distance, usage, condition,
	and boolean flags for flood-control usage and poor/unreliable condition.

### 7. Response and displayed output

The backend returns JSON containing the original coordinates, resolution
status, location, DFSI score, label, recommendation, historical event count,
impact object, nearby dams, and nearby-dam count. The frontend renders the
location, score badge, recommendation, historical values, and a nearby-dam
table. It also calls `/api/health` on page load to show whether the service is
online and how many district polygons were loaded.

## API

### `GET /api/flood-proneness?lat={lat}&lon={lon}`

Returns the complete deterministic result described above. Example:

```text
http://localhost:5001/api/flood-proneness?lat=24.8949&lon=87.9756
```

### `GET /api/health`

Returns service status and the number of loaded district polygons:

```json
{
  "status": "ok",
  "service": "project-dfsi-proneness",
  "districts_loaded": 0
}
```

The actual `districts_loaded` value depends on the shapefile.

## Setup and run

1. Copy `.env.example` to `.env` and adjust `DATA_LAKE_PATH` if required.
2. Install dependencies with `pip install -r requirements.txt`.
3. Start the service with `python backend/app.py`.
4. Open `http://localhost:5001`.

The environment needs Flask, GeoPandas, pandas, Shapely, and
python-dotenv. On Windows, GeoPandas may be easiest to install from
conda-forge if its GDAL/Fiona dependencies do not install cleanly from pip.

## Important implementation limits

- Results are only as current and complete as the checked-in data-lake
  tables; there is no live external data source.
- DFSI values are precomputed inputs and are not recalculated by this
  service.
- District-name spelling and boundary coverage affect joins and resolution.
- The current inventory fallback is state-level because the inventory uses
  `Districts` rather than the exact `District` column name expected by the
  code.
- The dam file uses a global reference table. Its optional name and condition
  fields depend on the candidate column names and value formats found in the
  CSV.
