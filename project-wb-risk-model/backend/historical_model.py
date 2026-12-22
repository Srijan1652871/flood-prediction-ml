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