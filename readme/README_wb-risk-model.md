# project-wb-risk-model

Standalone West Bengal flood-risk service for Features 3 and 4. It combines a
transparent heuristic risk score, a trained RandomForest flood classifier, and
an optional Sentinel-1 flood-extent component. It also exposes a separate
historical year-level district prediction endpoint.

## Feature explanation

The main feature accepts latitude, longitude, and an optional scoring date. It
resolves the point to a West Bengal district and returns:

- a 0-100 heuristic risk score and `LOW`, `MODERATE`, or `HIGH` label;
- terrain, hydrological, atmospheric, and optional satellite components;
- a trained RandomForest flood prediction and probability;
- SHAP contribution percentages for the RandomForest prediction;
- raw environmental inputs, data sources, and warnings; and
- whether the scoring date is a proxy date.

The heuristic score and ML prediction are deliberately separate signals. The
heuristic factor bars explain the heuristic score exactly. The SHAP bars
explain the RandomForest classification only; they do not explain the
heuristic score.

The frontend also provides a **district/year flood probability** view using
`/api/flood-probability`. That endpoint trains a year-specific chronological
RandomForest on labels from years before the requested year and takes the
maximum probability across June-October.

## Models and training datasets

### Main RandomForest model

The main model is a scikit-learn **`RandomForestClassifier`** trained by
`scripts/train_wb_model.py` with 300 trees and `class_weight="balanced"`.
It is saved as:

- `models/model_wb_districts_v2.pkl`;
- `models/label_encoders_wb.pkl`; and
- `models/model_wb_districts_v2_metadata.json`.

Its 11 features are:

`district_enc`, `year`, `month`, `elevation`, `dfsi_score`, `rain_lag_t1`,
`rain_lag_t3`, `rain_lag_t7`, `rain_sum_3d`, `rain_sum_7d`, and
`rain_sum_14d`.

The training table is the generated project-local file
`data/generated/wb_flood_labels_2018_2024_enriched.csv`. It is generated from
these shared data-lake inputs:

- `data-lake/flood_extent/WB_flood_2018.tif` through
  `WB_flood_2024.tif`: Sentinel-1 binary flood masks;
- `data-lake/boundaries/west_bengal_districts.shp`: district geometries;
- `data-lake/rainfall/annual/*.grd`: rainfall used to identify the peak
  monsoon month; and
- `data-lake/proneness/DFSI.csv`: district DFSI and static context.

### Label-generation logic

The Sentinel-1 rasters provide one flood mask per year, not one mask per
month. For each district/year, the generator calculates the fraction of
district pixels whose value equals the configured flood value `1`. A district
is flooded for that year when at least 2% of its pixels are flooded.

Because the model schema requires a month, the generator calculates June,
July, August, September, and October rainfall totals at the district centroid
and assigns `flood=1` only to the highest-rainfall monsoon month when that
district was flooded in the annual Sentinel mask. The other four months get
`flood=0`. This is a documented label simplification, not monthly ground
truth from Sentinel-1.

The resulting dataset contains five monsoon rows per district/year and is the
actual training dataset for the saved RandomForest.

### Historical district/year model

`backend/historical_model.py` contains a second RandomForest path used by
`/api/flood-probability`. It uses the same generated enriched label table but
trains lazily for each requested target year:

1. Select rows whose year is earlier than the target year.
2. Encode districts with the deterministic district-to-code mapping.
3. Train a new `RandomForestClassifier` for that target year.
4. Predict each of June-October for the selected district and year.
5. Return the maximum monthly probability as the year-level probability,
   together with month-level predictions.

This chronological model is cached in memory per target year and is separate
from the saved production model loaded by the main risk endpoint.

## Runtime data-lake inputs

- `boundaries/west_bengal_districts.shp` and companion files: point-in-
  polygon resolution and district centroids.
- `terrain/merged/east_india_dem.tif`: elevation at the requested point.
- `proneness/DFSI.csv`: district flood-severity context.
- `soil_erosivity/Pluvial_Flood_Dataset.xlsx`: clay/susceptibility input, with
  a configured fallback when expected columns are unavailable.
- `soil_erosivity/R-factor Distribution.xlsx`: district R-factor input, with a
  configured default when a match is unavailable.
- `rainfall/annual/*.grd`: daily rainfall grids for 2018-2024.
- `rainfall/daily_2025/*.grd`: daily rainfall grids for 2025.
- `flood_extent/WB_flood_2018.tif` through `WB_flood_2025.tif`: Sentinel-1
  masks used for label generation, satellite scoring, and 2025 validation.
- OpenWeatherMap API: optional current pressure for the atmospheric component.

The rainfall reader expects the national IMD 0.25-degree grid with origin
`(6.5, 66.5)`, dimensions 129 x 135, and float32 values. The configured byte
order must match the files.

## Full technical workflow

### 1. Generate labels

Run:

```text
python scripts/generate_labels_from_sentinel.py
```

The script loads West Bengal polygons, rainfall grids, elevation, and annual
Sentinel masks. It computes district flood fractions, assigns peak-rainfall
months, and writes `data/generated/wb_flood_labels_2018_2024_enriched.csv`.

### 2. Train and validate the saved model

Run:

```text
python scripts/train_wb_model.py
python scripts/validate_wb_model.py
```

Training creates the model, encoder, and metadata artifacts. The training
script's random 80/20 metrics are only a sanity check. The validation script
builds independent 2025 labels from `WB_flood_2025.tif`, computes the same
peak-rainfall month logic, and evaluates the saved model against those rows.

The current checked-in validation report is a critical warning:

- rows evaluated: 100;
- positive rate: 11%;
- accuracy: 0.89;
- precision: 0.00;
- recall: 0.00; and
- F1: 0.00.

The model predicted all 2025 holdout rows as non-flooded. Accuracy alone is
therefore misleading for flood-warning use; recall and missed floods matter.

### 3. Start the service

1. Copy `.env.example` to `.env`, set `DATA_LAKE_PATH`, and optionally set
   `OWM_API_KEY`.
2. Install `requirements.txt`.
3. Run `python backend/app.py`.
4. Open `http://localhost:5004`.
5. Startup loads the district, elevation, rainfall, satellite, saved model,
   SHAP explainer, and historical-model services.

### 4. Main risk request

1. The user enters latitude and longitude and optionally `date=YYYY-MM-DD`.
2. The browser sends `GET /api/flood-risk?lat=<lat>&lon=<lon>&date=<date>`.
3. Flask validates numeric coordinate ranges.
4. The backend resolves the point inside a West Bengal district. Points
   outside West Bengal return `resolved: false` and a message to use the
   Pan-India project.
5. It resolves the scoring date. Without a supported explicit date, the
   current month/day is mapped to fallback year 2024 and flagged as a proxy.
6. It reads DFSI, elevation, clay, R-factor, pressure, and rainfall lags and
   rolling sums.
7. It checks Sentinel-1 satellite status at the point. If unavailable, the
   heuristic falls back to the no-satellite maxima.

### 5. Heuristic risk-score calculation

With satellite data available, the maxima are terrain 30, hydrological 35,
atmospheric 15, and satellite 20. Without it, terrain/hydrological/
atmospheric maxima are 40/40/20.

- Terrain combines inverse elevation, clay susceptibility, and R-factor.
- Hydrological score uses seven-day rainfall, saturated at 200 mm.
- Atmospheric score increases as pressure falls from 1013 hPa toward 990 hPa;
  missing pressure contributes 30% of the atmospheric maximum.
- Satellite score comes from the available Sentinel-1 flood-extent lookup.

The components are summed and capped at 100. Scores >= 70 are `HIGH`, scores
>= 40 are `MODERATE`, and lower scores are `LOW`.

### 6. Main RandomForest and SHAP output

1. The district is converted using the saved training encoder.
2. The 11 feature values are assembled from date, elevation, DFSI, and
   rainfall lookups.
3. The saved RandomForest returns `flood_predicted` and
   `flood_probability`.
4. SHAP TreeExplainer values are grouped into terrain, hydrological, and
   context buckets and normalized as percentages.
5. The response returns heuristic factors and the separate `wb_model` block.

### 7. Historical probability request

1. The frontend loads available years and district names from
   `/api/flood-probability-options`.
2. The user selects a target year and district.
3. The browser calls `/api/flood-probability?year=<year>&district=<district>`.
4. The historical model trains only on rows before the requested year.
5. It predicts June-October and returns the maximum as the year-level
   probability plus month-level results.

## API

### `GET /api/flood-risk?lat={lat}&lon={lon}&date={optional YYYY-MM-DD}`

Returns the heuristic score, components, trained-model result, SHAP groups,
raw inputs, source fields, and warnings.

### `GET /api/flood-probability-options`

Returns supported years 2019-2025 and the available West Bengal districts.

### `GET /api/flood-probability?year={year}&district={district}`

Returns the chronological year-level and June-October monthly predictions.

### `GET /api/health`

Returns service status and saved model metadata.

## Additional validation tools

- `scripts/backtest_wb.py`: chronological diagnostic backtest; does not alter
  the saved production model.
- `scripts/feature_importance_wb.py`: writes a global RandomForest Gini
  feature-importance plot.
- `reports/validation_report.txt`: independent 2025 holdout report.

## Important limitations

- Training labels are annual Sentinel masks converted into one peak-rainfall
  month per district/year; they are not true monthly ground truth.
- The current independent 2025 report has zero recall and zero F1.
- The heuristic score is not a calibrated probability.
- Missing clay, R-factor, pressure, rainfall, elevation, or satellite data can
  trigger defaults or warnings.
- Current-date requests may use proxy year 2024 because the data does not
  extend indefinitely.
- The service covers West Bengal only; use the Pan-India project elsewhere.