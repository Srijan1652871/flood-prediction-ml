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