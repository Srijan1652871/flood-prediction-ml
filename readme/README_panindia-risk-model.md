# project-panindia-risk-model

Standalone implementation of Features 3 and 4 for non-West-Bengal India:
location-based flood-risk scoring with terrain, hydrological, and atmospheric
signals, plus a separately reported Pan-India XGBoost model signal.

## Feature explanation

The service accepts a latitude, longitude, and optional scoring date. It
resolves the point to an Indian district and returns two separate outputs:

1. **Main risk score:** a transparent 0-100 heuristic made from terrain,
   hydrological, and atmospheric components. This drives the `LOW`,
   `MODERATE`, or `HIGH` label.
2. **Pan-India model signal:** a probability-like output from a trained
   `XGBRegressor`, with a grouped SHAP explanation.

The response also includes the district/state, scoring date, raw lookup values,
data-source information, rainfall warnings, and an explicit warning that the
XGBoost input row is an approximation of the model's training feature space.
This is not a live warning system or a calibrated national flood forecast.

## Model trained and used

The project trains and loads an **XGBoost `XGBRegressor`**. Training is
implemented in `scripts/train_regression.py`; runtime loads:

- `models/model_regression_v1.pkl`: serialized XGBoost regressor;
- `models/model_regression_v1_metadata.json`: feature statistics, target,
  settings, and held-out metrics.

The model uses 400 estimators, depth 6, learning rate 0.05, subsample 0.8,
column subsampling 0.8, and `random_state=42`.

### Training dataset

The model is trained on `data-lake/ml-training/train.csv`, using the Kaggle
Playground Series S4E5 schema. Its target is `FloodProbability`; its 20
features are:

`MonsoonIntensity`, `TopographyDrainage`, `RiverManagement`, `Deforestation`,
`Urbanization`, `ClimateChange`, `DamsQuality`, `Siltation`,
`AgriculturalPractices`, `Encroachments`,
`IneffectiveDisasterPreparedness`, `DrainageSystems`,
`CoastalVulnerability`, `Landslides`, `Watersheds`,
`DeterioratingInfrastructure`, `PopulationScore`, `WetlandLoss`,
`InadequatePlanning`, and `PoliticalFactors`.

The training script validates the exact schema, computes per-feature
min/max/mean statistics, holds out 15% of rows, trains on the remaining 85%,
reports R2/RMSE/MAE, and saves the model plus metadata.

### Live model limitation

These 20 columns are abstract scores, not direct geographic measurements. A
coordinate cannot honestly derive values such as `PoliticalFactors`. Live
inference therefore uses `build_proxy_feature_row()`:

- `MonsoonIntensity` is informed by recent rainfall;
- `TopographyDrainage` is informed by elevation; and
- `IneffectiveDisasterPreparedness` is informed by district DFSI.

The other 17 features default to their training-set means. The API marks this
with `feature_approximation: true`, lists the three proxy features, and warns
that the remaining 17 inputs are defaulted. The XGBoost output is an
auxiliary proxy-based signal, not native real-world model accuracy.

## Data-lake datasets and inputs

### Location and district context

- `boundaries/India_District.shp` and companion shapefile files: national
  point-in-polygon resolution using `ST_NM` and `DISTRICT`.
- `proneness/DFSI.csv`: normalized district lookup for a precomputed DFSI
  score. It is used for the preparedness proxy and heuristic context, not to
  train XGBoost.

### Terrain and soil

- `terrain/merged/east_india_dem.tif`: local DEM, used when the coordinate is
  inside its bounds.
- Open-Elevation API: fallback outside DEM coverage; the response reports
  `dem`, `open_elevation_api`, or `unavailable` as the source.
- `soil_erosivity/Pluvial_Flood_Dataset.xlsx`: soil/susceptibility data. The
  `SUSCEP` categories map to proxy clay percentages: very_low 10, low 25,
  moderate 45, high 60, very_high 75. If unusable, the fallback is 25%.

### Rainfall

- `rainfall/annual/*.grd` for 2018-2024: IMD 0.25-degree daily grids loaded
  at startup.
- `rainfall/daily_2025/*.grd`: daily 2025 grids.

The national grid starts at `(6.5, 66.5)`, uses 0.25-degree resolution,
129 latitude cells, 135 longitude cells, float32 values, and `-999` missing
values. The lookup produces lag-1, lag-3, lag-7, 3-day, 7-day, and 14-day
rainfall features. Missing values become zero in sums and are reported as
warnings.

### Validation datasets

- `ml-training/kaggle-holdout/test.csv`: unlabeled Kaggle test data used only
  to create a submission; no local score is possible because labels are
  hidden.
- `ml-training/kaggle-holdout/sample_submission.csv`: submission reference.
- `ml-training/flood_risk_dataset_india.csv`: real geographic validation
  data. It does not use the 20 Kaggle columns, so validation uses the same
  proxy row and measures signal quality, not native model accuracy.
- `ml-training/indofloods/floodevents_indofloods.csv` and
  `ml-training/indofloods/precipitation_variables_indofloods.csv`: historical
  events and precipitation joined by `EventID`. This is a positive-event
  hit-rate check, not a full classification evaluation.

## Full technical workflow

### 1. Train and prepare

1. Run `python scripts/train_regression.py`.
2. Load `ml-training/train.csv` and validate all 20 features plus
   `FloodProbability`.
3. Compute feature statistics and split 85/15 with `random_state=42`.
4. Train XGBRegressor and evaluate the untouched validation rows.
5. Save model and metadata under `models/`.
6. The application refuses to start if the model artifact is absent.

### 2. Startup

1. Install dependencies and configure `DATA_LAKE_PATH`, optional
   `OWM_API_KEY`, host, and port in `.env`.
2. Run `python backend/app.py` on port 5005.
3. Startup loads the district polygons, opens the DEM, preloads annual
   rainfall grids, loads XGBoost, and builds a SHAP TreeExplainer.
4. Open `http://localhost:5005`.

### 3. User input and resolution

1. The user enters latitude/longitude and optionally a `YYYY-MM-DD` date.
2. The browser sends `GET /api/flood-risk?lat=<lat>&lon=<lon>`.
3. Flask parses numeric coordinates and validates latitude `[-90, 90]` and
   longitude `[-180, 180]`; invalid requests return HTTP 400.
4. The backend creates `Point(lon, lat)` and finds the containing district.
5. District names are lowercased and stripped of non-alphanumeric characters
   before DFSI matching.
6. A valid explicit date is used. Otherwise the current date is used for
   supported years; outside them, the same month/day in fallback year 2024
   is used and `scoring_date_is_proxy` is set true.

### 4. Collect raw inputs

1. Read elevation from the DEM or call Open-Elevation when outside coverage.
2. Look up DFSI and soil/susceptibility context.
3. Convert the location to an IMD grid cell and collect rainfall lags/sums.
4. If `OWM_API_KEY` exists, request current pressure from OpenWeatherMap;
   otherwise use the atmospheric fallback and report the source/status.

### 5. Compute the primary heuristic score

The score totals 100 points:

- **Terrain, maximum 40:** 60% inverse elevation risk and 40% clay risk.
  Elevation reaches its cutoff at 100 m; clay reaches its cutoff at 60%.
- **Hydrological, maximum 40:** seven-day rainfall, saturated at 200 mm.
- **Atmospheric, maximum 20:** lower pressure increases the score between
  990 hPa and 1013 hPa; missing pressure contributes 30% of this maximum.

The sum is capped at 100. Labels are `HIGH` for score >= 70, `MODERATE` for
score >= 40 and < 70, and `LOW` below 40.

### 6. Compute and explain the XGBoost signal

1. Initialize all 20 model features to their training means.
2. Replace `MonsoonIntensity` using rainfall with a 300 mm saturation proxy.
3. Replace `TopographyDrainage` using inverse elevation over 500 m.
4. Replace `IneffectiveDisasterPreparedness` using DFSI on a 0-20 scale.
5. Predict with XGBRegressor and clamp the result to `[0, 1]`.
6. Compute SHAP values and group absolute contributions into environmental /
   climate, infrastructure / water management, and human / policy buckets.

### 7. Return and display

The API returns the heuristic score/label, component scores, model probability,
SHAP breakdown, district/state, scoring date, raw values, data sources,
proxy metadata, and warnings. The frontend renders the score, factor bars,
separate XGBoost signal, SHAP bars, proxy warning, expandable raw inputs, and
rainfall-gap warnings.

## API

### `GET /api/flood-risk?lat={lat}&lon={lon}&date={YYYY-MM-DD}`

Returns the complete hybrid result. The date is optional.

### `GET /api/health`

Returns service status, XGBoost algorithm name, and the internal held-out
metrics saved during training.

## Validation and reports

- `python scripts/validate_regression.py` reprints genuine internal holdout
  metrics and creates an optional Kaggle submission.
- `python scripts/validate_against_india_grounded.py` checks proxy signal
  quality against the real India-grounded dataset.
- `python scripts/validate_against_real_events.py` checks hit rate against
  positive INDOFLOODS events only.
- `python scripts/feature_importance_regression.py` writes the feature plot.

These checks are not native-feature-space accuracy for live proxy inference.

## Setup and run

1. Copy `.env.example` to `.env` and set `DATA_LAKE_PATH`.
2. Optionally set `OWM_API_KEY` for live pressure data.
3. Install with `pip install -r requirements.txt`.
4. Train with `python scripts/train_regression.py`.
5. Optionally run validation scripts.
6. Start with `python backend/app.py` and open `http://localhost:5005`.

## Important limitations

- The XGBoost schema is synthetic Kaggle feature scores, not a physically
  grounded national flood dataset.
- Only three of 20 live model features use location data; 17 are means.
- The primary score is heuristic, not calibrated probability or official
  warning guidance.
- DEM coverage is regional; most locations use the external elevation API.
- Rainfall gaps become zero in aggregates and can lower hydrological score.
- Pressure depends on optional external API availability.