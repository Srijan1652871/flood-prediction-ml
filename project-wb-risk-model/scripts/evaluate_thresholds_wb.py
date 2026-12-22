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