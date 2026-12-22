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
            : "no"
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

        const res =
          await fetch(
            `${API_BASE}/api/flood-risk?lat=${lat}&lon=${lon}`
          );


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

## `scripts/diagnose_historical_events.py`

```python
"""
diagnose_historical_events.py

Interactive chronological backtest / prediction tool
for the West Bengal flood model.

Usage:
    python scripts/diagnose_historical_events.py

The script asks for:
    1. District
    2. Year
    3. Month

Chronological logic:

    Selected year = Y

    Training data:
        all labelled rows where year < Y

    Target:
        selected district + selected year

    Monthly prediction:
        June, July, August, September, October

    Final year-level probability:
        maximum probability across June-October

Important:
    The entered month is used to display that month's probability,
    but the final flood probability is always the maximum across
    June-October.

Supported prediction years:
    2019-2025

Supported months:
    June-October (6-10)

2018 cannot be backtested because there is no labelled training
year before 2018.

2025:
    2025 is not present in the historical training CSV.
    Therefore, 2025 target rows are generated using the same
    production HistoricalWBModel._get_2025_target_rows() method.

This script is intended for terminal research/testing.
It does not create additional CSV/report files.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd


# =====================================================================
# PROJECT IMPORT SETUP
# =====================================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from backend import config
from backend.historical_model import HistoricalWBModel


# =====================================================================
# CONFIGURATION
# =====================================================================

MIN_YEAR = 2019
MAX_YEAR = 2025

MONSOON_MONTHS = [6, 7, 8, 9, 10]

MONTH_NAMES = {
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
}

# Keep the current production decision threshold unchanged.
#
# This is only the classification threshold.
# The probability itself is NOT modified.
#
# If later you decide to change the production threshold,
# change it centrally in the production model/API rather than
# silently changing it in this research script.
DECISION_THRESHOLD = 0.15


# =====================================================================
# HISTORICAL EVENT REFERENCE
# =====================================================================
#
# This list is ONLY used to tell the user whether the selected
# district/year/month corresponds to one of the documented events
# used in the research backtest.
#
# It DOES NOT enter the ML prediction.
#
# It does NOT affect the model probability.
#
# It does NOT become a feature.
#
# It is simply an evaluation/reference label.
#
# Format:
#     (year, district, month)
#
# Duplicate historical records from the previous research dataset
# are intentionally not needed here because the user is entering
# one district/year/month at a time.
# =====================================================================

HISTORICAL_EVENTS = {
    # 2018
    (2018, "Alipurduar", 7),
    (2018, "Cooch Behar", 7),

    # 2019
    (2019, "Malda", 7),
    (2019, "Murshidabad", 7),

    # 2020
    (2020, "Hooghly", 8),
    (2020, "Howrah", 8),
    (2020, "Murshidabad", 8),
    (2020, "Paschim Medinipur", 8),
    (2020, "Purba Medinipur", 8),

    # 2021
    (2021, "Hooghly", 9),
    (2021, "Howrah", 9),
    (2021, "Paschim Medinipur", 9),
    (2021, "Purba Medinipur", 9),

    # 2022
    (2022, "Paschim Medinipur", 9),
    (2022, "Purba Medinipur", 9),

    # 2023
    (2023, "Alipurduar", 10),
    (2023, "Cooch Behar", 10),
    (2023, "Jalpaiguri", 10),

    # 2024
    (2024, "Hooghly", 9),
    (2024, "Howrah", 9),
    (2024, "Paschim Medinipur", 9),
    (2024, "Purba Bardhaman", 9),
    (2024, "Purba Medinipur", 9),

    # 2025
    (2025, "Darjeeling", 10),
    (2025, "Jalpaiguri", 10),
    (2025, "Alipurduar", 10),
    (2025, "Cooch Behar", 10),
}


# =====================================================================
# INPUT HELPERS
# =====================================================================

def get_integer_input(prompt: str) -> int:
    """
    Repeatedly ask for an integer until the user provides a valid one.
    """

    while True:
        value = input(prompt).strip()

        try:
            return int(value)

        except ValueError:
            print("Please enter a valid integer.")


def get_year() -> int:
    """
    Ask for and validate the target year.
    """

    while True:

        year = get_integer_input(
            f"Enter year ({MIN_YEAR}-{MAX_YEAR}): "
        )

        if year < MIN_YEAR or year > MAX_YEAR:
            print(
                f"Invalid year. "
                f"Please enter a year from {MIN_YEAR} to {MAX_YEAR}."
            )
            continue

        return year


def get_month() -> int:
    """
    Ask for and validate the target month.
    """

    print()
    print("Available prediction months:")

    for month in MONSOON_MONTHS:
        print(
            f"  {month} - {MONTH_NAMES[month]}"
        )

    print()

    while True:

        month = get_integer_input(
            "Enter month (6-10): "
        )

        if month not in MONSOON_MONTHS:
            print(
                "Invalid month. "
                "Please enter one of: 6, 7, 8, 9, 10."
            )
            continue

        return month


def get_district(service: HistoricalWBModel) -> str:
    """
    Ask for a district and validate it against the production
    DistrictLookup list.
    """

    available_districts = service.get_districts()

    # Create case-insensitive lookup.
    district_lookup = {
        district.strip().lower(): district
        for district in available_districts
    }

    print()
    print("Available districts:")
    print()

    for index, district in enumerate(
        available_districts,
        start=1,
    ):
        print(
            f"  {index:2d}. {district}"
        )

    print()

    while True:

        district_input = input(
            "Enter district name: "
        ).strip()

        if not district_input:
            print("District cannot be empty.")
            continue

        canonical_district = district_lookup.get(
            district_input.lower()
        )

        if canonical_district is not None:
            return canonical_district

        print()
        print(
            f"District '{district_input}' was not found."
        )
        print(
            "Please enter one of the districts shown above."
        )
        print()


# =====================================================================
# TARGET ROW GENERATION
# =====================================================================

def get_target_rows(
    service: HistoricalWBModel,
    district: str,
    year: int,
) -> pd.DataFrame:
    """
    Generate the target rows using the same target construction
    used by the production HistoricalWBModel.

    For 2019-2024:
        use the historical labelled target rows.

    For 2025:
        generate target rows using the production 2025 logic.

    The function must return exactly the five monsoon months:
        June, July, August, September, October.
    """

    if year <= 2024:

        target_df = service._get_historical_target_rows(
            district,
            year,
        )

    elif year == 2025:

        target_df = service._get_2025_target_rows(
            district,
        )

    else:

        raise ValueError(
            f"Unsupported target year: {year}"
        )

    if target_df is None or target_df.empty:

        raise ValueError(
            f"No target rows were generated for "
            f"{district} {year}."
        )

    if "month" not in target_df.columns:

        raise ValueError(
            "Generated target data does not contain "
            "the required 'month' column."
        )

    actual_months = sorted(
        int(month)
        for month in target_df["month"].tolist()
    )

    expected_months = sorted(
        MONSOON_MONTHS
    )

    if actual_months != expected_months:

        raise ValueError(
            f"Unexpected target months for "
            f"{district} {year}.\n"
            f"Expected: {expected_months}\n"
            f"Found: {actual_months}"
        )

    return target_df.copy()


# =====================================================================
# CHRONOLOGICAL MODEL PREDICTION
# =====================================================================

def predict_for_selection(
    service: HistoricalWBModel,
    district: str,
    year: int,
    selected_month: int,
):
    """
    Perform chronological prediction for one district/year.

    Training:
        years < selected year

    Prediction:
        June-October

    Final probability:
        maximum June-October probability

    Returns a dictionary containing all useful terminal output.
    """

    # ---------------------------------------------------------------
    # Train chronological model.
    #
    # HistoricalWBModel._train_for_year(year) is responsible for
    # selecting only rows from years before the target year.
    # ---------------------------------------------------------------

    model_info = service._train_for_year(
        year
    )

    if not isinstance(model_info, dict):

        raise TypeError(
            "HistoricalWBModel._train_for_year() returned an "
            "unexpected value. Expected a dictionary."
        )

    if "model" not in model_info:

        raise KeyError(
            "The chronological model information does not contain "
            "the trained 'model'."
        )

    model = model_info["model"]

    # ---------------------------------------------------------------
    # Generate target rows.
    # ---------------------------------------------------------------

    target_df = get_target_rows(
        service,
        district,
        year,
    )

    # ---------------------------------------------------------------
    # Verify required model features.
    # ---------------------------------------------------------------

    missing_features = [
        feature
        for feature in config.FEATURE_COLUMNS
        if feature not in target_df.columns
    ]

    if missing_features:

        raise ValueError(
            "Target data is missing required model features:\n"
            f"{missing_features}"
        )

    # ---------------------------------------------------------------
    # Select features in the exact production order.
    # ---------------------------------------------------------------

    X_target = target_df[
        config.FEATURE_COLUMNS
    ].copy()

    # ---------------------------------------------------------------
    # Generate raw flood probabilities.
    #
    # IMPORTANT:
    # No threshold is applied here.
    # The model probability remains untouched.
    # ---------------------------------------------------------------

    probabilities = model.predict_proba(
        X_target
    )[:, 1]

    target_df = target_df.copy()

    target_df["flood_probability"] = probabilities

    # ---------------------------------------------------------------
    # Find the requested month's probability.
    # ---------------------------------------------------------------

    selected_rows = target_df[
        target_df["month"].astype(int)
        == selected_month
    ]

    if selected_rows.empty:

        raise ValueError(
            f"No prediction was generated for "
            f"month {selected_month}."
        )

    selected_probability = float(
        selected_rows.iloc[0][
            "flood_probability"
        ]
    )

    # ---------------------------------------------------------------
    # Find maximum June-October probability.
    #
    # THIS is the final year-level flood probability.
    # ---------------------------------------------------------------

    max_index = int(
        probabilities.argmax()
    )

    maximum_probability = float(
        probabilities[max_index]
    )

    maximum_probability_month = int(
        target_df.iloc[max_index]["month"]
    )

    # ---------------------------------------------------------------
    # Classification.
    #
    # Current production threshold = 50%.
    # ---------------------------------------------------------------

    flood_predicted = (
        maximum_probability
        >= DECISION_THRESHOLD
    )

    # ---------------------------------------------------------------
    # Training information.
    # ---------------------------------------------------------------

    training_start = model_info.get(
        "training_start"
    )

    training_end = model_info.get(
        "training_end"
    )

    training_rows = model_info.get(
        "training_rows"
    )

    training_positive_rows = model_info.get(
        "training_positive_rows"
    )

    if (
        training_start is not None
        and training_end is not None
    ):

        training_period = (
            f"{training_start}-{training_end}"
        )

    else:

        training_period = (
            "years before selected year"
        )

    return {
        "district": district,
        "year": year,
        "selected_month": selected_month,
        "selected_month_probability": selected_probability,
        "maximum_probability": maximum_probability,
        "maximum_probability_month": maximum_probability_month,
        "flood_predicted": flood_predicted,
        "decision_threshold": DECISION_THRESHOLD,
        "training_period": training_period,
        "training_start": training_start,
        "training_end": training_end,
        "training_rows": training_rows,
        "training_positive_rows": training_positive_rows,
        "target_df": target_df,
    }


# =====================================================================
# TERMINAL OUTPUT
# =====================================================================

def print_result(result: dict):
    """
    Display the prediction in a clean terminal format.
    """

    district = result["district"]
    year = result["year"]
    selected_month = result["selected_month"]

    selected_probability = (
        result["selected_month_probability"]
    )

    maximum_probability = (
        result["maximum_probability"]
    )

    maximum_probability_month = (
        result["maximum_probability_month"]
    )

    flood_predicted = (
        result["flood_predicted"]
    )

    threshold = (
        result["decision_threshold"]
    )

    target_df = result["target_df"]

    print()
    print("=" * 70)
    print("WEST BENGAL FLOOD CHRONOLOGICAL BACKTEST")
    print("=" * 70)

    print()
    print("INPUT")
    print("-" * 70)

    print(
        f"District : {district}"
    )

    print(
        f"Year     : {year}"
    )

    print(
        f"Month    : {selected_month} "
        f"({MONTH_NAMES[selected_month]})"
    )

    print()
    print("CHRONOLOGICAL TRAINING")
    print("-" * 70)

    print(
        f"Training period       : "
        f"{result['training_period']}"
    )

    print(
        f"Training rows         : "
        f"{result['training_rows']}"
    )

    print(
        f"Training positive rows: "
        f"{result['training_positive_rows']}"
    )

    print()
    print("MONTHLY MODEL PROBABILITIES")
    print("-" * 70)

    for _, row in target_df.sort_values(
        "month"
    ).iterrows():

        month = int(
            row["month"]
        )

        probability = float(
            row["flood_probability"]
        )

        marker = ""

        if month == selected_month:
            marker += "  <-- selected month"

        if month == maximum_probability_month:
            marker += "  <-- maximum"

        print(
            f"{MONTH_NAMES[month]:10s} : "
            f"{probability * 100:.6f}%"
            f"{marker}"
        )

    print()
    print("FINAL RESULT")
    print("-" * 70)

    print(
        f"Selected month probability : "
        f"{selected_probability * 100:.6f}%"
    )

    print(
        f"Final year-level probability: "
        f"{maximum_probability * 100:.6f}%"
    )

    print(
        f"Maximum probability month  : "
        f"{MONTH_NAMES[maximum_probability_month]}"
    )

    print(
        f"Decision threshold         : "
        f"{threshold * 100:.2f}%"
    )

    if flood_predicted:

        print(
            "Model decision             : "
            "FLOOD PREDICTED"
        )

    else:

        print(
            "Model decision             : "
            "NO FLOOD PREDICTED"
        )

    print()
    print("HISTORICAL EVENT REFERENCE")
    print("-" * 70)

    event_key = (
        year,
        district,
        selected_month,
    )

    if event_key in HISTORICAL_EVENTS:

        print(
            "Documented event reference : "
            "YES"
        )

        print(
            "This district/year/month is "
            "present in the research event list."
        )

    else:

        print(
            "Documented event reference : "
            "NO"
        )

        print(
            "This does NOT mean that no flood occurred."
        )

        print(
            "It only means that this exact "
            "district/year/month is not in the "
            "current curated event list."
        )

    print()
    print("=" * 70)
    print("BACKTEST COMPLETE")
    print("=" * 70)


# =====================================================================
# MAIN
# =====================================================================

def main():

    print()
    print("=" * 70)
    print("WEST BENGAL FLOOD MODEL")
    print("INTERACTIVE CHRONOLOGICAL BACKTEST")
    print("=" * 70)

    print()
    print(
        "Training rule:"
    )

    print(
        "Only years BEFORE the selected year are used for training."
    )

    print()
    print(
        "Final probability:"
    )

    print(
        "Maximum probability across June-October."
    )

    print()
    print(
        "Supported years:"
        f" {MIN_YEAR}-{MAX_YEAR}"
    )

    print(
        "Supported months:"
        " June-October"
    )

    print()

    # ---------------------------------------------------------------
    # Initialize production model.
    # ---------------------------------------------------------------

    try:

        service = HistoricalWBModel()

    except Exception as exc:

        print()
        print(
            "ERROR: Could not initialize HistoricalWBModel."
        )

        print(
            f"{type(exc).__name__}: {exc}"
        )

        return

    # ---------------------------------------------------------------
    # Get user input.
    # ---------------------------------------------------------------

    try:

        district = get_district(
            service
        )

        print()

        year = get_year()

        month = get_month()

    except KeyboardInterrupt:

        print()
        print(
            "Input cancelled by user."
        )

        return

    # ---------------------------------------------------------------
    # Perform prediction.
    # ---------------------------------------------------------------

    print()
    print(
        "Running chronological backtest..."
    )

    print(
        f"Target: {district} | "
        f"{year} | "
        f"{MONTH_NAMES[month]}"
    )

    print()

    try:

        result = predict_for_selection(
            service,
            district,
            year,
            month,
        )

    except Exception as exc:

        print()
        print("=" * 70)
        print("BACKTEST FAILED")
        print("=" * 70)

        print()
        print(
            f"Error type: {type(exc).__name__}"
        )

        print(
            f"Error     : {exc}"
        )

        print()
        print(
            "No prediction was produced."
        )

        return

    # ---------------------------------------------------------------
    # Display result.
    # ---------------------------------------------------------------

    print_result(
        result
    )


if __name__ == "__main__":
    main()
```

## `scripts/test_all_historical_events.py`

```python
from diagnose_historical_events import (
    HISTORICAL_EVENTS,
    MIN_YEAR,
    predict_for_selection,
)
from backend.historical_model import HistoricalWBModel


def main():

    service = HistoricalWBModel()

    print("=" * 80)
    print("HISTORICAL EVENTS - CHRONOLOGICAL BACKTEST TEST")
    print("=" * 80)

    print()
    print(f"Total historical event records: {len(HISTORICAL_EVENTS)}")

    tested = 0
    skipped = 0
    failed = 0

    for index, (year, district, event_month) in enumerate(
        HISTORICAL_EVENTS,
        start=1,
    ):

        print()
        print("-" * 80)

        month_text = (
            f"Month {event_month}"
            if event_month is not None
            else "Month not specified"
        )

        print(
            f"[{index}/{len(HISTORICAL_EVENTS)}] "
            f"{district} | {year} | {month_text}"
        )

        # -------------------------------------------------------------
        # 2018 cannot be chronologically tested.
        # There is no labelled year before 2018.
        # -------------------------------------------------------------

        if year < MIN_YEAR:

            print(
                "SKIPPED: no earlier training year available."
            )

            skipped += 1
            continue

        # -------------------------------------------------------------
        # Use the EXACT prediction logic from
        # diagnose_historical_events.py
        # -------------------------------------------------------------

        try:

            result = predict_for_selection(
                service,
                district,
                year,
                event_month if event_month is not None else 6,
            )

            target_df = result["target_df"]

            print()
            print("Monthly probabilities:")

            for _, row in target_df.sort_values(
                "month"
            ).iterrows():

                month = int(row["month"])

                probability = float(
                    row["flood_probability"]
                )

                marker = ""

                if (
                    event_month is not None
                    and month == event_month
                ):
                    marker += "  <-- event month"

                if (
                    month
                    == result["maximum_probability_month"]
                ):
                    marker += "  <-- maximum"

                print(
                    f"  Month {month}: "
                    f"{probability * 100:.6f}%"
                    f"{marker}"
                )

            print()
            print(
                f"Final probability : "
                f"{result['maximum_probability'] * 100:.6f}%"
            )

            print(
                f"Maximum month    : "
                f"{result['maximum_probability_month']}"
            )

            print(
                f"Training period  : "
                f"{result['training_period']}"
            )

            print(
                f"Training rows    : "
                f"{result['training_rows']}"
            )

            print(
                f"Positive rows    : "
                f"{result['training_positive_rows']}"
            )

            print(
                f"Decision         : "
                f"{'FLOOD PREDICTED' if result['flood_predicted'] else 'NO FLOOD PREDICTED'}"
            )

            tested += 1

        except Exception as exc:

            print()
            print(
                f"FAILED: {type(exc).__name__}: {exc}"
            )

            failed += 1

    # -----------------------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------------------

    print()
    print("=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)

    print(
        f"Total events : {len(HISTORICAL_EVENTS)}"
    )

    print(
        f"Tested       : {tested}"
    )

    print(
        f"Skipped      : {skipped}"
    )

    print(
        f"Failed       : {failed}"
    )

    print("=" * 80)


if __name__ == "__main__":
    main()
```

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

## `run_and_capture.py`

```python
import os
import subprocess
import glob

def main():
    scripts = sorted(glob.glob("scripts/diagnose_*.py"))
    output_file = "diagnostic_outputs.md"
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("# Diagnostic Scripts Output\n\n")
        
        for script in scripts:
            print(f"Running {script}...")
            f.write(f"## {script}\n\n")
            f.write("```text\n")
            
            try:
                result = subprocess.run(["python", script], capture_output=True, text=True, check=False)
                f.write(result.stdout)
                if result.stderr:
                    f.write("\n--- STDERR ---\n")
                    f.write(result.stderr)
            except Exception as e:
                f.write(f"Error running script: {e}\n")
            
            f.write("```\n\n")
    
    print(f"All scripts completed. Output saved to {output_file}")

if __name__ == "__main__":
    main()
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

## `.env.example`

```text
# Path to the shared data-lake/ folder
DATA_LAKE_PATH=../data-lake

# OpenWeatherMap key -- used ONLY for the Atmospheric Trigger component
# (live surface pressure). Get a free key at https://openweathermap.org/api
OWM_API_KEY=

HOST=0.0.0.0
PORT=5004
FLASK_DEBUG=true
```

