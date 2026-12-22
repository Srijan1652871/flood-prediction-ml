# project-rainfall-history

Standalone implementation of Feature 7: historical monsoon-season rainfall
for a user-selected latitude and longitude.

## Feature explanation

The service reads offline India Meteorological Department rainfall grids and
returns the June-October rainfall history for the nearest grid cell across
2018-2024. The user receives:

- the selected coordinates and resolved grid-cell indices;
- monsoon rainfall total for each year in millimetres;
- the seven-year average;
- each year's deviation from that average; and
- warnings for missing or invalid daily values.

The frontend displays the totals as a bar chart, marks the seven-year average,
and lists the yearly values in a table. This is historical rainfall reporting,
not a forecast, flood-risk score, or live rainfall feed.

## Model and training status

This sub-project does **not** train or use a machine-learning model. There is
no model file, learned parameter, training dataset, or prediction step. The
output is calculated directly from IMD binary rainfall observations using a
deterministic grid lookup and aggregation algorithm.

Consequently, there is no model-training dataset. The files under
`data-lake/rainfall/annual/` are runtime source observations, not training
data.

## Data-lake inputs and binary format

The service reads seven annual files from:

`data-lake/rainfall/annual/`

The configured years are 2018-2024. The current configuration uses the
filename template `{year}.grd`; verify the actual filenames in the shared
data-lake before running. Each file is expected to contain daily float32
values for a national IMD grid:

- latitude origin: `6.5` degrees N;
- longitude origin: `66.5` degrees E;
- resolution: `0.25` degrees;
- dimensions: 129 latitude cells by 135 longitude cells;
- records: 365 days, or 366 for leap years;
- missing-value marker: `-999.0`; and
- current byte order: little-endian float32, `"<f4"`.

The project intentionally uses a small NumPy binary reader instead of
`imdlib`. The parser checks the expected number of values before reshaping the
file to `(days, 129, 135)`.

## Full technical workflow

### 1. Service startup

1. Run `python backend/app.py`.
2. Flask creates one `RainfallLookup` instance.
3. The lookup reads all seven annual grids into memory. This takes a few
   seconds and uses roughly 170 MB according to the project documentation.
4. The frontend is served on `0.0.0.0:5002` by default.

If an annual file is missing, has the wrong size, or cannot be interpreted as
the expected binary format, startup fails with a descriptive error.

### 2. User input

1. The user opens `http://localhost:5002`.
2. The page checks `/api/health` and reports whether the service is online.
3. The user enters latitude and longitude and selects **Get Rainfall
   History**.
4. The browser checks that both fields are numeric and sends
   `GET /api/rainfall-history?lat=<lat>&lon=<lon>`.

### 3. Request validation and grid-cell lookup

1. Flask requires both query parameters and converts them to floats.
2. It accepts latitude only in `[-90, 90]` and longitude only in `[-180, 180]`.
3. The grid index is calculated as:

   - `lat_idx = round((lat - 6.5) / 0.25)`
   - `lon_idx = round((lon - 66.5) / 0.25)`

4. Both indices are clamped to the grid edges. This means out-of-grid
   coordinates can resolve to an edge cell, so callers should use Indian
   coordinates and interpret results geographically.

### 4. Seasonal aggregation

For each year from 2018 through 2024:

1. The code calculates the zero-based day indices for June 1 and October 31.
2. It extracts that inclusive slice from the selected grid cell, covering the
   monsoon window.
3. Values at or below `-998.0` are treated as missing and excluded.
4. The remaining daily values are summed and rounded to one decimal place.
5. If every day is missing, that year's total is `null` and a warning is
   returned. Partial missing days also produce a warning.

### 5. Summary calculations

1. The average is calculated from all non-null yearly totals.
2. Each valid year's deviation is calculated as:

   `year_total_mm - seven_year_average_mm`

3. The response includes the original coordinates, grid indices, the seasonal
   window, yearly totals, average, deviations, and warnings.

### 6. Frontend output

The browser renders the API response as a seven-year rainfall bar chart. A
dashed line marks the average, and a table provides exact totals and
deviations. Missing data is shown as a warning instead of being silently
treated as rainfall.

## API

### `GET /api/rainfall-history?lat={lat}&lon={lon}`

Example response shape:

```json
{
  "lat": 25.0,
  "lon": 88.1333,
  "grid_cell": {"lat_idx": 74, "lon_idx": 87},
  "monsoon_window": "6/1 - 10/31",
  "monsoon_totals_mm": {
    "2018": 1054.3,
    "2019": 1180.2,
    "2020": 1301.5
  },
  "seven_year_average_mm": 1251.9,
  "deviation_from_average_mm": {"2018": -197.6},
  "warnings": []
}
```

### `GET /api/health`

Returns service status and the years loaded into memory:

```json
{
  "status": "ok",
  "service": "project-rainfall-history",
  "years_loaded": [2018, 2019, 2020, 2021, 2022, 2023, 2024]
}
```

## Validation

Run:

```text
python scripts/cross_validate_rainfall.py
```

The script checks six West Bengal locations, prints each year's totals and
warnings, and writes `reports/rainfall_crossvalidation.csv`. It does not prove
accuracy because no bundled ground-truth file is provided. Use it to check:

- annual files load successfully;
- missing-day counts are zero or near zero;
- totals are physically plausible, roughly 800-2500 mm for many West Bengal
  locations; and
- results can be sanity-checked against IMD published district normals.

If values are wildly implausible or most days are missing, verify the actual
file naming and change `GRID_DTYPE` only after checking byte-order evidence.
The current validated configuration uses little-endian `<f4`.

## Setup and run

1. Copy `.env.example` to `.env` and set `DATA_LAKE_PATH` if needed.
2. Install dependencies with `pip install -r requirements.txt`.
3. Run `python backend/app.py`.
4. Open `http://localhost:5002`.

The service is fully offline and needs Flask, NumPy, pandas, and
python-dotenv. No API key is required.

## Important limitations

- A coordinate is represented by one nearest 0.25-degree grid cell, not an
  area average or district average.
- The reader clamps coordinates to grid edges; this project does not perform
  district or country boundary validation.
- Annual files must match the configured filename, dimensions, day count,
  endianness, and float32 format.
- Seasonal totals are historical observations and should not be interpreted
  as future rainfall or flood probability.
- The cross-validation output is a plausibility check, not a formal accuracy
  metric.