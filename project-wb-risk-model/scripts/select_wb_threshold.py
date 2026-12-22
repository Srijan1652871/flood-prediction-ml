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