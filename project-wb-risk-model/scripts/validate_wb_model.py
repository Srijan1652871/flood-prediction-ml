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