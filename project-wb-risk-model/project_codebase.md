# Project Codebase

## `README.md`

```markdown
# project-wb-risk-model

Standalone service for Feature 3 (WB half), Feature 4 (WB half + satellite),
and the WB District Prediction Card. First real ML model in the sequence.

## Setup and run order (STRICT — each step needs the previous one's output)

1. `cp .env.example .env`, set `DATA_LAKE_PATH` and `OWM_API_KEY`.
2. `pip install -r requirements.txt`
3. `python scripts/generate_labels_from_sentinel.py` — builds training labels from real Sentinel-1 data (~5-10 min, reads 7 years of rainfall + 7 flood-extent rasters)
4. `python scripts/train_wb_model.py` — trains the model, prints a quick internal sanity-check accuracy (NOT the real number)
5. `python scripts/validate_wb_model.py` — **the real accuracy check**, against the independent 2025 holdout. Read `reports/validation_report.txt` before trusting this model for anything.
6. Optional: `python scripts/backtest_wb.py` and `python scripts/feature_importance_wb.py`
7. `python backend/app.py`, open `http://localhost:5004`

## Design decisions worth understanding before you rely on this

- **Risk Score vs. WB Model are two separate signals, on purpose.** See the top of the full-source document. Don't try to make them match — they're answering different questions (a deterministic heuristic vs. a trained model's own probability).
- **Label generation simplification.** One flood mask per year, `month` assigned via peak-rainfall heuristic. See `scripts/generate_labels_from_sentinel.py`'s docstring for the full reasoning. If you want finer-grained ground truth later, this is the file to extend.
- **"Today" fallback.** IMD data doesn't extend into whatever the real current date is. Live requests without `?date=` get mapped onto 2024's calendar and flagged `scoring_date_is_proxy: true`. Pass `?date=YYYY-MM-DD` explicitly to test against real historical dates instead.
- **SHAP version compatibility.** `shap.TreeExplainer.shap_values()`'s return shape has changed across `shap` versions. `WBModel.predict()` handles both the list-of-arrays and the 3D-array cases — if you hit a shape error here, print `type(shap_values)` and its shape to see which branch you need to adjust.

## Data schema this code expects

Same column-flexibility approach as the earlier projects — see `_find_column` calls in `district_lookup.py`, `clay_lookup.py`, and `risk_algorithm.py`'s R-factor loader. If a lookup silently returns a default value (25% clay, 5000 R-factor), check your actual `.xlsx` column headers against the candidates listed in each file.

## API contract

`GET /api/flood-risk?lat={lat}&lon={lon}&date={optional YYYY-MM-DD}`

```json
{
  "lat": 25.0, "lon": 88.1333, "resolved": true,
  "district": "Malda",
  "scoring_date": "2024-09-15", "scoring_date_is_proxy": true,
  "risk_score": 82.3, "risk_label": "HIGH",
  "contributing_factors": {
    "terrain": {"score": 22.1, "max": 30},
    "hydrological": {"score": 33.0, "max": 35},
    "atmospheric": {"score": 8.2, "max": 15},
    "satellite": {"score": 19.0, "max": 20}
  },
  "satellite_available": true,
  "wb_model": {
    "flood_predicted": true, "flood_probability": 0.812,
    "shap_breakdown_pct": {"terrain": 22.5, "hydrological": 61.3, "context": 16.2},
    "district_code_used": 7
  },
  "raw_inputs": { "...": "..." },
  "warnings": []
}
```

## Status

- [ ] `validate_wb_model.py` run, `validation_report.txt` recall/precision reviewed and acceptable
- [ ] Live request for a known historically-flooded district (Malda, Murshidabad) returns HIGH
- [ ] SHAP breakdown renders without a shape-mismatch error
- [ ] **READY** once all three above are checked
```

## `backend/__init__.py`

```python
# Intentionally empty -- makes `backend` importable as a package.
```

## `backend/app.py`

```python
"""
project-wb-risk-model -- standalone Flask app.

Requires a trained model. If it doesn't exist yet, run in order:
    python scripts/generate_labels_from_sentinel.py
    python scripts/train_wb_model.py
    python scripts/validate_wb_model.py

Run:
    cd project-wb-risk-model
    python backend/app.py
Then open:
    http://localhost:5004
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.historical_model import HistoricalWBModel
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.satellite_lookup import SatelliteLookup
from backend.risk_algorithm import WBModel, compute_risk

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

print("=" * 60)
print("project-wb-risk-model starting up")
print("=" * 60)

if not config.MODEL_PATH.exists():
    raise FileNotFoundError(
        f"{config.MODEL_PATH} not found. Run, in order:\n"
        f"  python scripts/generate_labels_from_sentinel.py\n"
        f"  python scripts/train_wb_model.py"
    )

district_lookup = DistrictLookup()
elevation_lookup = ElevationLookup()
rainfall_lookup = RainfallLookup()
satellite_lookup = SatelliteLookup()
wb_model = WBModel()
historical_wb_model = HistoricalWBModel()
print("=" * 60)
print("project-wb-risk-model ready.")
print("=" * 60)


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-wb-risk-model",
        "model_metadata": wb_model.metadata,
    })


@app.route("/api/flood-risk")
def flood_risk():
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")
    date_raw = request.args.get("date")  # optional YYYY-MM-DD, mainly for testing specific dates

    if lat_raw is None or lon_raw is None:
        return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400

    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400

    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400

    result = compute_risk(
        lat, lon,
        district_lookup=district_lookup,
        elevation_lookup=elevation_lookup,
        rainfall_lookup=rainfall_lookup,
        satellite_lookup=satellite_lookup,
        wb_model=wb_model,
        explicit_date_str=date_raw,
    )
    return jsonify(result)

@app.route("/api/flood-probability-options", methods=["GET"])
def flood_probability_options():
    return jsonify({
        "years": list(range(2019, 2026)),
        "districts": historical_wb_model.get_districts()
    })


@app.route("/api/flood-probability", methods=["GET"])
def flood_probability():

    year_raw = request.args.get("year")
    district = request.args.get("district")

    if not year_raw:
        return jsonify({
            "error": "The 'year' parameter is required."
        }), 400

    if not district:
        return jsonify({
            "error": "The 'district' parameter is required."
        }), 400

    try:
        year = int(year_raw)
    except ValueError:
        return jsonify({
            "error": "Year must be an integer."
        }), 400

    try:
        result = historical_wb_model.predict(
            district=district,
            target_year=year
        )

        return jsonify(result), 200

    except ValueError as exc:
        return jsonify({
            "error": str(exc)
        }), 400

    except Exception as exc:
        print(
            f"[historical_model] prediction error: {exc}"
        )

        return jsonify({
            "error": str(exc)
        }), 500

if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
```

## `backend/config.py`

```python
"""
Configuration for project-wb-risk-model.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_LAKE_PATH = Path(os.getenv("DATA_LAKE_PATH", "../data-lake")).resolve()

# --- data-lake paths (read-only) ---
DEM_TIF = DATA_LAKE_PATH / "terrain" / "merged" / "east_india_dem.tif"
WB_DISTRICTS_SHP = DATA_LAKE_PATH / "boundaries" / "west_bengal_districts.shp"
DFSI_CSV = DATA_LAKE_PATH / "proneness" / "DFSI.csv"
CLAY_XLSX = DATA_LAKE_PATH / "soil_erosivity" / "Pluvial_Flood_Dataset.xlsx"
RFACTOR_XLSX = DATA_LAKE_PATH / "soil_erosivity" / "R-factor Distribution.xlsx"

RAINFALL_ANNUAL_DIR = DATA_LAKE_PATH / "rainfall" / "annual"
RAINFALL_DAILY_2025_DIR = DATA_LAKE_PATH / "rainfall" / "daily_2025"
RAINFALL_ANNUAL_FILENAME_TEMPLATE = "{year}.grd"
RAINFALL_DAILY_2025_FILENAME_TEMPLATE = "rain_ind0.25_25_{mm:02d}_{dd:02d}.grd"

FLOOD_EXTENT_DIR = DATA_LAKE_PATH / "flood_extent"
WB_FLOOD_TIF_TEMPLATE = "WB_flood_{year}.tif"  # used for 2018-2024 (training) and 2025 (live + holdout)

# --- project-local, generated (see file list header for what makes these) ---
GENERATED_DIR = BASE_DIR / "data" / "generated"
ENRICHED_LABELS_CSV = GENERATED_DIR / "wb_flood_labels_2018_2024_enriched.csv"

MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "model_wb_districts_v2.pkl"
MODEL_METADATA_PATH = MODELS_DIR / "model_wb_districts_v2_metadata.json"
ENCODERS_PATH = MODELS_DIR / "label_encoders_wb.pkl"

REPORTS_DIR = BASE_DIR / "reports"
VALIDATION_REPORT_PATH = REPORTS_DIR / "validation_report.txt"
BACKTEST_RESULTS_PATH = REPORTS_DIR / "backtest_results.csv"
FEATURE_IMPORTANCE_PNG = REPORTS_DIR / "feature_importance_wb.png"

# --- IMD grid format -- see project-rainfall-history/README.md for validation notes ---
GRID_LAT_START = 6.5
GRID_LON_START = 66.5
GRID_RESOLUTION = 0.25
GRID_NLAT = 129
GRID_NLON = 135
MISSING_VALUE = -999.0
GRID_DTYPE = "<f4"  # flip to '<f4' if values look wrong

MONSOON_MONTHS = [6, 7, 8, 9, 10]
TRAINING_YEARS = [2018, 2019, 2020, 2021, 2022, 2023, 2024]
HOLDOUT_YEAR = 2025

# --- ML feature schema -- fixed contract, do not reorder without retraining ---
FEATURE_COLUMNS = [
    "district_enc", "year", "month", "elevation", "dfsi_score",
    "rain_lag_t1", "rain_lag_t3", "rain_lag_t7",
    "rain_sum_3d", "rain_sum_7d", "rain_sum_14d",
]

SHAP_BUCKET_MAP = {
    "terrain": ["elevation", "dfsi_score"],
    "hydrological": ["rain_lag_t1", "rain_lag_t3", "rain_lag_t7", "rain_sum_3d", "rain_sum_7d", "rain_sum_14d"],
    "context": ["district_enc", "year", "month"],
}

# --- Sentinel-1 label generation ---
FLOOD_PIXEL_THRESHOLD = 0.02   # >=2% of a district's pixels flagged flooded -> "flooded that year"
FLOOD_PIXEL_VALUE = 1          # value in WB_flood_*.tif marking a flooded pixel

# --- Heuristic score component maxima ---
TERRAIN_MAX_WITH_SAT = 30
HYDRO_MAX_WITH_SAT = 35
ATM_MAX_WITH_SAT = 15
SAT_MAX = 20

TERRAIN_MAX_NO_SAT = 40
HYDRO_MAX_NO_SAT = 40
ATM_MAX_NO_SAT = 20

TERRAIN_ELEVATION_FRAC = 0.5
TERRAIN_CLAY_FRAC = 0.25
TERRAIN_RFACTOR_FRAC = 0.25

ELEVATION_SCORE_CUTOFF_M = 100.0
CLAY_SCORE_CUTOFF_PCT = 60.0
CLAY_DEFAULT_PCT = 25.0
RFACTOR_MIN = 2000.0
RFACTOR_MAX = 9000.0
RFACTOR_DEFAULT = 5000.0

HYDRO_SATURATION_MM = 200.0

ATM_PRESSURE_LOW_HPA = 990.0
ATM_PRESSURE_HIGH_HPA = 1013.0

SAT_BASE_POINTS = 15.0
SAT_WINDOW_SIZE_PX = 100

RISK_LABEL_HIGH = 70
RISK_LABEL_MODERATE = 40

# --- Live scoring "today" fallback ---
# IMD grids only run through 2024 (annual) / Oct 2025 (daily). A live
# request with no explicit ?date= maps today's month/day onto this year
# instead, and the response flags scoring_date_is_proxy=true.
FALLBACK_PROXY_YEAR = 2024

# --- External API (Atmospheric Trigger only) ---
OWM_API_KEY = os.getenv("OWM_API_KEY", "")
OWM_URL = "https://api.openweathermap.org/data/2.5/weather"

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5004))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
```

## `backend/historical_model.py`

```python
"""
historical_model.py

Chronological West Bengal flood prediction.

For a requested target year Y:

    Training data = all labelled rows from years < Y

    Prediction = selected district + target year

The existing training dataset contains five monsoon-month rows
(June-October) for each district-year.

The final user-facing year-level probability is:

    max(June probability,
        July probability,
        August probability,
        September probability,
        October probability)

This removes month from the final user-facing decision while
retaining the original model's feature structure.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup


class HistoricalWBModel:
    """
    Chronological year-specific WB flood prediction service.

    Models are trained lazily and cached in memory.

    Example:
        service.predict("Murshidabad", 2022)
    """

    MIN_YEAR = 2019
    MAX_YEAR = 2025
    MONSOON_MONTHS = [6, 7, 8, 9, 10]

    def __init__(self):
        print("=" * 60)
        print("Initializing Historical WB Model")
        print("=" * 60)

        if not config.ENRICHED_LABELS_CSV.exists():
            raise FileNotFoundError(
                f"Training dataset not found:\n"
                f"{config.ENRICHED_LABELS_CSV}\n\n"
                f"Run:\n"
                f"python scripts/generate_labels_from_sentinel.py"
            )

        # -------------------------------------------------------------
        # Load original labelled dataset
        # -------------------------------------------------------------

        self.df = pd.read_csv(
            config.ENRICHED_LABELS_CSV
        )

        self.df["year"] = (
            self.df["year"].astype(int)
        )

        self.df["month"] = (
            self.df["month"].astype(int)
        )

        self.df["flood"] = (
            self.df["flood"].astype(int)
        )

        # -------------------------------------------------------------
        # District lookup / encoding
        # -------------------------------------------------------------

        self.district_lookup = DistrictLookup()

        self.district_names = (
            self.district_lookup.all_district_names()
        )

        # The model requires district_enc, while the CSV stores
        # the human-readable district name.
        self.district_to_code = {
            district: index
            for index, district
            in enumerate(self.district_names)
        }

        self.code_to_district = {
            index: district
            for district, index
            in self.district_to_code.items()
        }

        self.centroids = (
            self.district_lookup
            .all_district_centroids()
        )

        # -------------------------------------------------------------
        # Supporting data services
        # -------------------------------------------------------------

        self.rainfall_lookup = RainfallLookup()
        self.elevation_lookup = ElevationLookup()

        # -------------------------------------------------------------
        # Target-year model cache
        #
        # Example:
        #
        # self.model_cache[2022]
        #
        # represents a model trained ONLY on 2018-2021.
        # -------------------------------------------------------------

        self.model_cache = {}

        print(
            f"Training rows available: {len(self.df)}"
        )

        print(
            f"Districts available: "
            f"{len(self.district_names)}"
        )

        print(
            f"Supported prediction years: "
            f"{self.MIN_YEAR}-{self.MAX_YEAR}"
        )

        print("=" * 60)
        print("Historical WB Model ready.")
        print("=" * 60)

    # -----------------------------------------------------------------
    # District encoding
    # -----------------------------------------------------------------

    def _add_district_encoding(
        self,
        dataframe: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Add the district_enc feature required by the ML model.

        The original CSV contains:

            district

        but config.FEATURE_COLUMNS requires:

            district_enc
        """

        dataframe = dataframe.copy()

        dataframe["district_enc"] = (
            dataframe["district"]
            .map(self.district_to_code)
        )

        if dataframe["district_enc"].isna().any():
            missing = (
                dataframe.loc[
                    dataframe["district_enc"].isna(),
                    "district"
                ]
                .unique()
                .tolist()
            )

            raise ValueError(
                "Districts in the dataset were not found "
                f"in the district encoder: {missing}"
            )

        dataframe["district_enc"] = (
            dataframe["district_enc"].astype(int)
        )

        return dataframe

    # -----------------------------------------------------------------
    # Model training
    # -----------------------------------------------------------------

    def _train_for_year(
        self,
        target_year: int,
    ):
        """
        Train a model using ONLY years before target_year.

        Example:

            target_year = 2022

            training years =
                2018
                2019
                2020
                2021
        """

        if target_year in self.model_cache:
            return self.model_cache[target_year]

        # -------------------------------------------------------------
        # IMPORTANT:
        # Only use rows from years before the requested year.
        # -------------------------------------------------------------

        training_df = self.df[
            self.df["year"] < target_year
        ].copy()

        if training_df.empty:
            raise ValueError(
                f"No historical training data exists "
                f"before {target_year}."
            )

        # -------------------------------------------------------------
        # Add district encoding
        # -------------------------------------------------------------

        training_df = self._add_district_encoding(
            training_df
        )

        # -------------------------------------------------------------
        # Build model features
        # -------------------------------------------------------------

        missing_features = [
            column
            for column in config.FEATURE_COLUMNS
            if column not in training_df.columns
        ]

        if missing_features:
            raise ValueError(
                "Training dataset is missing required "
                f"model features: {missing_features}"
            )

        X_train = training_df[
            config.FEATURE_COLUMNS
        ].copy()

        y_train = training_df[
            "flood"
        ].astype(int)

        # -------------------------------------------------------------
        # Logging
        # -------------------------------------------------------------

        print(
            f"[historical_model] "
            f"training target year={target_year}"
        )

        print(
            f"[historical_model] "
            f"training period="
            f"{training_df['year'].min()}-"
            f"{training_df['year'].max()}"
        )

        print(
            f"[historical_model] "
            f"training rows={len(training_df)}"
        )

        print(
            f"[historical_model] "
            f"positive rows={int(y_train.sum())}"
        )

        # -------------------------------------------------------------
        # Train chronological model
        # -------------------------------------------------------------

        model = RandomForestClassifier(
            n_estimators=300,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        )

        model.fit(
            X_train,
            y_train,
        )

        # -------------------------------------------------------------
        # Cache model
        # -------------------------------------------------------------

        self.model_cache[target_year] = {
            "model": model,

            "training_start": int(
                training_df["year"].min()
            ),

            "training_end": int(
                training_df["year"].max()
            ),

            "training_rows": int(
                len(training_df)
            ),

            "training_positive_rows": int(
                y_train.sum()
            ),
        }

        return self.model_cache[target_year]

    # -----------------------------------------------------------------
    # Historical target features: 2019-2024
    # -----------------------------------------------------------------

    def _get_historical_target_rows(
        self,
        district: str,
        year: int,
    ) -> pd.DataFrame:
        """
        Get the five existing feature rows for a historical
        target year from the original generated dataset.

        Flood labels are deliberately NOT used for prediction.

        The district name is converted into district_enc because
        district_enc is required by the trained model.
        """

        rows = self.df[
            (self.df["district"] == district)
            & (self.df["year"] == year)
            & (
                self.df["month"].isin(
                    self.MONSOON_MONTHS
                )
            )
        ].copy()

        if len(rows) != 5:
            raise ValueError(
                f"Expected 5 monsoon rows for "
                f"{district} {year}, found {len(rows)}."
            )

        # -------------------------------------------------------------
        # Add district encoding
        # -------------------------------------------------------------

        rows = self._add_district_encoding(
            rows
        )

        return rows

    # -----------------------------------------------------------------
    # 2025 target features
    # -----------------------------------------------------------------

    @staticmethod
    def _monthly_total_2025(
        rainfall_lookup,
        lat: float,
        lon: float,
        month: int,
    ) -> float:
        """
        Calculate the 2025 rainfall total for the first
        28 days of a monsoon month.

        This matches the existing 2025 holdout construction.
        """

        total = 0.0

        for day in range(1, 29):

            value, _source = (
                rainfall_lookup.get_daily_value(
                    lat,
                    lon,
                    date(
                        2025,
                        month,
                        day,
                    ),
                )
            )

            total += (
                value
                if value is not None
                else 0.0
            )

        return float(total)

    # -----------------------------------------------------------------

    def _get_2025_target_rows(
        self,
        district: str,
    ) -> pd.DataFrame:
        """
        Build the five 2025 prediction rows.

        2025 does not exist in the original training CSV,
        so these rows are generated from the available
        2025 rainfall data.
        """

        if district not in self.centroids:
            raise ValueError(
                f"No centroid available for "
                f"district '{district}'."
            )

        lat, lon = self.centroids[district]

        district_code = (
            self.district_to_code.get(
                district
            )
        )

        if district_code is None:
            raise ValueError(
                f"District '{district}' is not "
                f"available in the district encoder."
            )

        dfsi_score = (
            self.district_lookup.get_dfsi(
                district
            )
            or 0.0
        )

        elevation, _source = (
            self.elevation_lookup.get_elevation(
                lat,
                lon,
            )
        )

        if elevation is None:
            elevation = 0.0

        # -------------------------------------------------------------
        # Calculate rainfall totals for June-October
        # -------------------------------------------------------------

        monthly_totals = {
            month: self._monthly_total_2025(
                self.rainfall_lookup,
                lat,
                lon,
                month,
            )
            for month
            in self.MONSOON_MONTHS
        }

        peak_month = max(
            monthly_totals,
            key=monthly_totals.get,
        )

        rows = []

        for month in self.MONSOON_MONTHS:

            end_date = date(
                2025,
                month,
                28,
            )

            rain_features, _warnings = (
                self.rainfall_lookup
                .get_lag_and_sum_features(
                    lat,
                    lon,
                    end_date,
                )
            )

            rows.append(
                {
                    "district": district,

                    "district_enc": district_code,

                    "year": 2025,

                    "month": month,

                    "elevation": float(
                        elevation
                    ),

                    "dfsi_score": float(
                        dfsi_score
                    ),

                    **rain_features,

                    "_peak_month": peak_month,

                    "_monthly_rainfall": (
                        monthly_totals[month]
                    ),
                }
            )

        return pd.DataFrame(rows)

    # -----------------------------------------------------------------
    # Main prediction
    # -----------------------------------------------------------------

    def predict(
        self,
        district: str,
        target_year: int,
    ) -> dict:
        """
        Predict flood probability for a district-year.

        The model is trained exclusively on years
        before target_year.

        Final probability =
            maximum probability across June-October.
        """

        target_year = int(target_year)

        # -------------------------------------------------------------
        # Validate target year
        # -------------------------------------------------------------

        if target_year < self.MIN_YEAR:
            raise ValueError(
                f"{target_year} cannot be predicted. "
                f"The first prediction year is "
                f"{self.MIN_YEAR}, because at least one "
                f"previous training year is required."
            )

        if target_year > self.MAX_YEAR:
            raise ValueError(
                f"{target_year} is outside the supported "
                f"range {self.MIN_YEAR}-{self.MAX_YEAR}."
            )

        # -------------------------------------------------------------
        # Validate district
        # -------------------------------------------------------------

        if district not in self.district_to_code:
            raise ValueError(
                f"Unknown West Bengal district: "
                f"{district}"
            )

        # -------------------------------------------------------------
        # Train ONLY on previous years
        # -------------------------------------------------------------

        model_info = self._train_for_year(
            target_year
        )

        model = model_info["model"]

        # -------------------------------------------------------------
        # Build target-year feature rows
        # -------------------------------------------------------------

        if target_year <= 2024:

            target_df = (
                self._get_historical_target_rows(
                    district,
                    target_year,
                )
            )

        else:

            target_df = (
                self._get_2025_target_rows(
                    district,
                )
            )

        # -------------------------------------------------------------
        # Verify all required target features exist
        # -------------------------------------------------------------

        missing_features = [
            column
            for column in config.FEATURE_COLUMNS
            if column not in target_df.columns
        ]

        if missing_features:
            raise ValueError(
                "Target data is missing required "
                f"model features: {missing_features}"
            )

        # -------------------------------------------------------------
        # Select features in EXACT model order
        # -------------------------------------------------------------

        X_target = target_df[
            config.FEATURE_COLUMNS
        ].copy()

        # -------------------------------------------------------------
        # Generate probabilities
        # -------------------------------------------------------------

        probabilities = (
            model.predict_proba(
                X_target
            )[:, 1]
        )

        predictions = (
            probabilities >= 0.15
        ).astype(int)

        target_df = target_df.copy()

        target_df[
            "flood_probability"
        ] = probabilities

        target_df[
            "flood_prediction"
        ] = predictions

        # -------------------------------------------------------------
        # Final year-level probability
        #
        # Month is NOT used as the final decision.
        #
        # We take the maximum probability across:
        #
        # June
        # July
        # August
        # September
        # October
        # -------------------------------------------------------------

        max_index = int(
            np.argmax(probabilities)
        )

        max_probability = float(
            probabilities[max_index]
        )

        max_month = int(
            target_df.iloc[
                max_index
            ]["month"]
        )

        flood_predicted = (
            max_probability >= 0.15
        )

        # -------------------------------------------------------------
        # Monthly results
        # -------------------------------------------------------------

        monthly_results = []

        for _, row in target_df.iterrows():

            monthly_results.append(
                {
                    "month": int(
                        row["month"]
                    ),

                    "probability": round(
                        float(
                            row[
                                "flood_probability"
                            ]
                        ),
                        4,
                    ),

                    "probability_percent": round(
                        float(
                            row[
                                "flood_probability"
                            ]
                        )
                        * 100.0,
                        2,
                    ),

                    "predicted": bool(
                        row[
                            "flood_prediction"
                        ]
                    ),
                }
            )

        # -------------------------------------------------------------
        # Final API response
        # -------------------------------------------------------------

        return {
            "district": district,

            "year": target_year,

            "flood_probability": round(
                max_probability,
                4,
            ),

            "flood_probability_percent": round(
                max_probability * 100.0,
                2,
            ),

            "flood_predicted": bool(
                flood_predicted
            ),

            "status": (
                "FLOOD PREDICTED"
                if flood_predicted
                else "NO FLOOD PREDICTED"
            ),

            "maximum_probability_month": (
                max_month
            ),

            "training_period": (
                f"{model_info['training_start']}"
                f"-"
                f"{model_info['training_end']}"
            ),

            "training_rows": (
                model_info["training_rows"]
            ),

            "training_positive_rows": (
                model_info[
                    "training_positive_rows"
                ]
            ),

            "monthly_probabilities": (
                monthly_results
            ),

            "method": (
                "Chronological training: "
                "only years before the selected "
                "year are used for training; the "
                "final year-level probability is "
                "the maximum June-October "
                "probability."
            ),
        }

    # -----------------------------------------------------------------
    # District list for UI
    # -----------------------------------------------------------------

    def get_districts(self) -> list[str]:
        """
        Return all available West Bengal districts.
        """

        return list(
            self.district_names
        )
```

## `backend/risk_algorithm.py`

```python
"""
risk_algorithm.py

Computes the 4-component (or 3-component fallback) heuristic risk score,
AND runs the trained WB RandomForest model + real SHAP breakdown for the
WB Prediction Card. See the module-level design note at the top of this
document for why these are two deliberately separate signals.
"""

import json
from datetime import date, datetime

import joblib
import numpy as np
import pandas as pd
import requests
import shap

from backend import config

_rfactor_df = None
_rfactor_district_col = None
_rfactor_col = None


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


def _get_rfactor(district: str) -> float:
    """Lazy-loaded on first call -- matches the original architecture note
    that R-factor Distribution.xlsx loads lazily rather than at startup."""
    global _rfactor_df, _rfactor_district_col, _rfactor_col
    if _rfactor_df is None:
        print(f"[risk_algorithm] lazy-loading: {config.RFACTOR_XLSX}")
        _rfactor_df = pd.read_excel(config.RFACTOR_XLSX)
        _rfactor_df.columns = [str(c).strip() for c in _rfactor_df.columns]
        _rfactor_district_col = _find_column(_rfactor_df, ["District", "district", "District_Name"])
        _rfactor_col = _find_column(_rfactor_df, ["R_Factor", "R-Factor", "RFactor", "R_factor"])

    if _rfactor_district_col is None or _rfactor_col is None or district is None:
        return config.RFACTOR_DEFAULT

    match = _rfactor_df[
        _rfactor_df[_rfactor_district_col].astype(str).str.strip().str.lower() == district.strip().lower()
    ]
    if match.empty:
        return config.RFACTOR_DEFAULT
    try:
        return float(match.iloc[0][_rfactor_col])
    except (TypeError, ValueError):
        return config.RFACTOR_DEFAULT


def _clay_lookup_get(district):
    # Imported lazily to avoid a circular import at module load time.
    from backend.utils.clay_lookup import get_clay_percent
    return get_clay_percent(district)


def _get_pressure_hpa(lat: float, lon: float):
    """Returns (pressure_hpa: float|None, source: str)."""
    if not config.OWM_API_KEY:
        return None, "no_key"
    try:
        resp = requests.get(
            config.OWM_URL,
            params={"lat": lat, "lon": lon, "appid": config.OWM_API_KEY},
            timeout=5,
        )
        if resp.status_code != 200:
            return None, "api_failed"
        data = resp.json()
        pressure = data.get("main", {}).get("pressure")
        return (float(pressure), "api") if pressure is not None else (None, "api_failed")
    except requests.RequestException:
        return None, "api_failed"


def _elevation_score(elevation_m, terrain_max):
    if elevation_m is None:
        elevation_m = config.ELEVATION_SCORE_CUTOFF_M
    frac = max(0.0, min(1.0, 1.0 - (elevation_m / config.ELEVATION_SCORE_CUTOFF_M)))
    return frac * (terrain_max * config.TERRAIN_ELEVATION_FRAC)


def _clay_score(clay_pct, terrain_max):
    frac = max(0.0, min(1.0, clay_pct / config.CLAY_SCORE_CUTOFF_PCT))
    return frac * (terrain_max * config.TERRAIN_CLAY_FRAC)


def _rfactor_score(rfactor, terrain_max):
    frac = max(0.0, min(1.0, (rfactor - config.RFACTOR_MIN) / (config.RFACTOR_MAX - config.RFACTOR_MIN)))
    return frac * (terrain_max * config.TERRAIN_RFACTOR_FRAC)


def _hydro_score(rain_sum_7d, hydro_max):
    frac = max(0.0, min(1.0, rain_sum_7d / config.HYDRO_SATURATION_MM))
    return frac * hydro_max


def _atmospheric_score(pressure_hpa, atm_max):
    if pressure_hpa is None:
        return atm_max * 0.3  # unknown pressure -> assume moderate risk, not zero
    frac = max(0.0, min(1.0,
        (config.ATM_PRESSURE_HIGH_HPA - pressure_hpa) / (config.ATM_PRESSURE_HIGH_HPA - config.ATM_PRESSURE_LOW_HPA)
    ))
    return frac * atm_max


def _risk_label(score):
    if score >= config.RISK_LABEL_HIGH:
        return "HIGH"
    if score >= config.RISK_LABEL_MODERATE:
        return "MODERATE"
    return "LOW"


def _resolve_scoring_date(explicit_date_str):
    if explicit_date_str:
        try:
            return datetime.strptime(explicit_date_str, "%Y-%m-%d").date(), False
        except ValueError:
            pass

    today = date.today()
    if today.year in config.TRAINING_YEARS or today.year == config.HOLDOUT_YEAR:
        return today, False

    proxy_date = date(config.FALLBACK_PROXY_YEAR, today.month, min(today.day, 28))
    return proxy_date, True


class WBModel:
    """Loads the trained RandomForest + builds the SHAP explainer once at
    startup. Requires models/model_wb_districts_v2.pkl (from
    scripts/train_wb_model.py) to already exist."""

    def __init__(self):
        print(f"[risk_algorithm] loading model: {config.MODEL_PATH}")
        self.model = joblib.load(config.MODEL_PATH)
        self.encoders = joblib.load(config.ENCODERS_PATH)
        with open(config.MODEL_METADATA_PATH) as f:
            self.metadata = json.load(f)
        print("[risk_algorithm] building SHAP TreeExplainer ...")
        self.explainer = shap.TreeExplainer(self.model)
        print("[risk_algorithm] WB model ready.")

    def district_code(self, district: str):
        return self.encoders["district_to_code"].get(district)

    def predict(self, feature_row: dict):
        X = pd.DataFrame([feature_row], columns=config.FEATURE_COLUMNS)

        flood_probability = float(self.model.predict_proba(X)[0][1])
        flood_predicted = bool(self.model.predict(X)[0])

        shap_values = self.explainer.shap_values(X)
        # SHAP's return shape varies by version -- handle the common cases.
        if isinstance(shap_values, list):
            sv = shap_values[1][0]           # older API: [class0_array, class1_array]
        else:
            arr = np.array(shap_values)
            if arr.ndim == 3:
                sv = arr[0, :, 1]             # newer API: (samples, features, classes)
            else:
                sv = arr[0]

        bucket_totals = {bucket: 0.0 for bucket in config.SHAP_BUCKET_MAP}
        for i, feature_name in enumerate(config.FEATURE_COLUMNS):
            for bucket, members in config.SHAP_BUCKET_MAP.items():
                if feature_name in members:
                    bucket_totals[bucket] += abs(float(sv[i]))
                    break

        total = sum(bucket_totals.values())
        shap_breakdown = {
            bucket: round((val / total) * 100, 1) if total > 0 else 0.0
            for bucket, val in bucket_totals.items()
        }

        return {
            "flood_predicted": flood_predicted,
            "flood_probability": round(flood_probability, 3),
            "shap_breakdown_pct": shap_breakdown,
        }


def compute_risk(lat, lon, district_lookup, elevation_lookup, rainfall_lookup, satellite_lookup,
                  wb_model: WBModel, explicit_date_str=None):
    scoring_date, is_proxy_date = _resolve_scoring_date(explicit_date_str)

    district = district_lookup.resolve(lat, lon)
    if district is None:
        return {
            "lat": lat, "lon": lon, "resolved": False,
            "message": "Coordinate does not fall within any West Bengal district polygon. "
                       "This project only covers West Bengal -- use project-panindia-risk-model elsewhere.",
        }

    dfsi_score = district_lookup.get_dfsi(district)
    elevation_m, elevation_source = elevation_lookup.get_elevation(lat, lon)
    clay_pct = _clay_lookup_get(district)
    rfactor = _get_rfactor(district)
    pressure_hpa, pressure_source = _get_pressure_hpa(lat, lon)

    rain_features, rain_warnings = rainfall_lookup.get_lag_and_sum_features(lat, lon, scoring_date)

    sat_result = satellite_lookup.get_flood_status(lat, lon)
    satellite_available = sat_result is not None

    if satellite_available:
        terrain_max, hydro_max, atm_max = config.TERRAIN_MAX_WITH_SAT, config.HYDRO_MAX_WITH_SAT, config.ATM_MAX_WITH_SAT
    else:
        terrain_max, hydro_max, atm_max = config.TERRAIN_MAX_NO_SAT, config.HYDRO_MAX_NO_SAT, config.ATM_MAX_NO_SAT

    terrain_score = round(
        _elevation_score(elevation_m, terrain_max) +
        _clay_score(clay_pct, terrain_max) +
        _rfactor_score(rfactor, terrain_max), 1
    )
    hydro_score = round(_hydro_score(rain_features["rain_sum_7d"], hydro_max), 1)
    atm_score = round(_atmospheric_score(pressure_hpa, atm_max), 1)

    components = {
        "terrain": {"score": terrain_score, "max": terrain_max},
        "hydrological": {"score": hydro_score, "max": hydro_max},
        "atmospheric": {"score": atm_score, "max": atm_max},
    }

    risk_score = terrain_score + hydro_score + atm_score
    if satellite_available:
        components["satellite"] = {"score": sat_result["satellite_score"], "max": config.SAT_MAX}
        risk_score += sat_result["satellite_score"]

    risk_score = round(min(100.0, risk_score), 1)

    district_code = wb_model.district_code(district)
    if district_code is not None:
        feature_row = {
            "district_enc": district_code,
            "year": scoring_date.year,
            "month": scoring_date.month,
            "elevation": elevation_m if elevation_m is not None else 0.0,
            "dfsi_score": dfsi_score if dfsi_score is not None else 0.0,
            **rain_features,
        }
        wb_result = wb_model.predict(feature_row)
        wb_result["district_code_used"] = district_code
    else:
        wb_result = {"error": f"District '{district}' has no encoder entry (wasn't in the training set)."}

    return {
        "lat": lat, "lon": lon, "resolved": True,
        "district": district,
        "scoring_date": scoring_date.isoformat(),
        "scoring_date_is_proxy": is_proxy_date,
        "risk_score": risk_score,
        "risk_label": _risk_label(risk_score),
        "contributing_factors": components,
        "satellite_available": satellite_available,
        "wb_model": wb_result,
        "raw_inputs": {
            "elevation_m": elevation_m,
            "elevation_source": elevation_source,
            "clay_pct": clay_pct,
            "r_factor": rfactor,
            "dfsi_score": dfsi_score,
            "pressure_hpa": pressure_hpa,
            "pressure_source": pressure_source,
            **rain_features,
        },
        "warnings": rain_warnings,
    }
```

## `backend/satellite_lookup.py`

```python
"""
satellite_lookup.py

Reads the Copernicus GFM WB_flood_2025.tif flood mask for the live
Satellite Flood Extent Score component. `read_year_tif()` is also
imported directly by the training/validation scripts to read the
2018-2024 (and 2025-holdout) masks for label generation.
"""

import rasterio
from rasterio.windows import Window

from backend import config


def read_year_tif(year: int):
    """Opens WB_flood_{year}.tif. Use as a context manager (`with`) or
    call .close() when done -- callers own the lifecycle."""
    filepath = config.FLOOD_EXTENT_DIR / config.WB_FLOOD_TIF_TEMPLATE.format(year=year)
    if not filepath.exists():
        raise FileNotFoundError(f"Missing flood extent file: {filepath}")
    return rasterio.open(filepath)


class SatelliteLookup:
    """Live-inference lookup against the 2025 flood mask ONLY. For
    training-time label generation across 2018-2024, use read_year_tif()
    directly (see scripts/generate_labels_from_sentinel.py)."""

    def __init__(self):
        print("[satellite_lookup] opening WB_flood_2025.tif")
        self.dataset = read_year_tif(2025)
        self.bounds = self.dataset.bounds

    def get_flood_status(self, lat: float, lon: float, window_size: int = None):
        if window_size is None:
            window_size = config.SAT_WINDOW_SIZE_PX

        if not (self.bounds.left <= lon <= self.bounds.right and self.bounds.bottom <= lat <= self.bounds.top):
            return None  # outside satellite coverage -- caller falls back to 3-component score

        row, col = self.dataset.index(lon, lat)

        point_val = next(self.dataset.sample([(lon, lat)]))[0]
        is_flood_pixel = (point_val == config.FLOOD_PIXEL_VALUE)

        half = window_size // 2
        window = Window(col - half, row - half, window_size, window_size)
        arr = self.dataset.read(1, window=window, boundless=True, fill_value=0)
        flooded_ratio = float((arr == config.FLOOD_PIXEL_VALUE).sum()) / arr.size if arr.size > 0 else 0.0

        base_points = config.SAT_BASE_POINTS if is_flood_pixel else 0.0
        extra_points = flooded_ratio * (config.SAT_MAX - config.SAT_BASE_POINTS)
        score = min(config.SAT_MAX, base_points + extra_points)

        return {
            "is_flood_pixel": bool(is_flood_pixel),
            "window_flooded_pct": round(flooded_ratio * 100, 1),
            "satellite_score": round(score, 1),
        }
```

## `backend/utils/__init__.py`

```python
# Intentionally empty -- makes `backend.utils` importable as a package.
```

## `backend/utils/clay_lookup.py`

```python
"""
clay_lookup.py
Offline soil clay % lookup from Pluvial_Flood_Dataset.xlsx. Falls back to
CLAY_DEFAULT_PCT if the district isn't found or the file's columns don't
match what's expected here -- soft dependency, not a hard failure point.
"""

import pandas as pd
from backend import config

_df = None
_district_col = None
_clay_col = None
_warned = False


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


def _load():
    global _df, _district_col, _clay_col
    if _df is None:
        print(f"[clay_lookup] loading: {config.CLAY_XLSX}")
        _df = pd.read_excel(config.CLAY_XLSX)
        _df.columns = [str(c).strip() for c in _df.columns]
        _district_col = _find_column(_df, ["District", "district", "District_Name"])
        _clay_col = _find_column(_df, ["Clay_Percent", "Clay_%", "Clay", "clay_pct"])


def get_clay_percent(district: str) -> float:
    global _warned
    _load()

    if _district_col is None or _clay_col is None or district is None:
        if not _warned:
            print(f"[clay_lookup] WARNING: could not find expected columns in "
                  f"{config.CLAY_XLSX.name} (found: {list(_df.columns) if _df is not None else '?'}). "
                  f"Falling back to CLAY_DEFAULT_PCT={config.CLAY_DEFAULT_PCT} for all requests.")
            _warned = True
        return config.CLAY_DEFAULT_PCT

    match = _df[_df[_district_col].astype(str).str.strip().str.lower() == district.strip().lower()]
    if match.empty:
        return config.CLAY_DEFAULT_PCT
    try:
        return float(match.iloc[0][_clay_col])
    except (TypeError, ValueError):
        return config.CLAY_DEFAULT_PCT
```

## `backend/utils/district_lookup.py`

```python
"""
district_lookup.py

WB-only point-in-polygon district resolution + DFSI join.

Also exposes district centroids and the full district name list,
used by train_wb_model.py to build the district encoder.
"""

import re

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from backend import config


SHP_DISTRICT_COLUMN_CANDIDATES = [
    "district",
    "District",
    "DISTRICT",
    "NAME_2",
    "District_Name",
]

# Actual DFSI.csv structure:
#
#   Unnamed: 0  -> district name
#   State_Name  -> state
#   DFSI        -> DFSI score
#
DFSI_DISTRICT_COLUMN_CANDIDATES = [
    "District",
    "district",
    "District_Name",
    "Unnamed: 0",
]

DFSI_SCORE_COLUMN_CANDIDATES = [
    "DFSI",
    "DFSI_Score",
    "dfsi_score",
    "Severity_Index",
]


def _find_column(df, candidates):
    """Find a dataframe column using case-insensitive matching."""

    lower_map = {
        str(c).strip().lower(): c
        for c in df.columns
    }

    for candidate in candidates:
        key = candidate.strip().lower()

        if key in lower_map:
            return lower_map[key]

    return None


def _normalize_district_name(name):
    """
    Normalize district names for matching between the WB shapefile
    and DFSI.csv.

    Handles known naming differences in the DFSI source.
    """

    if name is None:
        return ""

    name = str(name).strip().lower()

    # Remove trailing '*' used in some DFSI district names.
    name = name.replace("*", "")

    # Normalize whitespace before alias lookup.
    name = re.sub(r"\s+", " ", name).strip()

    # Known West Bengal DFSI naming differences.
    aliases = {
        "darjeeling": "darjiling",
        "malda": "maldah",
        "north 24 parganas": "north twenty four pargan",
        "south 24 parganas": "south twenty four pargan",
        "paschim medinipur": "medinipur west",
        "purulia": "puruliya",
    }

    if name in aliases:
        name = aliases[name]

    # Normalize punctuation/formatting.
    name = name.replace("&", " and ")
    name = name.replace("-", " ")
    name = name.replace("_", " ")

    name = re.sub(r"\s+", " ", name).strip()

    # Remove spaces for final comparison.
    return name.replace(" ", "")


class DistrictLookup:
    def __init__(self):
        print(
            f"[district_lookup] loading WB shapefile: "
            f"{config.WB_DISTRICTS_SHP}"
        )

        self.gdf = gpd.read_file(
            config.WB_DISTRICTS_SHP
        )

        if (
            self.gdf.crs is not None
            and self.gdf.crs.to_epsg() != 4326
        ):
            self.gdf = self.gdf.to_crs(
                epsg=4326
            )

        self.district_col = _find_column(
            self.gdf,
            SHP_DISTRICT_COLUMN_CANDIDATES,
        )

        if self.district_col is None:
            raise ValueError(
                f"Could not find a district-name column in "
                f"{config.WB_DISTRICTS_SHP}. "
                f"Available columns: {list(self.gdf.columns)}."
            )

        print(
            f"[district_lookup] loading DFSI.csv: "
            f"{config.DFSI_CSV}"
        )

        self.dfsi_df = pd.read_csv(
            config.DFSI_CSV
        )

        self.dfsi_df.columns = [
            str(c).strip()
            for c in self.dfsi_df.columns
        ]

        self.dfsi_district_col = _find_column(
            self.dfsi_df,
            DFSI_DISTRICT_COLUMN_CANDIDATES,
        )

        self.dfsi_score_col = _find_column(
            self.dfsi_df,
            DFSI_SCORE_COLUMN_CANDIDATES,
        )

        if self.dfsi_district_col is None:
            raise ValueError(
                "Could not find the district-name column "
                "in DFSI.csv. "
                f"Available columns: {list(self.dfsi_df.columns)}"
            )

        if self.dfsi_score_col is None:
            raise ValueError(
                "Could not find the DFSI score column "
                "in DFSI.csv. "
                f"Available columns: {list(self.dfsi_df.columns)}"
            )

        # -----------------------------------------------------
        # Build normalized DFSI lookup table once.
        # -----------------------------------------------------
        self.dfsi_df["_normalized_district"] = (
            self.dfsi_df[
                self.dfsi_district_col
            ]
            .astype(str)
            .map(_normalize_district_name)
        )

        print(
            f"[district_lookup] DFSI district column: "
            f"{self.dfsi_district_col}"
        )

        print(
            f"[district_lookup] DFSI score column: "
            f"{self.dfsi_score_col}"
        )

        # -----------------------------------------------------
        # Diagnostic: verify every WB district has a DFSI match.
        # -----------------------------------------------------
        print(
            "[district_lookup] checking WB district -> "
            "DFSI matches ..."
        )

        for district in sorted(
            self.gdf[
                self.district_col
            ]
            .astype(str)
            .unique()
        ):
            normalized = _normalize_district_name(
                district
            )

            match = self.dfsi_df[
                self.dfsi_df[
                    "_normalized_district"
                ] == normalized
            ]

            if match.empty:
                print(
                    f"[district_lookup] WARNING: "
                    f"no DFSI match for '{district}'"
                )
            else:
                try:
                    value = float(
                        match.iloc[0][
                            self.dfsi_score_col
                        ]
                    )

                    print(
                        f"[district_lookup] "
                        f"{district} -> "
                        f"DFSI {value:.6f}"
                    )

                except (TypeError, ValueError):
                    print(
                        f"[district_lookup] WARNING: "
                        f"invalid DFSI value for "
                        f"'{district}'"
                    )

        print(
            f"[district_lookup] ready -- "
            f"{len(self.gdf)} WB district polygons loaded."
        )

    def resolve(self, lat: float, lon: float):
        """Resolve latitude/longitude to a WB district."""

        point = Point(
            lon,
            lat
        )

        matches = self.gdf[
            self.gdf.contains(point)
        ]

        if matches.empty:
            return None

        return str(
            matches.iloc[0][
                self.district_col
            ]
        )

    def get_dfsi(self, district: str):
        """Return DFSI score for a district."""

        if (
            self.dfsi_district_col is None
            or self.dfsi_score_col is None
            or district is None
        ):
            return None

        normalized_district = (
            _normalize_district_name(
                district
            )
        )

        match = self.dfsi_df[
            self.dfsi_df[
                "_normalized_district"
            ] == normalized_district
        ]

        if match.empty:
            return None

        try:
            value = float(
                match.iloc[0][
                    self.dfsi_score_col
                ]
            )

            if pd.isna(value):
                return None

            return value

        except (TypeError, ValueError):
            return None

    def all_district_centroids(self):
        """Return district centroids as {district: (lat, lon)}."""

        centroids = {}

        for _, row in self.gdf.iterrows():
            name = str(
                row[self.district_col]
            )

            centroid = row.geometry.centroid

            centroids[name] = (
                centroid.y,
                centroid.x,
            )

        return centroids

    def all_district_names(self):
        """Return sorted list of all WB district names."""

        return sorted(
            self.gdf[
                self.district_col
            ]
            .astype(str)
            .unique()
            .tolist()
        )
```

## `backend/utils/elevation_lookup.py`

```python
"""
elevation_lookup.py

Point-sampling reader for the merged NASA SRTM DEM. Uses rasterio's
.sample() so the 292MB raster is never fully loaded into memory -- only
the requested pixel is read from disk per call.
"""

import rasterio
from backend import config


class ElevationLookup:
    def __init__(self):
        print(f"[elevation_lookup] opening DEM: {config.DEM_TIF}")
        self.dataset = rasterio.open(config.DEM_TIF)
        self.bounds = self.dataset.bounds
        self.nodata = self.dataset.nodata
        print(f"[elevation_lookup] ready -- coverage lat {self.bounds.bottom:.2f}-{self.bounds.top:.2f}, "
              f"lon {self.bounds.left:.2f}-{self.bounds.right:.2f}")

    def get_elevation(self, lat: float, lon: float):
        """Returns (elevation_m: float|None, source: str)."""
        if not (self.bounds.left <= lon <= self.bounds.right and self.bounds.bottom <= lat <= self.bounds.top):
            return None, "out_of_dem_coverage"

        value = next(self.dataset.sample([(lon, lat)]))[0]

        if self.nodata is not None and value == self.nodata:
            return None, "nodata"
        if value < -400:  # sanity guard against garbage reads
            return None, "nodata"

        return float(value), "dem"
```

## `backend/utils/flood_label.py`

```python
"""
flood_label.py

Canonical flood-label calculation for the WB flood model.

The flood fraction is calculated as:

    flood_pixels inside district
    --------------------------------
    valid raster pixels inside district

This avoids using the cropped bounding-box size as the denominator.

The implementation uses:
- rasterio.mask.mask()
- crop=True
- filled=False
- all_touched=False

`filled=False` is important because pixels outside the district polygon
are kept masked rather than being filled with 0 and included in the
denominator.
"""

from __future__ import annotations

from typing import Any, Dict

from rasterio.mask import mask as rio_mask

from backend import config


def district_flood_stats(
    tif_dataset: Any,
    geometry: Any,
) -> Dict[str, float | int]:
    """
    Calculate flood coverage for a single district polygon.

    Parameters
    ----------
    tif_dataset:
        An opened rasterio dataset containing the binary flood raster.

    geometry:
        District polygon geometry in the same CRS as the raster.

    Returns
    -------
    dict
        Contains:
        - flood_pixels
        - valid_pixels
        - flood_fraction
        - flood_percent

    Notes
    -----
    Only pixels inside the district polygon are included in the
    denominator.

    `all_touched=False` means raster pixels are included when their
    center falls inside the polygon. This matches the existing
    center-pixel diagnostic methodology and minimizes unintended
    changes to the current pipeline.
    """

    try:
        out_image, _ = rio_mask(
            tif_dataset,
            [geometry],
            crop=True,
            filled=False,
            all_touched=False,
        )
    except ValueError:
        # Geometry does not overlap the raster.
        return {
            "flood_pixels": 0,
            "valid_pixels": 0,
            "flood_fraction": 0.0,
            "flood_percent": 0.0,
        }

    band = out_image[0]

    # `band` is a masked array because filled=False.
    valid_mask = ~band.mask

    valid_pixels = int(valid_mask.sum())

    if valid_pixels == 0:
        return {
            "flood_pixels": 0,
            "valid_pixels": 0,
            "flood_fraction": 0.0,
            "flood_percent": 0.0,
        }

    flood_pixels = int(
        ((band.data == config.FLOOD_PIXEL_VALUE) & valid_mask).sum()
    )

    flood_fraction = float(flood_pixels) / float(valid_pixels)

    return {
        "flood_pixels": flood_pixels,
        "valid_pixels": valid_pixels,
        "flood_fraction": flood_fraction,
        "flood_percent": flood_fraction * 100.0,
    }


def district_flood_fraction(
    tif_dataset: Any,
    geometry: Any,
) -> float:
    """
    Return the flood fraction for a district.

    This is the simple production-facing helper.
    """

    stats = district_flood_stats(
        tif_dataset,
        geometry,
    )

    return float(stats["flood_fraction"])


def district_is_flooded(
    tif_dataset: Any,
    geometry: Any,
    threshold: float | None = None,
) -> bool:
    """
    Determine whether a district crosses the configured flood threshold.

    Parameters
    ----------
    tif_dataset:
        Opened flood raster.

    geometry:
        District polygon.

    threshold:
        Flood fraction threshold. If omitted, uses
        config.FLOOD_PIXEL_THRESHOLD.
    """

    if threshold is None:
        threshold = config.FLOOD_PIXEL_THRESHOLD

    flood_fraction = district_flood_fraction(
        tif_dataset,
        geometry,
    )

    return flood_fraction >= threshold
```

## `backend/utils/rainfall_lookup.py`

```python
"""
rainfall_lookup.py

Point-value + lag/sum feature computation from IMD 0.25-degree gridded
rainfall. Reads the full-year 2018-2024 annual files AND the individual
daily 2025 files. Same binary format as project-rainfall-history -- run
that project's cross_validate_rainfall.py first if you haven't already
confirmed GRID_DTYPE is correct for your files.
"""

import calendar
from datetime import date, timedelta

import numpy as np

from backend import config


def _is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_year(year):
    return 366 if _is_leap(year) else 365


def _latlon_to_index(lat, lon):
    lat_idx = int(round((lat - config.GRID_LAT_START) / config.GRID_RESOLUTION))
    lon_idx = int(round((lon - config.GRID_LON_START) / config.GRID_RESOLUTION))
    lat_idx = max(0, min(config.GRID_NLAT - 1, lat_idx))
    lon_idx = max(0, min(config.GRID_NLON - 1, lon_idx))
    return lat_idx, lon_idx


class RainfallLookup:
    def __init__(self):
        self._annual_cache = {}
        self._daily_2025_cache = {}
        print("[rainfall_lookup] preloading annual grids 2018-2024 ...")
        for year in config.TRAINING_YEARS:
            self._annual_cache[year] = self._read_annual_year(year)
        print("[rainfall_lookup] ready.")

    def _read_annual_year(self, year):
        filepath = config.RAINFALL_ANNUAL_DIR / config.RAINFALL_ANNUAL_FILENAME_TEMPLATE.format(year=year)
        if not filepath.exists():
            raise FileNotFoundError(f"Missing annual rainfall file: {filepath}")
        n_days = _days_in_year(year)
        expected = n_days * config.GRID_NLAT * config.GRID_NLON
        raw = np.fromfile(filepath, dtype=config.GRID_DTYPE, count=expected)
        if raw.size != expected:
            raise ValueError(f"{filepath.name}: expected {expected} values, got {raw.size}.")
        return raw.reshape(n_days, config.GRID_NLAT, config.GRID_NLON)

    def _read_daily_2025(self, month, day):
        key = (month, day)
        if key not in self._daily_2025_cache:
            filepath = config.RAINFALL_DAILY_2025_DIR / config.RAINFALL_DAILY_2025_FILENAME_TEMPLATE.format(mm=month, dd=day)
            if not filepath.exists():
                self._daily_2025_cache[key] = None
            else:
                expected = config.GRID_NLAT * config.GRID_NLON
                raw = np.fromfile(filepath, dtype=config.GRID_DTYPE, count=expected)
                if raw.size != expected:
                    raise ValueError(f"{filepath.name}: expected {expected} values, got {raw.size}.")
                self._daily_2025_cache[key] = raw.reshape(config.GRID_NLAT, config.GRID_NLON)
        return self._daily_2025_cache[key]

    def get_daily_value(self, lat: float, lon: float, d: date):
        """Returns (mm: float|None, source: str) for a single calendar date."""
        lat_idx, lon_idx = _latlon_to_index(lat, lon)

        if d.year in self._annual_cache:
            grid = self._annual_cache[d.year]
            day_idx = d.timetuple().tm_yday - 1
            value = grid[day_idx, lat_idx, lon_idx]
            if value <= config.MISSING_VALUE + 1.0:
                return None, "missing"
            return float(value), "imd_annual"

        if d.year == 2025:
            daily_grid = self._read_daily_2025(d.month, d.day)
            if daily_grid is None:
                return None, "missing_daily_file"
            value = daily_grid[lat_idx, lon_idx]
            if value <= config.MISSING_VALUE + 1.0:
                return None, "missing"
            return float(value), "imd_daily_2025"

        return None, "year_not_covered"

    def get_lag_and_sum_features(self, lat: float, lon: float, end_date: date):
        """
        rain_lag_t1/t3/t7  -- single-day value exactly N days before end_date
        rain_sum_3d/7d/14d -- cumulative sum over the N days ending on (and
                               including) end_date
        Returns (features: dict, warnings: list[str]).
        """
        warnings_set = set()

        def day_value(d):
            val, source = self.get_daily_value(lat, lon, d)
            if val is None:
                warnings_set.add(f"{d.isoformat()}: {source}")
                return 0.0
            return val

        lag_t1 = day_value(end_date - timedelta(days=1))
        lag_t3 = day_value(end_date - timedelta(days=3))
        lag_t7 = day_value(end_date - timedelta(days=7))

        sum_3d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 3))
        sum_7d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 7))
        sum_14d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 14))

        features = {
            "rain_lag_t1": round(lag_t1, 2),
            "rain_lag_t3": round(lag_t3, 2),
            "rain_lag_t7": round(lag_t7, 2),
            "rain_sum_3d": round(sum_3d, 2),
            "rain_sum_7d": round(sum_7d, 2),
            "rain_sum_14d": round(sum_14d, 2),
        }
        return features, sorted(warnings_set)

    def get_monthly_total(self, lat: float, lon: float, year: int, month: int):
        """Used by generate_labels_from_sentinel.py to find each district-year's
        peak-rainfall monsoon month. Annual-file years only."""
        if year not in self._annual_cache:
            return 0.0
        grid = self._annual_cache[year]
        lat_idx, lon_idx = _latlon_to_index(lat, lon)

        n_days_in_month = calendar.monthrange(year, month)[1]
        total = 0.0
        for day in range(1, n_days_in_month + 1):
            d = date(year, month, day)
            day_idx = d.timetuple().tm_yday - 1
            value = grid[day_idx, lat_idx, lon_idx]
            if value > config.MISSING_VALUE + 1.0:
                total += value
        return round(total, 2)
```

## `frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">

<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>WB Flood Risk Model</title>

  <style>
    :root {
      --bg: #f5f7fa;
      --card-bg: #ffffff;
      --border: #dfe3ea;
      --text: #1c2430;
      --text-muted: #667085;
      --blue: #2563eb;
      --green: #1a9c5d;
      --amber: #c98a1a;
      --red: #c0392b;
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 24px 16px 60px;
    }

    .wrap {
      max-width: 680px;
      margin: 0 auto;
    }

    h1 {
      font-size: 22px;
      margin-bottom: 4px;
    }

    .subtitle {
      color: var(--text-muted);
      font-size: 14px;
      margin-bottom: 20px;
    }

    /* =========================================================
     TABS
     ========================================================= */

    .tabs {
      display: flex;
      gap: 4px;
      background: #e9edf3;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 4px;
      margin-bottom: 20px;
    }

    .tab-button {
      flex: 1;
      background: transparent;
      color: var(--text-muted);
      border: none;
      padding: 10px 14px;
      border-radius: 6px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }

    .tab-button:hover {
      color: var(--text);
    }

    .tab-button.active {
      background: white;
      color: var(--blue);
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    }

    .tab-content {
      display: none;
    }

    .tab-content.active {
      display: block;
    }

    /* =========================================================
     EXISTING STYLES
     ========================================================= */

    .card {
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 20px;
      margin-bottom: 16px;
    }

    label {
      display: block;
      font-size: 13px;
      font-weight: 600;
      margin-bottom: 6px;
    }

    .row {
      display: flex;
      gap: 12px;
      margin-bottom: 14px;
    }

    .row>div {
      flex: 1;
    }

    input,
    select {
      width: 100%;
      padding: 10px 12px;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-size: 14px;
      background: white;
      color: var(--text);
    }

    button {
      background: var(--blue);
      color: white;
      border: none;
      padding: 11px 18px;
      border-radius: 6px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      width: 100%;
    }

    button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    .score-row {
      display: flex;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 6px;
    }

    .score-num {
      font-size: 40px;
      font-weight: 700;
    }

    .badge {
      display: inline-block;
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 700;
      color: white;
    }

    .badge-HIGH {
      background: var(--red);
    }

    .badge-MODERATE {
      background: var(--amber);
    }

    .badge-LOW {
      background: var(--green);
    }

    .bar-label {
      display: flex;
      justify-content: space-between;
      font-size: 12px;
      color: var(--text-muted);
      margin-bottom: 3px;
    }

    .bar-track {
      background: #eef1f5;
      border-radius: 5px;
      height: 10px;
      margin-bottom: 12px;
      overflow: hidden;
    }

    .bar-fill {
      height: 100%;
      border-radius: 5px;
    }

    .section-title {
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-muted);
      margin: 4px 0 10px;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }

    th,
    td {
      text-align: left;
      padding: 6px;
      border-bottom: 1px solid var(--border);
    }

    th {
      color: var(--text-muted);
      font-weight: 600;
    }

    .error-box {
      background: #fdecea;
      border: 1px solid #f3c1bb;
      color: var(--red);
      padding: 12px 14px;
      border-radius: 8px;
      font-size: 14px;
    }

    .warn-box {
      background: #fff8e6;
      border: 1px solid #f0d9a0;
      color: #8a6a1a;
      padding: 10px 12px;
      border-radius: 8px;
      font-size: 12px;
      margin-top: 10px;
    }

    .status-dot {
      display: inline-block;
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--green);
      margin-right: 6px;
    }

    .status-dot.down {
      background: var(--red);
    }

    #serverStatus {
      font-size: 12px;
      color: var(--text-muted);
      margin-bottom: 20px;
    }

    details {
      margin-top: 8px;
    }

    summary {
      cursor: pointer;
      font-size: 13px;
      color: var(--blue);
    }

    pre {
      font-size: 11px;
      background: #f5f7fa;
      padding: 10px;
      border-radius: 6px;
      overflow-x: auto;
    }

    .note {
      font-size: 12px;
      color: var(--text-muted);
      margin-top: 10px;
    }

    /* =========================================================
     BACKTEST STYLES
     ========================================================= */

    .backtest-result {
      text-align: center;
      padding: 8px 0 4px;
    }

    .backtest-probability {
      font-size: 44px;
      font-weight: 700;
      margin: 4px 0;
    }

    .backtest-status {
      display: inline-block;
      margin-top: 8px;
      padding: 6px 12px;
      border-radius: 6px;
      font-size: 13px;
      font-weight: 700;
    }

    .backtest-status.safe {
      background: #e8f7ef;
      color: var(--green);
    }

    .backtest-status.danger {
      background: #fdecea;
      color: var(--red);
    }

    .probability-bar {
      width: 100%;
      height: 12px;
      background: #eef1f5;
      border-radius: 6px;
      overflow: hidden;
      margin: 14px 0 4px;
    }

    .probability-fill {
      height: 100%;
      background: var(--blue);
      border-radius: 6px;
      transition: width 0.3s ease;
    }

    .backtest-info {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-top: 18px;
    }

    .info-box {
      background: #f8fafc;
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 10px;
    }

    .info-label {
      font-size: 11px;
      color: var(--text-muted);
      margin-bottom: 4px;
    }

    .info-value {
      font-size: 14px;
      font-weight: 600;
    }

    .month-name {
      font-weight: 600;
    }

    .backtest-note {
      font-size: 12px;
      color: var(--text-muted);
      line-height: 1.5;
      margin-top: 14px;
    }

    @media (max-width: 520px) {
      .row {
        flex-direction: column;
        gap: 10px;
      }

      .backtest-info {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>

<body>

  <div class="wrap">

    <h1>West Bengal Flood Risk Model</h1>

    <div class="subtitle">
      Heuristic 4-component score + RandomForest classifier with real SHAP explainability.
    </div>

    <!-- =========================================================
       SERVER STATUS
       ========================================================= -->

    <div id="serverStatus">
      <span class="status-dot" id="statusDot"></span>
      <span id="statusText">Checking server…</span>
    </div>

    <!-- =========================================================
       TABS
       ========================================================= -->

    <div class="tabs">

      <button class="tab-button active" id="riskTabButton" onclick="switchTab('risk')">
        Flood Risk
      </button>

      <button class="tab-button" id="backtestTabButton" onclick="switchTab('backtest')">
        Backtest
      </button>

    </div>


    <!-- =========================================================
       TAB 1 — EXISTING FLOOD RISK FEATURE
       ========================================================= -->

    <div id="riskTab" class="tab-content active">

      <div class="card">

        <div class="row">

          <div>
            <label>Latitude</label>
            <input type="number" id="lat" step="0.0001" value="25.0000">
          </div>

          <div>
            <label>Longitude</label>
            <input type="number" id="lon" step="0.0001" value="88.1333">
          </div>

          <div>
            <label>Date (Optional)</label>
            <input type="date" id="date">
          </div>

        </div>

        <button id="checkBtn">
          Check Flood Risk
        </button>

        <div class="note">
          Default coordinates are near Malda, West Bengal.
        </div>

      </div>

      <div id="results"></div>

    </div>


    <!-- =========================================================
       TAB 2 — BACKTEST
       ========================================================= -->

    <div id="backtestTab" class="tab-content">

      <div class="card">

        <div class="section-title">
          Historical Flood Prediction
        </div>

        <div class="note" style="margin-top:0; margin-bottom:16px;">
          Select a year and district. The model is trained only on
          years before the selected year.
        </div>

        <div class="row">

          <div>
            <label for="backtestYear">
              Year
            </label>

            <select id="backtestYear">
              <option value="">
                Loading years…
              </option>
            </select>
          </div>

          <div>
            <label for="backtestDistrict">
              District
            </label>

            <select id="backtestDistrict">
              <option value="">
                Loading districts…
              </option>
            </select>
          </div>

        </div>

        <button id="backtestBtn" disabled>
          Check Flood Probability
        </button>

        <div class="note">
          Final yearly probability is the maximum probability
          across June–October.
        </div>

      </div>

      <div id="backtestResults"></div>

    </div>

  </div>


  <script>

    /* =========================================================
       COMMON API CONFIGURATION
       ========================================================= */

    const API_BASE = "";


    /* =========================================================
       EXISTING FLOOD RISK ELEMENTS
       ========================================================= */

    const latInput =
      document.getElementById("lat");

    const lonInput =
      document.getElementById("lon");

    const dateInput =
      document.getElementById("date");

    const checkBtn =
      document.getElementById("checkBtn");

    const resultsEl =
      document.getElementById("results");

    const statusDot =
      document.getElementById("statusDot");

    const statusText =
      document.getElementById("statusText");


    /* =========================================================
       BACKTEST ELEMENTS
       ========================================================= */

    const backtestYear =
      document.getElementById("backtestYear");

    const backtestDistrict =
      document.getElementById("backtestDistrict");

    const backtestBtn =
      document.getElementById("backtestBtn");

    const backtestResults =
      document.getElementById("backtestResults");


    /* =========================================================
       TAB SWITCHING
       ========================================================= */

    function switchTab(tabName) {

      const riskTab =
        document.getElementById("riskTab");

      const backtestTab =
        document.getElementById("backtestTab");

      const riskTabButton =
        document.getElementById("riskTabButton");

      const backtestTabButton =
        document.getElementById("backtestTabButton");


      if (tabName === "risk") {

        riskTab.classList.add("active");
        backtestTab.classList.remove("active");

        riskTabButton.classList.add("active");
        backtestTabButton.classList.remove("active");

      } else {

        riskTab.classList.remove("active");
        backtestTab.classList.add("active");

        riskTabButton.classList.remove("active");
        backtestTabButton.classList.add("active");

      }

    }


    /* =========================================================
       EXISTING HEALTH CHECK
       ========================================================= */

    async function checkHealth() {

      try {

        const res =
          await fetch(
            `${API_BASE}/api/health`
          );

        if (!res.ok) {
          throw new Error();
        }

        statusDot.classList.remove("down");

        statusText.textContent =
          "Server online";

      } catch {

        statusDot.classList.add("down");

        statusText.textContent =
          "Server unreachable — is backend/app.py running?";

      }

    }


    /* =========================================================
       EXISTING FACTOR BAR
       ========================================================= */

    function factorBar(
      name,
      comp,
      color
    ) {

      const pct =
        comp.max > 0
          ? (comp.score / comp.max) * 100
          : 0;

      return `
      <div class="bar-label">
        <span>${name}</span>
        <span>${comp.score} / ${comp.max}</span>
      </div>

      <div class="bar-track">
        <div
          class="bar-fill"
          style="width:${pct}%;background:${color};"
        ></div>
      </div>
    `;

    }


    /* =========================================================
       EXISTING SHAP BAR
       ========================================================= */

    function shapBar(
      name,
      pct,
      color
    ) {

      return `
      <div class="bar-label">
        <span>${name}</span>
        <span>${pct}%</span>
      </div>

      <div class="bar-track">
        <div
          class="bar-fill"
          style="width:${pct}%;background:${color};"
        ></div>
      </div>
    `;

    }


    /* =========================================================
       EXISTING FLOOD RISK RESULT RENDERING
       ========================================================= */

    function renderResult(data) {

      if (!data.resolved) {

        resultsEl.innerHTML = `
        <div class="card">
          <div class="error-box">
            ${data.message}
          </div>
        </div>
      `;

        return;
      }


      const cf =
        data.contributing_factors;


      const factorsHtml = `

      ${factorBar(
        "Terrain Proneness",
        cf.terrain,
        "#8b5cf6"
      )}

      ${factorBar(
        "Hydrological Load",
        cf.hydrological,
        "#2563eb"
      )}

      ${factorBar(
        "Atmospheric Trigger",
        cf.atmospheric,
        "#0891b2"
      )}

      ${cf.satellite
          ? factorBar(
            "Satellite Flood Extent",
            cf.satellite,
            "#dc2626"
          )
          : ""
        }

    `;


      let wbHtml;


      if (data.wb_model.error) {

        wbHtml = `
        <div class="error-box">
          ${data.wb_model.error}
        </div>
      `;

      } else {

        const shap =
          data.wb_model.shap_breakdown_pct;

        wbHtml = `

        <div class="bar-label">
          <span>Flood Predicted</span>
          <span>
            ${data.wb_model.flood_predicted
            ? "YES"
            : "NO"
          }
          </span>
        </div>

        <div class="bar-label">
          <span>Flood Probability</span>
          <span>
            ${(
            data.wb_model.flood_probability
            * 100
          ).toFixed(1)
          }%
          </span>
        </div>

        <div
          class="section-title"
          style="margin-top:14px;"
        >
          What drives the ML model's classification (SHAP)
        </div>

        ${shapBar(
            "Terrain",
            shap.terrain,
            "#8b5cf6"
          )}

        ${shapBar(
            "Hydrological",
            shap.hydrological,
            "#2563eb"
          )}

        ${shapBar(
            "Context (district/year/month)",
            shap.context,
            "#94a3b8"
          )}

      `;

      }


      const warnBlock =
        data.warnings.length > 0
          ? `
          <div class="warn-box">
            Rainfall data gaps:
            ${data.warnings.join("; ")}
          </div>
        `
          : "";


      const proxyNote =
        data.scoring_date_is_proxy
          ? `
          <div class="warn-box">
            Using ${data.scoring_date} as a data proxy —
            no real rainfall grid exists for today's actual
            date yet.
          </div>
        `
          : "";


      resultsEl.innerHTML = `

      <div class="card">

        <div class="score-row">

          <div class="score-num">
            ${data.risk_score}
          </div>

          <span
            class="badge badge-${data.risk_label}"
          >
            ${data.risk_label}
          </span>

        </div>

        <div class="note">
          ${data.district}, West Bengal ·
          scored against ${data.scoring_date}
        </div>

        ${proxyNote}

        <div
          class="section-title"
          style="margin-top:16px;"
        >
          Contributing Factors
          (explains the score above exactly)
        </div>

        ${factorsHtml}

      </div>


      <div class="card">

        <div class="section-title">
          WB RandomForest Model — Separate Signal
        </div>

        <div
          class="note"
          style="margin-bottom:10px;"
        >
          This is the trained ML model's own prediction,
          shown alongside the heuristic score above —
          not the same number, and not claiming to explain it.
        </div>

        ${wbHtml}

      </div>


      <div class="card">

        <details>

          <summary>
            View raw input values
          </summary>

          <pre>
${JSON.stringify(
        data.raw_inputs,
        null,
        2
      )}
          </pre>

        </details>

        ${warnBlock}

      </div>

    `;

    }


    /* =========================================================
       EXISTING FLOOD RISK REQUEST
       ========================================================= */

    async function runCheck() {

      const lat =
        parseFloat(
          latInput.value
        );

      const lon =
        parseFloat(
          lonInput.value
        );

      const dateVal = dateInput.value;

      if (
        Number.isNaN(lat)
        ||
        Number.isNaN(lon)
      ) {

        resultsEl.innerHTML = `
        <div class="card">
          <div class="error-box">
            Enter valid numeric latitude
            and longitude.
          </div>
        </div>
      `;

        return;

      }


      checkBtn.disabled = true;

      checkBtn.textContent =
        "Checking…";


      resultsEl.innerHTML = `
      <div class="card">
        Loading…
      </div>
    `;


      try {

        let url = `${API_BASE}/api/flood-risk?lat=${lat}&lon=${lon}`;
        if (dateVal) {
          url += `&date=${encodeURIComponent(dateVal)}`;
        }

        const res =
          await fetch(url);


        const data =
          await res.json();


        if (!res.ok) {

          resultsEl.innerHTML = `
          <div class="card">
            <div class="error-box">
              ${data.error
            ||
            "Request failed."
            }
            </div>
          </div>
        `;

        } else {

          renderResult(data);

        }

      } catch {

        resultsEl.innerHTML = `
        <div class="card">
          <div class="error-box">
            Could not reach the server.
            Is backend/app.py running on port 5004?
          </div>
        </div>
      `;

      } finally {

        checkBtn.disabled = false;

        checkBtn.textContent =
          "Check Flood Risk";

      }

    }


    /* =========================================================
       BACKTEST — LOAD YEAR/DISTRICT OPTIONS
       ========================================================= */

    async function loadBacktestOptions() {

      try {

        const res =
          await fetch(
            `${API_BASE}/api/flood-probability-options`
          );


        const data =
          await res.json();


        if (!res.ok) {
          throw new Error(
            data.error ||
            "Could not load options."
          );
        }


        /* -------------------------------------------------------
           YEARS
           ------------------------------------------------------- */

        backtestYear.innerHTML = "";

        data.years.forEach(
          (year) => {

            const option =
              document.createElement(
                "option"
              );

            option.value = year;

            option.textContent = year;

            backtestYear.appendChild(
              option
            );

          }
        );


        /* -------------------------------------------------------
           DISTRICTS
           ------------------------------------------------------- */

        backtestDistrict.innerHTML = "";

        data.districts.forEach(
          (district) => {

            const option =
              document.createElement(
                "option"
              );

            option.value = district;

            option.textContent = district;

            backtestDistrict.appendChild(
              option
            );

          }
        );


        /* -------------------------------------------------------
           Enable button
           ------------------------------------------------------- */

        backtestBtn.disabled =
          data.years.length === 0
          ||
          data.districts.length === 0;


      } catch (error) {

        backtestYear.innerHTML = `
        <option value="">
          Unable to load years
        </option>
      `;

        backtestDistrict.innerHTML = `
        <option value="">
          Unable to load districts
        </option>
      `;

        backtestBtn.disabled = true;

        backtestResults.innerHTML = `
        <div class="card">
          <div class="error-box">
            Could not load Backtest options.
            ${error.message || ""}
          </div>
        </div>
      `;

      }

    }


    /* =========================================================
       BACKTEST — MONTH NAME
       ========================================================= */

    function getMonthName(month) {

      const months = {
        6: "June",
        7: "July",
        8: "August",
        9: "September",
        10: "October"
      };

      return (
        months[month]
        ||
        String(month)
      );

    }


    /* =========================================================
       BACKTEST — RESULT RENDERING
       ========================================================= */

    function renderBacktestResult(
      data
    ) {

      const probability =
        Number(
          data.flood_probability_percent
        );


      const statusClass =
        data.flood_predicted
          ? "danger"
          : "safe";


      const monthlyRows =
        data.monthly_probabilities
          .map(
            (item) => {

              const monthName =
                getMonthName(
                  item.month
                );


              return `
              <tr>

                <td class="month-name">
                  ${monthName}
                </td>

                <td>
                  ${item.probability_percent}%
                </td>

                <td>
                  ${item.predicted
                  ? "YES"
                  : "NO"
                }
                </td>

              </tr>
            `;

            }
          )
          .join("");


      backtestResults.innerHTML = `

      <div class="card">

        <div class="backtest-result">

          <div class="section-title">
            ${data.district} — ${data.year}
          </div>

          <div class="backtest-probability">
            ${probability.toFixed(2)}%
          </div>

          <div>
            Maximum yearly flood probability
          </div>

          <div
            class="probability-bar"
          >
            <div
              class="probability-fill"
              style="width:${Math.min(
        probability,
        100
      )}%"
            ></div>
          </div>

          <div
            class="backtest-status ${statusClass}"
          >
            ${data.status}
          </div>

        </div>


        <div class="backtest-info">

          <div class="info-box">

            <div class="info-label">
              Training Period
            </div>

            <div class="info-value">
              ${data.training_period}
            </div>

          </div>


          <div class="info-box">

            <div class="info-label">
              Highest Probability Month
            </div>

            <div class="info-value">
              ${getMonthName(
        data.maximum_probability_month
      )
        }
            </div>

          </div>


          <div class="info-box">

            <div class="info-label">
              Training Rows
            </div>

            <div class="info-value">
              ${data.training_rows}
            </div>

          </div>


          <div class="info-box">

            <div class="info-label">
              Positive Training Rows
            </div>

            <div class="info-value">
              ${data.training_positive_rows}
            </div>

          </div>

        </div>


        <div
          class="backtest-note"
        >
          The selected year's data is not used for
          training. For ${data.year}, the model uses only
          data from ${data.training_period}. The final
          yearly probability is the maximum probability
          across June–October.
        </div>

      </div>


      <div class="card">

        <div class="section-title">
          June–October Probabilities
        </div>

        <table>

          <thead>

            <tr>
              <th>Month</th>
              <th>Probability</th>
              <th>Predicted</th>
            </tr>

          </thead>

          <tbody>
            ${monthlyRows}
          </tbody>

        </table>

      </div>


      <div class="card">

        <details>

          <summary>
            View prediction details
          </summary>

          <pre>
${JSON.stringify(
          data,
          null,
          2
        )}
          </pre>

        </details>

      </div>

    `;

    }


    /* =========================================================
       BACKTEST — RUN PREDICTION
       ========================================================= */

    async function runBacktest() {

      const year =
        backtestYear.value;

      const district =
        backtestDistrict.value;


      if (!year || !district) {

        backtestResults.innerHTML = `
        <div class="card">
          <div class="error-box">
            Please select both a year and district.
          </div>
        </div>
      `;

        return;

      }


      backtestBtn.disabled = true;

      backtestBtn.textContent =
        "Checking…";


      backtestResults.innerHTML = `
      <div class="card">
        Loading prediction…
      </div>
    `;


      try {

        const url =
          `${API_BASE}/api/flood-probability` +
          `?year=${encodeURIComponent(year)}` +
          `&district=${encodeURIComponent(district)}`;


        const res =
          await fetch(url);


        const data =
          await res.json();


        if (!res.ok) {

          backtestResults.innerHTML = `
          <div class="card">
            <div class="error-box">
              ${data.error
            ||
            "Prediction request failed."
            }
            </div>
          </div>
        `;

        } else {

          renderBacktestResult(
            data
          );

        }

      } catch (error) {

        backtestResults.innerHTML = `
        <div class="card">
          <div class="error-box">
            Could not reach the server.
            Is backend/app.py running on port 5004?
          </div>
        </div>
      `;

      } finally {

        backtestBtn.disabled = false;

        backtestBtn.textContent =
          "Check Flood Probability";

      }

    }


    /* =========================================================
       EVENT LISTENERS
       ========================================================= */

    checkBtn.addEventListener(
      "click",
      runCheck
    );


    backtestBtn.addEventListener(
      "click",
      runBacktest
    );


    /* =========================================================
       INITIALIZATION
       ========================================================= */

    checkHealth();

    loadBacktestOptions();

  </script>

</body>

</html>
```

## `requirements.txt`

```text
Flask==3.0.3
scikit-learn==1.4.2
shap==0.45.1
rasterio==1.3.10
geopandas==0.14.4
shapely==2.0.4
pandas==2.2.2
numpy==1.26.4
requests==2.31.0
python-dotenv==1.0.1
joblib==1.4.2
openpyxl==3.1.2
matplotlib==3.8.4
```

## `scripts/__init__.py`

```python
# Intentionally empty -- makes `scripts` importable as a package
# (validate_wb_model.py imports a helper from generate_labels_from_sentinel.py).
```

## `scripts/backtest_wb.py`

```python
"""
backtest_wb.py

Temporal probability backtest for the WB flood-risk model.

For each target year:
    - train only on years before the target year
    - predict probabilities for the target year
    - inspect whether actual flood cases receive higher
      probabilities than non-flood cases

This is a diagnostic only.
It does NOT modify the saved production model.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from sklearn.ensemble import RandomForestClassifier

from backend import config
from backend.utils.district_lookup import DistrictLookup


def build_district_encoder(district_lookup):
    """Build the same deterministic district encoder as training."""

    district_names = district_lookup.all_district_names()

    return {
        name: i
        for i, name in enumerate(district_names)
    }


def add_features(df, district_to_code):
    """Add district_enc using the training encoder."""

    df = df.copy()

    df["district_enc"] = df["district"].map(
        district_to_code
    )

    if df["district_enc"].isna().any():
        unknown = sorted(
            df.loc[
                df["district_enc"].isna(),
                "district"
            ]
            .astype(str)
            .unique()
            .tolist()
        )

        raise ValueError(
            "Unknown district names found while building "
            f"district_enc: {unknown}"
        )

    return df


def print_probability_diagnostics(
    test_df,
    probabilities,
    test_year,
):
    """Print probability separation diagnostics."""

    diagnostic = test_df[
        [
            "district",
            "year",
            "month",
            "flood",
        ]
    ].copy()

    diagnostic["predicted_probability"] = probabilities

    positives = diagnostic[
        diagnostic["flood"] == 1
    ]

    negatives = diagnostic[
        diagnostic["flood"] == 0
    ]

    print(
        f"\nProbability diagnostics for {test_year}:"
    )

    print(
        f"  Maximum probability overall: "
        f"{diagnostic['predicted_probability'].max():.4f}"
    )

    print(
        f"  Mean probability overall: "
        f"{diagnostic['predicted_probability'].mean():.4f}"
    )

    if not positives.empty:
        print(
            f"  Mean probability for ACTUAL FLOODS: "
            f"{positives['predicted_probability'].mean():.4f}"
        )

        print(
            f"  Maximum probability for ACTUAL FLOODS: "
            f"{positives['predicted_probability'].max():.4f}"
        )

        print(
            f"  Minimum probability for ACTUAL FLOODS: "
            f"{positives['predicted_probability'].min():.4f}"
        )

    if not negatives.empty:
        print(
            f"  Mean probability for NON-FLOODS: "
            f"{negatives['predicted_probability'].mean():.4f}"
        )

        print(
            f"  Maximum probability for NON-FLOODS: "
            f"{negatives['predicted_probability'].max():.4f}"
        )

    print(
        "\n  Actual flood cases:"
    )

    if positives.empty:
        print(
            "    None"
        )
    else:
        print(
            positives[
                [
                    "district",
                    "month",
                    "predicted_probability",
                ]
            ]
            .sort_values(
                "predicted_probability",
                ascending=False,
            )
            .to_string(index=False)
        )

    print(
        "\n  Probability threshold counts:"
    )

    thresholds = [
        0.01,
        0.05,
        0.10,
        0.20,
        0.30,
        0.50,
    ]

    for threshold in thresholds:

        total = int(
            (
                diagnostic["predicted_probability"]
                >= threshold
            ).sum()
        )

        flood_hits = int(
            (
                positives["predicted_probability"]
                >= threshold
            ).sum()
        )

        print(
            f"    >= {threshold:.2f}: "
            f"{total} total rows, "
            f"{flood_hits} actual floods"
        )

    print(
        "\n  Top 10 predicted rows:"
    )

    print(
        diagnostic[
            [
                "district",
                "month",
                "predicted_probability",
                "flood",
            ]
        ]
        .sort_values(
            "predicted_probability",
            ascending=False,
        )
        .head(10)
        .to_string(index=False)
    )

    return {
        "year": test_year,
        "test_rows": len(diagnostic),
        "test_positives": len(positives),
        "mean_positive_probability": (
            positives["predicted_probability"].mean()
            if not positives.empty
            else None
        ),
        "max_positive_probability": (
            positives["predicted_probability"].max()
            if not positives.empty
            else None
        ),
        "mean_negative_probability": (
            negatives["predicted_probability"].mean()
            if not negatives.empty
            else None
        ),
        "max_overall_probability": (
            diagnostic["predicted_probability"].max()
        ),
        "positive_at_005": (
            int(
                (
                    positives["predicted_probability"]
                    >= 0.05
                ).sum()
            )
            if not positives.empty
            else 0
        ),
        "positive_at_010": (
            int(
                (
                    positives["predicted_probability"]
                    >= 0.10
                ).sum()
            )
            if not positives.empty
            else 0
        ),
        "positive_at_020": (
            int(
                (
                    positives["predicted_probability"]
                    >= 0.20
                ).sum()
            )
            if not positives.empty
            else 0
        ),
        "positive_at_030": (
            int(
                (
                    positives["predicted_probability"]
                    >= 0.30
                ).sum()
            )
            if not positives.empty
            else 0
        ),
        "positive_at_050": (
            int(
                (
                    positives["predicted_probability"]
                    >= 0.50
                ).sum()
            )
            if not positives.empty
            else 0
        ),
    }


def main():

    if not config.ENRICHED_LABELS_CSV.exists():
        raise FileNotFoundError(
            f"Training labels not found: "
            f"{config.ENRICHED_LABELS_CSV}"
        )

    print(
        f"Loading labels from "
        f"{config.ENRICHED_LABELS_CSV}"
    )

    df = pd.read_csv(
        config.ENRICHED_LABELS_CSV
    )

    print(
        f"Loaded {len(df)} rows."
    )

    print(
        "Building district encoder ..."
    )

    district_lookup = DistrictLookup()

    district_to_code = build_district_encoder(
        district_lookup
    )

    df = add_features(
        df,
        district_to_code
    )

    print(
        f"District encoder contains "
        f"{len(district_to_code)} districts."
    )

    years = sorted(
        df["year"]
        .astype(int)
        .unique()
        .tolist()
    )

    results = []

    print(
        "\n============================================================"
    )

    print(
        "WB TEMPORAL PROBABILITY BACKTEST"
    )

    print(
        "============================================================"
    )

    for test_year in years[1:]:

        train_years = [
            y
            for y in years
            if y < test_year
        ]

        train_df = df[
            df["year"].isin(train_years)
        ].copy()

        test_df = df[
            df["year"] == test_year
        ].copy()

        if train_df.empty or test_df.empty:
            continue

        X_train = train_df[
            config.FEATURE_COLUMNS
        ]

        y_train = train_df[
            "flood"
        ]

        X_test = test_df[
            config.FEATURE_COLUMNS
        ]

        y_test = test_df[
            "flood"
        ]

        positive_train = int(
            y_train.sum()
        )

        positive_test = int(
            y_test.sum()
        )

        if y_train.nunique() < 2:
            print(
                f"\n{test_year}: SKIPPED -- "
                "training data contains only one class."
            )

            continue

        model = RandomForestClassifier(
            n_estimators=300,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        )

        model.fit(
            X_train,
            y_train
        )

        probabilities = model.predict_proba(
            X_test
        )[:, 1]

        result = print_probability_diagnostics(
            test_df,
            probabilities,
            test_year,
        )

        result["train_rows"] = len(
            train_df
        )

        result["train_positives"] = (
            positive_train
        )

        results.append(
            result
        )

    if not results:
        raise RuntimeError(
            "No years were successfully evaluated."
        )

    results_df = pd.DataFrame(
        results
    )

    print(
        "\n============================================================"
    )

    print(
        "BACKTEST PROBABILITY SUMMARY"
    )

    print(
        "============================================================"
    )

    print(
        results_df[
            [
                "year",
                "train_positives",
                "test_positives",
                "mean_positive_probability",
                "max_positive_probability",
                "mean_negative_probability",
                "max_overall_probability",
                "positive_at_005",
                "positive_at_010",
                "positive_at_020",
                "positive_at_030",
                "positive_at_050",
            ]
        ].to_string(
            index=False
        )
    )

    print(
        "\n============================================================"
    )

    print(
        "INTERPRETATION DATA"
    )

    print(
        "============================================================"
    )

    print(
        "This diagnostic does NOT change the model."
    )

    print(
        "It only measures whether the model assigns "
        "higher probabilities to historical flood cases."
    )


if __name__ == "__main__":
    main()
```

## `scripts/evaluate_2025_thresholds.py`

```python
"""
evaluate_2025_thresholds.py

Evaluate the already-trained WB model on the independent 2025
Sentinel-1/flood-mask holdout using thresholds selected from
historical 2020-2024 analysis.

IMPORTANT:
- Does NOT retrain the model.
- Does NOT modify the model.
- Does NOT use 2025 to select a threshold.
- Uses the exact same 2025 holdout construction as
  validate_wb_model.py.
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent)
)

import joblib
import pandas as pd

from sklearn.metrics import confusion_matrix

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.satellite_lookup import read_year_tif

from scripts.generate_labels_from_sentinel import (
    _district_flood_fraction,
)


# These thresholds were determined BEFORE examining
# the 2025 holdout.
THRESHOLDS = [
    0.01,
    0.05,
    0.06,
    0.10,
    0.50,
]


def _monthly_total_2025(
    rainfall_lookup,
    lat,
    lon,
    month,
):
    """
    Calculate rainfall total for the first 28 days
    of a 2025 monsoon month.
    """

    total = 0.0

    for day in range(1, 29):

        val, _source = (
            rainfall_lookup.get_daily_value(
                lat,
                lon,
                date(
                    2025,
                    month,
                    day,
                ),
            )
        )

        total += val or 0.0

    return total


def build_2025_holdout():

    print(
        "\nLoading WB shapefile + rainfall + elevation ..."
    )

    district_lookup = DistrictLookup()
    rainfall_lookup = RainfallLookup()
    elevation_lookup = ElevationLookup()

    district_names = (
        district_lookup.all_district_names()
    )

    centroids = (
        district_lookup.all_district_centroids()
    )

    encoders = joblib.load(
        config.ENCODERS_PATH
    )

    year = config.HOLDOUT_YEAR

    rows = []

    print(
        f"\nBuilding real {year} holdout labels "
        f"from WB_flood_{year}.tif ..."
    )

    with read_year_tif(year) as tif_dataset:

        for district in district_names:

            district_code = (
                encoders[
                    "district_to_code"
                ].get(district)
            )

            if district_code is None:
                continue

            geom = district_lookup.gdf[
                district_lookup.gdf[
                    district_lookup.district_col
                ] == district
            ].geometry.iloc[0]

            flood_fraction = (
                _district_flood_fraction(
                    tif_dataset,
                    geom,
                )
            )

            flooded_this_year = (
                flood_fraction
                >= config.FLOOD_PIXEL_THRESHOLD
            )

            lat, lon = centroids[district]

            # -------------------------------------------------
            # Determine peak rainfall month
            # -------------------------------------------------

            monthly_totals = {
                month: _monthly_total_2025(
                    rainfall_lookup,
                    lat,
                    lon,
                    month,
                )
                for month in config.MONSOON_MONTHS
            }

            peak_month = max(
                monthly_totals,
                key=monthly_totals.get,
            )

            # -------------------------------------------------
            # Static district features
            # -------------------------------------------------

            dfsi_score = (
                district_lookup.get_dfsi(
                    district
                )
                or 0.0
            )

            elev_m, _ = (
                elevation_lookup.get_elevation(
                    lat,
                    lon,
                )
            )

            # -------------------------------------------------
            # One row per monsoon month
            # -------------------------------------------------

            for month in config.MONSOON_MONTHS:

                last_day = date(
                    year,
                    month,
                    28,
                )

                rain_features, _ = (
                    rainfall_lookup
                    .get_lag_and_sum_features(
                        lat,
                        lon,
                        last_day,
                    )
                )

                true_label = int(
                    flooded_this_year
                    and month == peak_month
                )

                rows.append(
                    {
                        "district": district,
                        "district_enc": district_code,
                        "year": year,
                        "month": month,
                        "elevation": (
                            elev_m
                            if elev_m is not None
                            else 0.0
                        ),
                        "dfsi_score": dfsi_score,
                        **rain_features,
                        "true_label": true_label,
                        "flood_fraction": flood_fraction,
                        "peak_month": peak_month,
                    }
                )

    holdout_df = pd.DataFrame(rows)

    return (
        holdout_df,
        district_lookup,
    )


def calculate_metrics(
    y_true,
    probabilities,
    threshold,
):

    predictions = (
        probabilities >= threshold
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    ).ravel()

    actual_positive = tp + fn

    predicted_positive = tp + fp

    precision = (
        tp / predicted_positive
        if predicted_positive > 0
        else 0.0
    )

    recall = (
        tp / actual_positive
        if actual_positive > 0
        else 0.0
    )

    f1 = (
        2 * precision * recall
        / (precision + recall)
        if precision + recall > 0
        else 0.0
    )

    accuracy = (
        (tp + tn)
        / (tp + tn + fp + fn)
    )

    return {
        "threshold": threshold,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
    }


def main():

    print("=" * 70)
    print(
        "2025 INDEPENDENT HOLDOUT "
        "THRESHOLD COMPARISON"
    )
    print("=" * 70)

    print(
        "\nIMPORTANT:"
        "\n2025 is being evaluated only."
        "\nIt is NOT being used to select a threshold."
        "\nThe holdout is constructed using the same logic "
        "as validate_wb_model.py."
    )

    # ---------------------------------------------------------
    # 1. Load trained model
    # ---------------------------------------------------------

    print(
        "\nLoading trained model ..."
    )

    model = joblib.load(
        config.MODEL_PATH
    )

    print(
        f"Model loaded from:\n"
        f"{config.MODEL_PATH}"
    )

    # ---------------------------------------------------------
    # 2. Build independent 2025 holdout
    # ---------------------------------------------------------

    (
        holdout_df,
        district_lookup,
    ) = build_2025_holdout()

    print()
    print(
        f"2025 rows evaluated: "
        f"{len(holdout_df)}"
    )

    print(
        f"2025 actual positive rows: "
        f"{int(holdout_df['true_label'].sum())}"
    )

    print(
        f"2025 positive rate: "
        f"{holdout_df['true_label'].mean():.4f}"
    )

    # ---------------------------------------------------------
    # 3. Prepare model features
    # ---------------------------------------------------------

    X_holdout = holdout_df[
        config.FEATURE_COLUMNS
    ]

    y_true = (
        holdout_df[
            "true_label"
        ]
        .astype(int)
        .values
    )

    # ---------------------------------------------------------
    # 4. Get probabilities
    # ---------------------------------------------------------

    print(
        "\nGenerating model probabilities ..."
    )

    probabilities = (
        model.predict_proba(
            X_holdout
        )[:, 1]
    )

    holdout_df[
        "predicted_probability"
    ] = probabilities

    # ---------------------------------------------------------
    # 5. Probability diagnostics
    # ---------------------------------------------------------

    print()
    print("=" * 70)
    print(
        "2025 PROBABILITY DISTRIBUTION"
    )
    print("=" * 70)

    print(
        f"Minimum probability : "
        f"{probabilities.min():.4f}"
    )

    print(
        f"Maximum probability : "
        f"{probabilities.max():.4f}"
    )

    print(
        f"Mean probability    : "
        f"{probabilities.mean():.4f}"
    )

    print(
        f"Median probability  : "
        f"{pd.Series(probabilities).median():.4f}"
    )

    for threshold in THRESHOLDS:

        print(
            f"Rows >= {threshold:.2f}: "
            f"{(probabilities >= threshold).sum()}"
        )

    # ---------------------------------------------------------
    # 6. Threshold comparison
    # ---------------------------------------------------------

    results = []

    for threshold in THRESHOLDS:

        metrics = calculate_metrics(
            y_true,
            probabilities,
            threshold,
        )

        results.append(
            metrics
        )

    results_df = pd.DataFrame(
        results
    )

    print()
    print("=" * 70)
    print(
        "2025 THRESHOLD COMPARISON"
    )
    print("=" * 70)

    print(
        results_df.to_string(
            index=False,
            float_format=lambda x:
                f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # 7. Actual positive rows
    # ---------------------------------------------------------

    print()
    print("=" * 70)
    print(
        "2025 ACTUAL POSITIVE ROWS"
    )
    print("=" * 70)

    positive_rows = holdout_df[
        holdout_df[
            "true_label"
        ] == 1
    ].copy()

    if positive_rows.empty:

        print(
            "No positive rows found."
        )

    else:

        columns = [
            "district",
            "month",
            "flood_fraction",
            "peak_month",
            "elevation",
            "dfsi_score",
            "rain_lag_t1",
            "rain_lag_t3",
            "rain_lag_t7",
            "rain_sum_3d",
            "rain_sum_7d",
            "rain_sum_14d",
            "predicted_probability",
            "true_label",
        ]

        print(
            positive_rows[
                columns
            ].to_string(
                index=False,
                float_format=lambda x:
                    f"{x:.4f}",
            )
        )

    # ---------------------------------------------------------
    # 8. Highest probability rows
    # ---------------------------------------------------------

    print()
    print("=" * 70)
    print(
        "TOP 15 2025 PROBABILITY ROWS"
    )
    print("=" * 70)

    top_columns = [
        "district",
        "month",
        "predicted_probability",
        "true_label",
    ]

    print(
        holdout_df
        .sort_values(
            "predicted_probability",
            ascending=False,
        )
        .head(15)[
            top_columns
        ]
        .to_string(
            index=False,
            float_format=lambda x:
                f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # 9. Flagged rows at each threshold
    # ---------------------------------------------------------

    print()
    print("=" * 70)
    print(
        "2025 FLAGGED ROWS BY THRESHOLD"
    )
    print("=" * 70)

    for threshold in THRESHOLDS:

        flagged = holdout_df[
            holdout_df[
                "predicted_probability"
            ] >= threshold
        ].copy()

        print()
        print(
            f"Threshold {threshold:.2f}: "
            f"{len(flagged)} flagged rows"
        )

        if flagged.empty:

            print("  None")
            continue

        display_columns = [
            "district",
            "month",
            "predicted_probability",
            "true_label",
        ]

        print(
            flagged
            .sort_values(
                "predicted_probability",
                ascending=False,
            )[
                display_columns
            ]
            .to_string(
                index=False,
                float_format=lambda x:
                    f"{x:.4f}",
            )
        )

    # ---------------------------------------------------------
    # 10. Save reports
    # ---------------------------------------------------------

    config.REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    results_path = (
        config.REPORTS_DIR
        / "2025_threshold_comparison.csv"
    )

    predictions_path = (
        config.REPORTS_DIR
        / "2025_threshold_predictions.csv"
    )

    results_df.to_csv(
        results_path,
        index=False,
    )

    holdout_df.to_csv(
        predictions_path,
        index=False,
    )

    print()
    print("=" * 70)
    print("FILES WRITTEN")
    print("=" * 70)

    print(
        f"Threshold comparison:\n"
        f"{results_path}"
    )

    print(
        f"\n2025 predictions:\n"
        f"{predictions_path}"
    )

    print()
    print(
        "2025 was used only for independent evaluation."
    )

    print(
        "No threshold was selected from the 2025 results."
    )


if __name__ == "__main__":
    main()
```

## `scripts/evaluate_thresholds_wb.py`

```python
"""
evaluate_thresholds_wb.py

Evaluate different probability thresholds for the WB flood model
using historical temporal backtests.

This script DOES NOT modify the trained model.

It measures how different thresholds affect:
- precision
- recall
- F1
- false positives
- false negatives

The 2025 holdout is NOT used for threshold selection.
"""

import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent)
)

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from backend import config
from backend.utils.district_lookup import DistrictLookup


# Thresholds to evaluate.
THRESHOLDS = [
    0.01,
    0.02,
    0.03,
    0.04,
    0.05,
    0.06,
    0.07,
    0.08,
    0.10,
    0.15,
    0.20,
    0.25,
    0.30,
    0.40,
    0.50,
]


def build_features(df, district_to_code):
    """Build the exact feature matrix expected by the model."""

    result = df.copy()

    result["district_enc"] = (
        result["district"].map(district_to_code)
    )

    return result[config.FEATURE_COLUMNS]


def evaluate_year(
    full_df,
    test_year,
    district_to_code,
):
    """
    Train only on years before test_year and evaluate probabilities
    on test_year.
    """

    train_df = full_df[
        full_df["year"] < test_year
    ].copy()

    test_df = full_df[
        full_df["year"] == test_year
    ].copy()

    if train_df["flood"].nunique() < 2:
        return None

    X_train = build_features(
        train_df,
        district_to_code,
    )

    y_train = train_df["flood"]

    X_test = build_features(
        test_df,
        district_to_code,
    )

    y_test = test_df["flood"]

    model = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(
        X_train,
        y_train,
    )

    probabilities = model.predict_proba(
        X_test
    )[:, 1]

    rows = []

    for threshold in THRESHOLDS:

        predictions = (
            probabilities >= threshold
        ).astype(int)

        accuracy = accuracy_score(
            y_test,
            predictions,
        )

        precision = precision_score(
            y_test,
            predictions,
            zero_division=0,
        )

        recall = recall_score(
            y_test,
            predictions,
            zero_division=0,
        )

        f1 = f1_score(
            y_test,
            predictions,
            zero_division=0,
        )

        tn, fp, fn, tp = confusion_matrix(
            y_test,
            predictions,
            labels=[0, 1],
        ).ravel()

        rows.append(
            {
                "year": test_year,
                "threshold": threshold,
                "accuracy": accuracy,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "true_negatives": tn,
                "false_positives": fp,
                "false_negatives": fn,
                "true_positives": tp,
                "test_positives": int(y_test.sum()),
            }
        )

    return rows


def main():

    print(
        f"Loading labels from "
        f"{config.ENRICHED_LABELS_CSV}"
    )

    df = pd.read_csv(
        config.ENRICHED_LABELS_CSV
    )

    print(
        f"Loaded {len(df)} rows."
    )

    print(
        "Building district encoder ..."
    )

    district_lookup = DistrictLookup()

    district_names = (
        district_lookup.all_district_names()
    )

    district_to_code = {
        name: i
        for i, name in enumerate(
            district_names
        )
    }

    print(
        f"District encoder contains "
        f"{len(district_to_code)} districts."
    )

    all_results = []

    print()
    print("=" * 70)
    print("WB PROBABILITY THRESHOLD EVALUATION")
    print("=" * 70)

    # 2019 cannot be evaluated because 2018 contains
    # only one class.
    for year in range(2019, 2025):

        result = evaluate_year(
            df,
            year,
            district_to_code,
        )

        if result is None:
            print(
                f"\n{year}: SKIPPED -- "
                f"training data contains only one class."
            )
            continue

        all_results.extend(result)

        year_df = pd.DataFrame(
            result
        )

        print()
        print(f"{year}")
        print("-" * 70)

        print(
            year_df[
                [
                    "threshold",
                    "precision",
                    "recall",
                    "f1",
                    "false_positives",
                    "false_negatives",
                    "true_positives",
                ]
            ].to_string(
                index=False,
                float_format=lambda x: f"{x:.3f}",
            )
        )

    results_df = pd.DataFrame(
        all_results
    )

    print()
    print("=" * 70)
    print("AGGREGATED THRESHOLD SUMMARY")
    print("=" * 70)

    summary_rows = []

    evaluated_years = (
        results_df["year"]
        .unique()
    )

    for threshold in THRESHOLDS:

        threshold_df = results_df[
            results_df["threshold"]
            == threshold
        ]

        total_tp = int(
            threshold_df[
                "true_positives"
            ].sum()
        )

        total_fp = int(
            threshold_df[
                "false_positives"
            ].sum()
        )

        total_fn = int(
            threshold_df[
                "false_negatives"
            ].sum()
        )

        total_tn = int(
            threshold_df[
                "true_negatives"
            ].sum()
        )

        total_actual_positives = (
            total_tp + total_fn
        )

        total_predictions_positive = (
            total_tp + total_fp
        )

        overall_precision = (
            total_tp
            / total_predictions_positive
            if total_predictions_positive > 0
            else 0.0
        )

        overall_recall = (
            total_tp
            / total_actual_positives
            if total_actual_positives > 0
            else 0.0
        )

        if (
            overall_precision
            + overall_recall
            > 0
        ):
            overall_f1 = (
                2
                * overall_precision
                * overall_recall
                / (
                    overall_precision
                    + overall_recall
                )
            )
        else:
            overall_f1 = 0.0

        total = (
            total_tp
            + total_fp
            + total_fn
            + total_tn
        )

        overall_accuracy = (
            (total_tp + total_tn)
            / total
            if total > 0
            else 0.0
        )

        summary_rows.append(
            {
                "threshold": threshold,
                "accuracy": overall_accuracy,
                "precision": overall_precision,
                "recall": overall_recall,
                "f1": overall_f1,
                "TP": total_tp,
                "FP": total_fp,
                "FN": total_fn,
                "TN": total_tn,
            }
        )

    summary_df = pd.DataFrame(
        summary_rows
    )

    print(
        summary_df.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    output_path = (
        config.REPORTS_DIR
        / "threshold_evaluation_wb.csv"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    results_df.to_csv(
        output_path,
        index=False,
    )

    print()
    print(
        f"Wrote detailed results to "
        f"{output_path}"
    )


if __name__ == "__main__":
    main()
```

## `scripts/feature_importance_wb.py`

```python
"""
feature_importance_wb.py

Plots the trained RandomForest's built-in feature_importances_ (Gini
importance) -- a quick global view. SHAP (used live in risk_algorithm.py)
gives a per-prediction breakdown instead, which is the more meaningful
number for an individual user's "why did I get this score" question.

Run:
    cd project-wb-risk-model
    python scripts/feature_importance_wb.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backend import config


def main():
    model = joblib.load(config.MODEL_PATH)
    importances = model.feature_importances_

    pairs = sorted(zip(config.FEATURE_COLUMNS, importances), key=lambda p: p[1])
    labels = [p[0] for p in pairs]
    values = [p[1] for p in pairs]

    plt.figure(figsize=(8, 6))
    plt.barh(labels, values, color="#2563eb")
    plt.xlabel("Feature Importance (Gini)")
    plt.title("WB Model -- Feature Importance")
    plt.tight_layout()

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(config.FEATURE_IMPORTANCE_PNG, dpi=150)
    print(f"Wrote {config.FEATURE_IMPORTANCE_PNG}")


if __name__ == "__main__":
    main()
```

## `scripts/generate_labels_from_sentinel.py`

```python
"""
generate_labels_from_sentinel.py

Builds the WB training label set from real Copernicus GFM flood-extent
rasters (2018-2024) + real IMD rainfall. See the design note at the top
of this document for exactly how `month` and `flood` are assigned --
short version: one flood mask per YEAR, so flood=1 is assigned only to
each flooded district-year's single peak-rainfall monsoon month.

Output: data/generated/wb_flood_labels_2018_2024_enriched.csv
(project-local -- does NOT write into the shared data-lake)

Run:
    cd project-wb-risk-model
    python scripts/generate_labels_from_sentinel.py
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from backend.utils.flood_label import district_flood_fraction

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.satellite_lookup import read_year_tif

def main():
    print("Loading WB district shapefile + DFSI ...")
    district_lookup = DistrictLookup()
    print("Preloading rainfall grids ...")
    rainfall_lookup = RainfallLookup()

    district_names = district_lookup.all_district_names()
    centroids = district_lookup.all_district_centroids()

    rows = []
    for year in config.TRAINING_YEARS:
        print(f"\n=== {year} ===")
        with read_year_tif(year) as tif_dataset:
            for district in district_names:
                district_geom = district_lookup.gdf[
                    district_lookup.gdf[district_lookup.district_col] == district
                ].geometry.iloc[0]

                flood_fraction = district_flood_fraction(tif_dataset, district_geom)
                flooded_this_year = flood_fraction >= config.FLOOD_PIXEL_THRESHOLD

                lat, lon = centroids[district]
                monthly_totals = {
                    month: rainfall_lookup.get_monthly_total(lat, lon, year, month)
                    for month in config.MONSOON_MONTHS
                }
                peak_month = max(monthly_totals, key=monthly_totals.get)
                dfsi_score = district_lookup.get_dfsi(district) or 0.0

                for month in config.MONSOON_MONTHS:
                    last_day = date(year, month, 28)  # always valid, keeps 14-day lag window in-month
                    rain_features, _ = rainfall_lookup.get_lag_and_sum_features(lat, lon, last_day)
                    flood_label = 1 if (flooded_this_year and month == peak_month) else 0

                    rows.append({
                        "district": district,
                        "year": year,
                        "month": month,
                        "dfsi_score": dfsi_score,
                        **rain_features,
                        "flood": flood_label,
                        "_lat": lat, "_lon": lon,
                    })

                print(f"  {district}: flood_fraction={flood_fraction:.3f} "
                      f"flooded={'YES' if flooded_this_year else 'no'} peak_month={peak_month}")

    print("\nFilling elevation per district (one DEM read per district, not per row) ...")
    elevation_lookup = ElevationLookup()
    elev_cache = {}
    for row in rows:
        key = row["district"]
        if key not in elev_cache:
            elev_m, _source = elevation_lookup.get_elevation(row["_lat"], row["_lon"])
            elev_cache[key] = elev_m if elev_m is not None else 0.0
        row["elevation"] = elev_cache[key]
        del row["_lat"], row["_lon"]

    df = pd.DataFrame(rows)
    config.GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.ENRICHED_LABELS_CSV, index=False)

    print(f"\nWrote {config.ENRICHED_LABELS_CSV}")
    print(f"{len(df)} rows, {int(df['flood'].sum())} positive (flood=1), "
          f"{len(df) - int(df['flood'].sum())} negative (flood=0).")


if __name__ == "__main__":
    main()
```

## `scripts/select_wb_threshold.py`

```python
"""
select_wb_threshold.py

Select and document candidate probability thresholds using only
historical temporal backtests (2020-2024).

IMPORTANT:
- 2025 is NOT used here.
- This script does NOT modify the trained model.
- This script does NOT modify config.py.
- It reports candidate thresholds and their trade-offs.

The goal is to avoid choosing a threshold after looking at the
independent 2025 holdout.
"""

import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent)
)

import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix

from backend import config
from backend.utils.district_lookup import DistrictLookup


THRESHOLDS = [
    0.01,
    0.02,
    0.03,
    0.04,
    0.05,
    0.06,
    0.07,
    0.08,
    0.10,
    0.15,
    0.20,
    0.25,
    0.30,
    0.40,
    0.50,
]

# Historical years used for threshold selection.
#
# 2019 is skipped because 2018 does not contain both classes.
# 2023 contains zero positive test cases and therefore contributes
# no recall information, although its false-positive behaviour is
# still useful.
EVALUATION_YEARS = [
    2020,
    2021,
    2022,
    2023,
    2024,
]


def build_features(df, district_to_code):
    """Build the exact feature matrix expected by the model."""

    result = df.copy()

    result["district_enc"] = (
        result["district"].map(
            district_to_code
        )
    )

    missing = result[
        "district_enc"
    ].isna()

    if missing.any():
        unknown = sorted(
            result.loc[
                missing,
                "district"
            ]
            .astype(str)
            .unique()
            .tolist()
        )

        raise ValueError(
            "Unknown district(s) encountered: "
            f"{unknown}"
        )

    return result[
        config.FEATURE_COLUMNS
    ]


def evaluate_year(
    df,
    test_year,
    district_to_code,
):
    """
    Train on all years before test_year and return
    test-year probabilities.
    """

    train_df = df[
        df["year"] < test_year
    ].copy()

    test_df = df[
        df["year"] == test_year
    ].copy()

    if train_df.empty:
        return None

    if test_df.empty:
        return None

    if train_df["flood"].nunique() < 2:
        return None

    X_train = build_features(
        train_df,
        district_to_code,
    )

    y_train = train_df["flood"]

    X_test = build_features(
        test_df,
        district_to_code,
    )

    y_test = test_df["flood"]

    model = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(
        X_train,
        y_train,
    )

    probabilities = model.predict_proba(
        X_test
    )[:, 1]

    test_df = test_df.copy()

    test_df[
        "predicted_probability"
    ] = probabilities

    return test_df


def calculate_threshold_metrics(
    test_df,
    threshold,
):
    """Calculate confusion-matrix metrics for one threshold."""

    y_true = test_df[
        "flood"
    ].astype(int)

    y_pred = (
        test_df[
            "predicted_probability"
        ]
        >= threshold
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        y_pred,
        labels=[0, 1],
    ).ravel()

    actual_positives = tp + fn
    predicted_positives = tp + fp

    precision = (
        tp / predicted_positives
        if predicted_positives > 0
        else 0.0
    )

    recall = (
        tp / actual_positives
        if actual_positives > 0
        else 0.0
    )

    if (
        precision + recall
        > 0
    ):
        f1 = (
            2
            * precision
            * recall
            / (
                precision
                + recall
            )
        )
    else:
        f1 = 0.0

    total = (
        tn
        + fp
        + fn
        + tp
    )

    accuracy = (
        (tn + tp) / total
        if total > 0
        else 0.0
    )

    return {
        "threshold": threshold,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "actual_positives": actual_positives,
        "predicted_positives": predicted_positives,
    }


def main():

    print(
        f"Loading labels from "
        f"{config.ENRICHED_LABELS_CSV}"
    )

    df = pd.read_csv(
        config.ENRICHED_LABELS_CSV
    )

    print(
        f"Loaded {len(df)} rows."
    )

    print(
        "\nBuilding district encoder ..."
    )

    district_lookup = DistrictLookup()

    district_names = (
        district_lookup.all_district_names()
    )

    district_to_code = {
        name: i
        for i, name in enumerate(
            district_names
        )
    }

    print(
        f"District encoder contains "
        f"{len(district_to_code)} districts."
    )

    print()
    print("=" * 70)
    print(
        "WB HISTORICAL THRESHOLD SELECTION"
    )
    print("=" * 70)

    yearly_data = {}

    for year in EVALUATION_YEARS:

        print()
        print(
            f"Preparing {year}..."
        )

        test_df = evaluate_year(
            df,
            year,
            district_to_code,
        )

        if test_df is None:

            print(
                f"{year}: SKIPPED -- "
                f"training data does not contain "
                f"both classes."
            )

            continue

        yearly_data[year] = test_df

        print(
            f"{year}: "
            f"{len(test_df)} test rows, "
            f"{int(test_df['flood'].sum())} "
            f"actual positives."
        )

    if not yearly_data:
        raise RuntimeError(
            "No years were available for "
            "threshold evaluation."
        )

    # ---------------------------------------------------------
    # Per-year threshold evaluation
    # ---------------------------------------------------------

    detailed_rows = []

    for year, test_df in yearly_data.items():

        print()
        print("=" * 70)
        print(
            f"YEAR {year} THRESHOLD RESULTS"
        )
        print("=" * 70)

        rows = []

        for threshold in THRESHOLDS:

            metrics = (
                calculate_threshold_metrics(
                    test_df,
                    threshold,
                )
            )

            metrics[
                "year"
            ] = year

            rows.append(metrics)

            detailed_rows.append(
                metrics
            )

        year_result = pd.DataFrame(
            rows
        )

        print(
            year_result[
                [
                    "threshold",
                    "precision",
                    "recall",
                    "f1",
                    "TP",
                    "FP",
                    "FN",
                ]
            ].to_string(
                index=False,
                float_format=lambda x:
                    f"{x:.4f}",
            )
        )

    detailed_df = pd.DataFrame(
        detailed_rows
    )

    # ---------------------------------------------------------
    # Aggregate all historical predictions
    # ---------------------------------------------------------

    print()
    print("=" * 70)
    print(
        "AGGREGATED HISTORICAL RESULTS"
    )
    print("=" * 70)

    aggregate_rows = []

    for threshold in THRESHOLDS:

        subset = detailed_df[
            detailed_df[
                "threshold"
            ] == threshold
        ]

        tp = int(
            subset["TP"].sum()
        )

        fp = int(
            subset["FP"].sum()
        )

        fn = int(
            subset["FN"].sum()
        )

        tn = int(
            subset["TN"].sum()
        )

        actual_positives = (
            tp + fn
        )

        predicted_positives = (
            tp + fp
        )

        precision = (
            tp / predicted_positives
            if predicted_positives > 0
            else 0.0
        )

        recall = (
            tp / actual_positives
            if actual_positives > 0
            else 0.0
        )

        if (
            precision + recall
            > 0
        ):
            f1 = (
                2
                * precision
                * recall
                / (
                    precision
                    + recall
                )
            )
        else:
            f1 = 0.0

        total = (
            tp
            + fp
            + fn
            + tn
        )

        accuracy = (
            (tp + tn) / total
            if total > 0
            else 0.0
        )

        aggregate_rows.append(
            {
                "threshold": threshold,
                "accuracy": accuracy,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "TP": tp,
                "FP": fp,
                "FN": fn,
                "TN": tn,
            }
        )

    aggregate_df = pd.DataFrame(
        aggregate_rows
    )

    print(
        aggregate_df.to_string(
            index=False,
            float_format=lambda x:
                f"{x:.4f}",
        )
    )

    # ---------------------------------------------------------
    # Per-year recall table
    # ---------------------------------------------------------

    print()
    print("=" * 70)
    print(
        "PER-YEAR RECALL BY THRESHOLD"
    )
    print("=" * 70)

    recall_table = detailed_df.pivot(
        index="threshold",
        columns="year",
        values="recall",
    )

    print(
        recall_table.to_string(
            float_format=lambda x:
                f"{x:.3f}",
        )
    )

    # ---------------------------------------------------------
    # Candidate thresholds
    # ---------------------------------------------------------

    print()
    print("=" * 70)
    print(
        "CANDIDATE THRESHOLDS"
    )
    print("=" * 70)

    print(
        """
The following thresholds are presented as candidates only.

0.01:
  Highest historical recall, but produces a very large number
  of false positives.

0.05:
  Higher recall than the default 0.50 while reducing false
  positives compared with 0.01.

0.06:
  Similar recall to 0.05 with fewer false positives.

0.10:
  Highest aggregate F1 among the tested thresholds.

0.20+:
  Much lower historical recall.

0.50:
  Default classifier threshold; historical recall is zero.
"""
    )

    # ---------------------------------------------------------
    # Save reports
    # ---------------------------------------------------------

    config.REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    detailed_path = (
        config.REPORTS_DIR
        / "threshold_selection_detailed.csv"
    )

    aggregate_path = (
        config.REPORTS_DIR
        / "threshold_selection_aggregate.csv"
    )

    recall_path = (
        config.REPORTS_DIR
        / "threshold_selection_recall_by_year.csv"
    )

    detailed_df.to_csv(
        detailed_path,
        index=False,
    )

    aggregate_df.to_csv(
        aggregate_path,
        index=False,
    )

    recall_table.to_csv(
        recall_path
    )

    print()
    print(
        f"Wrote detailed results to "
        f"{detailed_path}"
    )

    print(
        f"Wrote aggregate results to "
        f"{aggregate_path}"
    )

    print(
        f"Wrote recall table to "
        f"{recall_path}"
    )

    print()
    print(
        "IMPORTANT: No model, configuration, "
        "or 2025 holdout data was modified."
    )


if __name__ == "__main__":
    main()
```

## `scripts/train_wb_model.py`

```python
"""
train_wb_model.py

Trains model_wb_districts_v2.pkl on data/generated/wb_flood_labels_2018_2024_enriched.csv.
Run scripts/generate_labels_from_sentinel.py first if that file doesn't exist.

Also saves label_encoders_wb.pkl -- the SAME district encoding must be
used at both training and inference time, which is why it's saved
alongside the model rather than re-derived ad hoc later.

Run:
    cd project-wb-risk-model
    python scripts/train_wb_model.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

from backend import config
from backend.utils.district_lookup import DistrictLookup


def main():
    if not config.ENRICHED_LABELS_CSV.exists():
        raise FileNotFoundError(
            f"{config.ENRICHED_LABELS_CSV} not found. Run scripts/generate_labels_from_sentinel.py first."
        )

    df = pd.read_csv(config.ENRICHED_LABELS_CSV)
    print(f"Loaded {len(df)} rows from {config.ENRICHED_LABELS_CSV}")

    print("Building district encoder + centroids ...")
    district_lookup = DistrictLookup()
    district_names = district_lookup.all_district_names()
    district_to_code = {name: i for i, name in enumerate(district_names)}
    code_to_district = {i: name for name, i in district_to_code.items()}
    centroids = district_lookup.all_district_centroids()

    df["district_enc"] = df["district"].map(district_to_code)
    if df["district_enc"].isna().any():
        missing = df[df["district_enc"].isna()]["district"].unique()
        raise ValueError(f"Districts in training CSV not found in shapefile: {missing}")
    df["district_enc"] = df["district_enc"].astype(int)

    X = df[config.FEATURE_COLUMNS]
    y = df["flood"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print(f"Training on {len(X_train)} rows (internal 80/20 split, quick sanity check only -- "
          f"run scripts/validate_wb_model.py for the real 2025-holdout evaluation).")

    model = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",  # addresses class imbalance -- do not remove
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    metrics = {
        "internal_split_accuracy": round(accuracy_score(y_test, y_pred), 4),
        "internal_split_precision": round(precision_score(y_test, y_pred, zero_division=0), 4),
        "internal_split_recall": round(recall_score(y_test, y_pred, zero_division=0), 4),
        "internal_split_f1": round(f1_score(y_test, y_pred, zero_division=0), 4),
    }
    print("Internal 80/20 split metrics (NOT the real validation number):")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, config.MODEL_PATH)
    joblib.dump(
        {"district_to_code": district_to_code, "code_to_district": code_to_district,
         "district_centroids": centroids},
        config.ENCODERS_PATH,
    )
    with open(config.MODEL_METADATA_PATH, "w") as f:
        json.dump({
            "algorithm": "RandomForestClassifier",
            "n_estimators": 300,
            "class_weight": "balanced",
            "feature_columns": config.FEATURE_COLUMNS,
            "training_rows": len(df),
            "training_positive_rows": int(df["flood"].sum()),
            "internal_split_metrics": metrics,
            "note": "internal_split_metrics is a sanity check on a random 80/20 split of the "
                    "SAME distribution the model trained on -- NOT a substitute for "
                    "validate_wb_model.py's evaluation against the independent 2025 holdout.",
        }, f, indent=2)

    print(f"\nSaved model to {config.MODEL_PATH}")
    print(f"Saved encoders to {config.ENCODERS_PATH}")
    print(f"Saved metadata to {config.MODEL_METADATA_PATH}")
    print("\nNext: python scripts/validate_wb_model.py")


if __name__ == "__main__":
    main()
```

## `scripts/validate_wb_model.py`

```python
"""
validate_wb_model.py

THE REAL ACCURACY CHECK. Builds 2025 ground-truth labels from
WB_flood_2025.tif (independent of anything the model trained on)
and evaluates the trained model against them.

Also prints predicted positive probabilities and the feature values
of the actual 2025 positive cases so we can diagnose why the model
may be predicting every holdout row as non-flood.

Run:
    cd project-wb-risk-model

    python scripts/validate_wb_model.py
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.satellite_lookup import read_year_tif
from backend.utils.flood_label import district_flood_fraction


def _monthly_total_2025(rainfall_lookup, lat, lon, month):
    """
    Calculate the rainfall total for the first 28 days
    of a given 2025 monsoon month.
    """
    total = 0.0

    for day in range(1, 29):
        val, _source = rainfall_lookup.get_daily_value(
            lat,
            lon,
            date(2025, month, day),
        )

        total += val or 0.0

    return total


def main():
    # ---------------------------------------------------------
    # 1. Load trained model + encoders
    # ---------------------------------------------------------
    print("Loading model + encoders ...")

    model = joblib.load(config.MODEL_PATH)
    encoders = joblib.load(config.ENCODERS_PATH)

    # ---------------------------------------------------------
    # 2. Load data lookup utilities
    # ---------------------------------------------------------
    print("Loading WB shapefile + rainfall + elevation ...")

    district_lookup = DistrictLookup()
    rainfall_lookup = RainfallLookup()
    elevation_lookup = ElevationLookup()

    district_names = district_lookup.all_district_names()
    centroids = district_lookup.all_district_centroids()

    year = config.HOLDOUT_YEAR
    rows = []

    # ---------------------------------------------------------
    # 3. Build independent 2025 holdout labels
    # ---------------------------------------------------------
    print(
        f"\nBuilding real {year} holdout labels "
        f"from WB_flood_{year}.tif ..."
    )

    with read_year_tif(year) as tif_dataset:

        for district in district_names:

            district_code = encoders["district_to_code"].get(district)

            if district_code is None:
                continue

            geom = district_lookup.gdf[
                district_lookup.gdf[district_lookup.district_col] == district
            ].geometry.iloc[0]

            flood_fraction = district_flood_fraction(
                tif_dataset,
                geom,
            )

            flooded_this_year = (
                flood_fraction >= config.FLOOD_PIXEL_THRESHOLD
            )

            lat, lon = centroids[district]

            # -------------------------------------------------
            # Determine peak rainfall month
            # -------------------------------------------------
            monthly_totals = {
                m: _monthly_total_2025(
                    rainfall_lookup,
                    lat,
                    lon,
                    m,
                )
                for m in config.MONSOON_MONTHS
            }

            peak_month = max(
                monthly_totals,
                key=monthly_totals.get,
            )

            # -------------------------------------------------
            # Static district features
            # -------------------------------------------------
            dfsi_score = (
                district_lookup.get_dfsi(district) or 0.0
            )

            elev_m, _ = elevation_lookup.get_elevation(
                lat,
                lon,
            )

            # -------------------------------------------------
            # Create one row per monsoon month
            # -------------------------------------------------
            for month in config.MONSOON_MONTHS:

                last_day = date(
                    year,
                    month,
                    28,
                )

                rain_features, _ = (
                    rainfall_lookup.get_lag_and_sum_features(
                        lat,
                        lon,
                        last_day,
                    )
                )

                true_label = int(
                    flooded_this_year
                    and month == peak_month
                )

                rows.append(
                    {
                        "district_enc": district_code,
                        "year": year,
                        "month": month,
                        "elevation": (
                            elev_m
                            if elev_m is not None
                            else 0.0
                        ),
                        "dfsi_score": dfsi_score,
                        **rain_features,
                        "true_label": true_label,
                    }
                )

    # ---------------------------------------------------------
    # 4. Prepare holdout dataframe
    # ---------------------------------------------------------
    holdout_df = pd.DataFrame(rows)

    X_holdout = holdout_df[
        config.FEATURE_COLUMNS
    ]

    y_true = holdout_df["true_label"]

    # ---------------------------------------------------------
    # 5. Model predictions
    # ---------------------------------------------------------
    y_pred = model.predict(X_holdout)

    # ---------------------------------------------------------
    # 6. Probability diagnostic
    # ---------------------------------------------------------
    #
    # RandomForestClassifier.predict() normally uses a 0.5
    # probability threshold.
    #
    # We DO NOT change that threshold here.
    #
    # We only inspect the probabilities to understand why the
    # model predicted zero positive samples.
    # ---------------------------------------------------------

    if hasattr(model, "predict_proba"):

        y_prob = model.predict_proba(
            X_holdout
        )[:, 1]

        print("\n" + "=" * 60)
        print("PREDICTED POSITIVE-PROBABILITY DIAGNOSTIC")
        print("=" * 60)

        print(
            f"Minimum probability: {y_prob.min():.4f}"
        )

        print(
            f"Maximum probability: {y_prob.max():.4f}"
        )

        print(
            f"Mean probability:    {y_prob.mean():.4f}"
        )

        print(
            f"Median probability:  "
            f"{pd.Series(y_prob).median():.4f}"
        )

        print(
            f"Rows with probability >= 0.50: "
            f"{(y_prob >= 0.50).sum()}"
        )

        print(
            f"Rows with probability >= 0.25: "
            f"{(y_prob >= 0.25).sum()}"
        )

        print(
            f"Rows with probability >= 0.10: "
            f"{(y_prob >= 0.10).sum()}"
        )

        # -----------------------------------------------------
        # Create diagnostic dataframe
        # -----------------------------------------------------
        debug_df = holdout_df.copy()

        debug_df["predicted_probability"] = y_prob
        debug_df["predicted_class"] = y_pred

        # -----------------------------------------------------
        # Show actual positive feature values
        # -----------------------------------------------------
        print("\n" + "=" * 60)
        print("2025 ACTUAL POSITIVE FEATURE VALUES")
        print("=" * 60)

        positive_rows = debug_df[
            debug_df["true_label"] == 1
        ]

        feature_debug_columns = [
            "district_enc",
            "year",
            "month",
            "elevation",
            "dfsi_score",
            "rain_lag_t1",
            "rain_lag_t3",
            "rain_lag_t7",
            "rain_sum_3d",
            "rain_sum_7d",
            "rain_sum_14d",
            "predicted_probability",
            "true_label",
        ]

        if len(positive_rows) > 0:
            print(
                positive_rows[
                    feature_debug_columns
                ].to_string(index=False)
            )
        else:
            print(
                "No positive rows found in the 2025 holdout."
            )

        # -----------------------------------------------------
        # Show highest-probability holdout rows
        # -----------------------------------------------------
        print(
            "\nHighest-probability holdout rows:"
        )

        debug_columns = [
            "district_enc",
            "year",
            "month",
            "predicted_probability",
            "predicted_class",
            "true_label",
        ]

        print(
            debug_df
            .sort_values(
                "predicted_probability",
                ascending=False,
            )
            .head(10)[debug_columns]
            .to_string(index=False)
        )

        # -----------------------------------------------------
        # Show actual positive rows separately
        # -----------------------------------------------------
        actual_positive_df = debug_df[
            debug_df["true_label"] == 1
        ].sort_values(
            "predicted_probability",
            ascending=False,
        )

        print(
            "\nActual positive holdout rows:"
        )

        if len(actual_positive_df) > 0:
            print(
                actual_positive_df[
                    debug_columns
                ].to_string(index=False)
            )
        else:
            print(
                "No positive rows found in holdout."
            )

    else:

        y_prob = None

        print(
            "\nModel does not provide predict_proba(); "
            "probability diagnostic skipped."
        )

    # ---------------------------------------------------------
    # 7. Calculate validation metrics
    # ---------------------------------------------------------
    metrics = {
        "accuracy": accuracy_score(
            y_true,
            y_pred,
        ),
        "precision": precision_score(
            y_true,
            y_pred,
            zero_division=0,
        ),
        "recall": recall_score(
            y_true,
            y_pred,
            zero_division=0,
        ),
        "f1": f1_score(
            y_true,
            y_pred,
            zero_division=0,
        ),
    }

    cm = confusion_matrix(
        y_true,
        y_pred,
    )

    # ---------------------------------------------------------
    # 8. Print validation report
    # ---------------------------------------------------------
    report_lines = [
        (
            f"WB Model Validation -- "
            f"{config.HOLDOUT_YEAR} Sentinel-1 holdout"
        ),
        f"Rows evaluated: {len(holdout_df)}",
        f"Positive rate in holdout: {y_true.mean():.3f}",
        "",
        f"Accuracy:  {metrics['accuracy']:.4f}",
        f"Precision: {metrics['precision']:.4f}",
        f"Recall:    {metrics['recall']:.4f}",
        f"F1:        {metrics['f1']:.4f}",
        "",
        "Confusion matrix ([[TN, FP], [FN, TP]]):",
        str(cm),
        "",
        (
            "Read this as: recall matters most for a "
            "flood-warning system --"
        ),
        (
            "a missed flood (false negative) is worse "
            "than a false alarm."
        ),
    ]

    report_text = "\n".join(
        report_lines
    )

    print("\n" + "=" * 60)
    print("VALIDATION RESULT")
    print("=" * 60)
    print(report_text)

    # ---------------------------------------------------------
    # 9. Save validation report
    # ---------------------------------------------------------
    config.REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        config.VALIDATION_REPORT_PATH,
        "w",
    ) as f:
        f.write(report_text)

    print(
        f"\nWrote {config.VALIDATION_REPORT_PATH}"
    )


if __name__ == "__main__":
    main()
```

