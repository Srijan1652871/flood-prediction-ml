"""
diagnose_2025_thresholds.py

Read-only diagnostic for the trained WB flood model.

This script intentionally uses the EXACT same 2025 holdout
construction as validate_wb_model.py.

It does NOT:
- retrain the model
- change the model
- change the production threshold
- modify labels
- modify any data

It only examines how the already-trained model probabilities
behave at different probability thresholds.

Run:
    python scripts/diagnose_2025_thresholds.py
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent),
)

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


# -------------------------------------------------------------
# SAME HELPER AS validate_wb_model.py
# -------------------------------------------------------------

def _monthly_total_2025(
    rainfall_lookup,
    lat,
    lon,
    month,
):
    """
    Calculate rainfall total for the first 28 days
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


# -------------------------------------------------------------
# BUILD EXACT SAME 2025 HOLDOUT
# -------------------------------------------------------------

def build_2025_holdout(
    encoders,
    district_lookup,
    rainfall_lookup,
    elevation_lookup,
):
    """
    Build the exact same 100-row 2025 holdout used by
    validate_wb_model.py.

    20 districts x 5 monsoon months = 100 rows.
    """

    year = config.HOLDOUT_YEAR

    rows = []

    district_names = (
        district_lookup.all_district_names()
    )

    centroids = (
        district_lookup.all_district_centroids()
    )

    print(
        f"\nBuilding independent {year} holdout..."
    )

    with read_year_tif(year) as tif_dataset:

        for district in district_names:

            # -------------------------------------------------
            # Same district encoding logic
            # -------------------------------------------------

            district_code = (
                encoders["district_to_code"]
                .get(district)
            )

            if district_code is None:
                continue

            # -------------------------------------------------
            # Same geometry lookup
            # -------------------------------------------------

            geom = district_lookup.gdf[
                district_lookup.gdf[
                    district_lookup.district_col
                ] == district
            ].geometry.iloc[0]

            # -------------------------------------------------
            # SAME CANONICAL FLOOD FRACTION
            # -------------------------------------------------

            flood_fraction = (
                district_flood_fraction(
                    tif_dataset,
                    geom,
                )
            )

            flooded_this_year = (
                flood_fraction
                >= config.FLOOD_PIXEL_THRESHOLD
            )

            # -------------------------------------------------
            # Same centroid
            # -------------------------------------------------

            lat, lon = centroids[district]

            # -------------------------------------------------
            # Same peak rainfall month calculation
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
            # Same static features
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
            # Same 5 monthly rows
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

    return pd.DataFrame(rows)


# -------------------------------------------------------------
# MAIN
# -------------------------------------------------------------

def main():

    print("=" * 70)
    print("2025 FLOOD MODEL THRESHOLD DIAGNOSTIC")
    print("=" * 70)

    # ---------------------------------------------------------
    # 1. Load model
    # ---------------------------------------------------------

    print("\nLoading model + encoders...")

    model = joblib.load(
        config.MODEL_PATH
    )

    encoders = joblib.load(
        config.ENCODERS_PATH
    )

    # ---------------------------------------------------------
    # 2. Load utilities
    # ---------------------------------------------------------

    print(
        "Loading WB shapefile + rainfall + elevation..."
    )

    district_lookup = DistrictLookup()

    rainfall_lookup = RainfallLookup()

    elevation_lookup = ElevationLookup()

    # ---------------------------------------------------------
    # 3. Build EXACT validation holdout
    # ---------------------------------------------------------

    holdout_df = build_2025_holdout(
        encoders,
        district_lookup,
        rainfall_lookup,
        elevation_lookup,
    )

    print("\n" + "=" * 70)
    print("HOLDOUT SUMMARY")
    print("=" * 70)

    print(
        f"Rows:              {len(holdout_df)}"
    )

    print(
        f"Positive rows:     "
        f"{holdout_df['true_label'].sum()}"
    )

    print(
        f"Negative rows:     "
        f"{(holdout_df['true_label'] == 0).sum()}"
    )

    print(
        f"Positive rate:     "
        f"{holdout_df['true_label'].mean():.4f}"
    )

    print(
        f"Flood threshold:   "
        f"{config.FLOOD_PIXEL_THRESHOLD}"
    )

    # ---------------------------------------------------------
    # 4. Predict probabilities
    # ---------------------------------------------------------

    X_holdout = holdout_df[
        config.FEATURE_COLUMNS
    ]

    if not hasattr(
        model,
        "predict_proba",
    ):
        print(
            "\nERROR: Model does not support "
            "predict_proba()."
        )
        return

    probabilities = (
        model.predict_proba(
            X_holdout
        )[:, 1]
    )

    holdout_df[
        "predicted_probability"
    ] = probabilities

    y_true = (
        holdout_df["true_label"]
    )

    # ---------------------------------------------------------
    # 5. Overall probability distribution
    # ---------------------------------------------------------

    print("\n" + "=" * 70)
    print("PROBABILITY DISTRIBUTION")
    print("=" * 70)

    print(
        f"Minimum probability: "
        f"{probabilities.min():.4f}"
    )

    print(
        f"Maximum probability: "
        f"{probabilities.max():.4f}"
    )

    print(
        f"Mean probability:    "
        f"{probabilities.mean():.4f}"
    )

    print(
        f"Median probability:  "
        f"{pd.Series(probabilities).median():.4f}"
    )

    # ---------------------------------------------------------
    # 6. Threshold analysis
    # ---------------------------------------------------------

    thresholds = [
        0.01,
        0.02,
        0.03,
        0.05,
        0.07,
        0.10,
        0.15,
        0.20,
        0.25,
        0.50,
    ]

    results = []

    print("\n" + "=" * 70)
    print("THRESHOLD ANALYSIS")
    print("=" * 70)

    print(
        "\n"
        "Threshold | Accuracy | Precision | Recall | F1 "
        "| TP | FP | FN | TN"
    )

    print("-" * 70)

    for threshold in thresholds:

        y_pred = (
            probabilities >= threshold
        ).astype(int)

        accuracy = accuracy_score(
            y_true,
            y_pred,
        )

        precision = precision_score(
            y_true,
            y_pred,
            zero_division=0,
        )

        recall = recall_score(
            y_true,
            y_pred,
            zero_division=0,
        )

        f1 = f1_score(
            y_true,
            y_pred,
            zero_division=0,
        )

        cm = confusion_matrix(
            y_true,
            y_pred,
            labels=[0, 1],
        )

        tn, fp, fn, tp = (
            cm.ravel()
        )

        print(
            f"{threshold:9.2f} | "
            f"{accuracy:8.4f} | "
            f"{precision:9.4f} | "
            f"{recall:6.4f} | "
            f"{f1:6.4f} | "
            f"{tp:2d} | "
            f"{fp:2d} | "
            f"{fn:2d} | "
            f"{tn:2d}"
        )

        results.append(
            {
                "threshold": threshold,
                "accuracy": accuracy,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "TP": int(tp),
                "FP": int(fp),
                "FN": int(fn),
                "TN": int(tn),
            }
        )

    # ---------------------------------------------------------
    # 7. Actual positive rows
    # ---------------------------------------------------------

    print("\n" + "=" * 70)
    print("ACTUAL 2025 POSITIVE ROWS")
    print("=" * 70)

    positive_df = (
        holdout_df[
            holdout_df["true_label"] == 1
        ]
        .sort_values(
            "predicted_probability",
            ascending=False,
        )
    )

    positive_columns = [
        "district",
        "month",
        "flood_fraction",
        "peak_month",
        "predicted_probability",
        "rain_lag_t1",
        "rain_lag_t3",
        "rain_lag_t7",
        "rain_sum_3d",
        "rain_sum_7d",
        "rain_sum_14d",
    ]

    print(
        positive_df[
            positive_columns
        ].to_string(
            index=False
        )
    )

    # ---------------------------------------------------------
    # 8. Highest-probability negative rows
    # ---------------------------------------------------------

    print("\n" + "=" * 70)
    print(
        "HIGHEST-PROBABILITY NEGATIVE ROWS"
    )
    print("=" * 70)

    negative_df = (
        holdout_df[
            holdout_df["true_label"] == 0
        ]
        .sort_values(
            "predicted_probability",
            ascending=False,
        )
        .head(15)
    )

    negative_columns = [
        "district",
        "month",
        "predicted_probability",
        "rain_lag_t1",
        "rain_lag_t3",
        "rain_lag_t7",
        "rain_sum_3d",
        "rain_sum_7d",
        "rain_sum_14d",
    ]

    print(
        negative_df[
            negative_columns
        ].to_string(
            index=False
        )
    )

    # ---------------------------------------------------------
    # 9. Highest probabilities overall
    # ---------------------------------------------------------

    print("\n" + "=" * 70)
    print(
        "TOP 20 HOLDOUT PROBABILITIES"
    )
    print("=" * 70)

    top_df = (
        holdout_df
        .sort_values(
            "predicted_probability",
            ascending=False,
        )
        .head(20)
    )

    top_columns = [
        "district",
        "month",
        "predicted_probability",
        "true_label",
        "flood_fraction",
        "peak_month",
    ]

    print(
        top_df[
            top_columns
        ].to_string(
            index=False
        )
    )

    # ---------------------------------------------------------
    # 10. Save diagnostic CSV
    # ---------------------------------------------------------

    config.REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    threshold_path = (
        config.REPORTS_DIR
        / "diagnose_2025_thresholds.csv"
    )

    threshold_df = pd.DataFrame(
        results
    )

    threshold_df.to_csv(
        threshold_path,
        index=False,
    )

    detailed_path = (
        config.REPORTS_DIR
        / "diagnose_2025_thresholds_rows.csv"
    )

    holdout_df.to_csv(
        detailed_path,
        index=False,
    )

    print("\n" + "=" * 70)
    print("FILES WRITTEN")
    print("=" * 70)

    print(
        f"Threshold results: {threshold_path}"
    )

    print(
        f"Detailed rows:     {detailed_path}"
    )

    print("\nDiagnostic complete.")
    print(
        "No model, labels, configuration, "
        "or production files were modified."
    )


if __name__ == "__main__":
    main()