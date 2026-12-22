"""
Diagnose the WB flood model's feature and label separation.

ANALYSIS ONLY.

This script does NOT modify:
- the trained model
- historical labels
- backend/config.py
- thresholds
- the 2025 holdout

It examines:
1. Historical label distribution
2. All historical positive rows
3. Positive vs negative feature distributions
4. Rainfall feature separation
5. Positive labels by district
6. Positive labels by month
7. Positive district-year combinations
8. Current model feature importance
9. Detailed rainfall patterns
10. Positive values vs negative percentiles

Reports are written to:
    reports/
"""


# =====================================================================
# IMPORTS
# =====================================================================

from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd


# =====================================================================
# PROJECT ROOT / PYTHON PATH
# =====================================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from backend import config


# =====================================================================
# FILE PATHS
# =====================================================================

LABELS_PATH = (
    PROJECT_ROOT
    / "data"
    / "generated"
    / "wb_flood_labels_2018_2024_enriched.csv"
)

REPORT_DIR = PROJECT_ROOT / "reports"


# =====================================================================
# CSV COLUMNS
# =====================================================================

# These are the columns that actually exist in the historical
# labels CSV.

LABEL_COLUMNS = [
    "district",
    "year",
    "month",
    "dfsi_score",
    "rain_lag_t1",
    "rain_lag_t3",
    "rain_lag_t7",
    "rain_sum_3d",
    "rain_sum_7d",
    "rain_sum_14d",
    "flood",
    "elevation",
]


# =====================================================================
# MODEL FEATURES
# =====================================================================

# These are the features used by the trained model.

MODEL_FEATURES = [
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
]


# Features that can be directly compared between positive and negative
# rows in the CSV.

CONTINUOUS_FEATURES = [
    "elevation",
    "dfsi_score",
    "rain_lag_t1",
    "rain_lag_t3",
    "rain_lag_t7",
    "rain_sum_3d",
    "rain_sum_7d",
    "rain_sum_14d",
]


RAINFALL_FEATURES = [
    "rain_lag_t1",
    "rain_lag_t3",
    "rain_lag_t7",
    "rain_sum_3d",
    "rain_sum_7d",
    "rain_sum_14d",
]


# =====================================================================
# HELPER FUNCTIONS
# =====================================================================

def print_header(title):
    """Print a section header."""

    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


def safe_mean(series):
    if len(series) == 0:
        return float("nan")

    return float(series.mean())


def safe_median(series):
    if len(series) == 0:
        return float("nan")

    return float(series.median())


def safe_min(series):
    if len(series) == 0:
        return float("nan")

    return float(series.min())


def safe_max(series):
    if len(series) == 0:
        return float("nan")

    return float(series.max())


def standardized_difference(
    positive_values,
    negative_values,
):
    """
    Calculate standardized mean difference using pooled
    standard deviation.

    Descriptive only.
    It is NOT used for feature selection.
    """

    if (
        len(positive_values) == 0
        or len(negative_values) == 0
    ):
        return float("nan")

    positive_std = positive_values.std(
        ddof=1
    )

    negative_std = negative_values.std(
        ddof=1
    )

    positive_mean = positive_values.mean()
    negative_mean = negative_values.mean()

    pooled_variance = (
        (
            (len(positive_values) - 1)
            * positive_std**2
        )
        +
        (
            (len(negative_values) - 1)
            * negative_std**2
        )
    ) / max(
        len(positive_values)
        + len(negative_values)
        - 2,
        1,
    )

    pooled_std = np.sqrt(
        pooled_variance
    )

    if (
        pooled_std == 0
        or np.isnan(pooled_std)
    ):
        return 0.0

    return float(
        (
            positive_mean
            - negative_mean
        )
        / pooled_std
    )


# =====================================================================
# MAIN
# =====================================================================

def main():

    print_header(
        "WB FLOOD MODEL FEATURE + LABEL DIAGNOSTIC"
    )

    print()
    print("ANALYSIS ONLY")

    print(
        "No model, labels, threshold, configuration, "
        "or 2025 holdout will be modified."
    )

    print()
    print(
        f"Project root: {PROJECT_ROOT}"
    )

    # =================================================================
    # 1. LOAD LABELS
    # =================================================================

    print_header(
        "1. LOADING HISTORICAL LABELS"
    )

    print(
        f"Labels file: {LABELS_PATH}"
    )

    if not LABELS_PATH.exists():

        raise FileNotFoundError(
            "\nHistorical labels file was not found:\n"
            f"{LABELS_PATH}"
        )

    df = pd.read_csv(
        LABELS_PATH
    )

    print(
        f"Rows loaded: {len(df)}"
    )

    print()
    print("Columns:")
    print(
        df.columns.tolist()
    )

    missing_columns = [
        column
        for column in LABEL_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:

        raise RuntimeError(
            "\nThe labels CSV is missing "
            "these expected columns:\n"
            f"{missing_columns}"
        )

    print()
    print(
        "All expected historical label "
        "columns are present."
    )

    # =================================================================
    # 2. LABEL DISTRIBUTION
    # =================================================================

    print_header(
        "2. LABEL DISTRIBUTION"
    )

    positive = df[
        df["flood"] == 1
    ].copy()

    negative = df[
        df["flood"] == 0
    ].copy()

    total_count = len(df)
    positive_count = len(positive)
    negative_count = len(negative)

    positive_rate = (
        positive_count / total_count
        if total_count > 0
        else 0
    )

    print(
        f"Total rows      : {total_count}"
    )

    print(
        f"Positive rows   : {positive_count}"
    )

    print(
        f"Negative rows   : {negative_count}"
    )

    print(
        f"Positive rate   : {positive_rate:.4f}"
    )

    print()
    print(
        "Positive rows by year:"
    )

    print(
        positive["year"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print()
    print(
        "Positive rows by month:"
    )

    print(
        positive["month"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    # =================================================================
    # 3. ALL POSITIVE ROWS
    # =================================================================

    print_header(
        "3. ALL HISTORICAL POSITIVE ROWS"
    )

    positive_columns = [
        "district",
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
        "flood",
    ]

    positive_display = (
        positive[
            positive_columns
        ]
        .sort_values(
            [
                "year",
                "month",
                "district",
            ]
        )
    )

    print(
        positive_display.to_string(
            index=False
        )
    )

    # =================================================================
    # 4. POSITIVE VS NEGATIVE FEATURE DISTRIBUTIONS
    # =================================================================

    print_header(
        "4. POSITIVE VS NEGATIVE FEATURE DISTRIBUTIONS"
    )

    comparison_rows = []

    for feature in CONTINUOUS_FEATURES:

        positive_values = pd.to_numeric(
            positive[feature],
            errors="coerce",
        ).dropna()

        negative_values = pd.to_numeric(
            negative[feature],
            errors="coerce",
        ).dropna()

        positive_mean = safe_mean(
            positive_values
        )

        negative_mean = safe_mean(
            negative_values
        )

        positive_median = safe_median(
            positive_values
        )

        negative_median = safe_median(
            negative_values
        )

        positive_min = safe_min(
            positive_values
        )

        negative_min = safe_min(
            negative_values
        )

        positive_max = safe_max(
            positive_values
        )

        negative_max = safe_max(
            negative_values
        )

        mean_difference = (
            positive_mean
            - negative_mean
        )

        standardized_diff = (
            standardized_difference(
                positive_values,
                negative_values,
            )
        )

        comparison_rows.append({
            "feature": feature,
            "positive_mean":
                positive_mean,
            "negative_mean":
                negative_mean,
            "positive_median":
                positive_median,
            "negative_median":
                negative_median,
            "positive_min":
                positive_min,
            "negative_min":
                negative_min,
            "positive_max":
                positive_max,
            "negative_max":
                negative_max,
            "mean_difference":
                mean_difference,
            "standardized_difference":
                standardized_diff,
        })

    feature_comparison = pd.DataFrame(
        comparison_rows
    )

    print(
        feature_comparison.to_string(
            index=False,
            float_format=lambda value:
                f"{value:.4f}",
        )
    )

    # =================================================================
    # 5. RAINFALL FEATURE COMPARISON
    # =================================================================

    print_header(
        "5. RAINFALL FEATURE COMPARISON"
    )

    rainfall_rows = []

    for feature in RAINFALL_FEATURES:

        positive_values = pd.to_numeric(
            positive[feature],
            errors="coerce",
        ).dropna()

        negative_values = pd.to_numeric(
            negative[feature],
            errors="coerce",
        ).dropna()

        rainfall_rows.append({
            "feature": feature,
            "positive_mean":
                safe_mean(
                    positive_values
                ),
            "negative_mean":
                safe_mean(
                    negative_values
                ),
            "positive_median":
                safe_median(
                    positive_values
                ),
            "negative_median":
                safe_median(
                    negative_values
                ),
            "positive_max":
                safe_max(
                    positive_values
                ),
            "negative_max":
                safe_max(
                    negative_values
                ),
        })

    rainfall_comparison = pd.DataFrame(
        rainfall_rows
    )

    print(
        rainfall_comparison.to_string(
            index=False,
            float_format=lambda value:
                f"{value:.4f}",
        )
    )

    # =================================================================
    # 6. POSITIVE LABELS BY DISTRICT
    # =================================================================

    print_header(
        "6. POSITIVE LABELS BY DISTRICT"
    )

    district_counts = (
        positive["district"]
        .value_counts()
        .rename("positive_count")
        .reset_index()
    )

    district_counts.columns = [
        "district",
        "positive_count",
    ]

    print(
        district_counts.to_string(
            index=False
        )
    )

    # =================================================================
    # 7. POSITIVE LABELS BY MONTH
    # =================================================================

    print_header(
        "7. POSITIVE LABELS BY MONTH"
    )

    month_counts = (
        positive["month"]
        .value_counts()
        .sort_index()
        .rename("positive_count")
    )

    print(
        month_counts.to_string()
    )

    # =================================================================
    # 8. POSITIVE DISTRICT-YEAR COMBINATIONS
    # =================================================================

    print_header(
        "8. POSITIVE DISTRICT-YEAR COMBINATIONS"
    )

    district_year = (
        positive[
            [
                "district",
                "year",
                "month",
            ]
        ]
        .sort_values(
            [
                "year",
                "district",
            ]
        )
    )

    print(
        district_year.to_string(
            index=False
        )
    )

    # =================================================================
    # 9. CURRENT MODEL FEATURE IMPORTANCE
    # =================================================================

    print_header(
        "9. CURRENT MODEL FEATURE IMPORTANCE"
    )

    model_path = Path(
        config.MODEL_PATH
    )

    print(
        f"Model path: {model_path}"
    )

    if not model_path.exists():

        print(
            "Model file was not found."
        )

    else:

        model = joblib.load(
            model_path
        )

        if hasattr(
            model,
            "feature_importances_",
        ):

            importance = pd.DataFrame({
                "feature":
                    MODEL_FEATURES,
                "importance":
                    model.feature_importances_,
            })

            importance = (
                importance
                .sort_values(
                    "importance",
                    ascending=False,
                )
                .reset_index(
                    drop=True
                )
            )

            print(
                importance.to_string(
                    index=False,
                    float_format=lambda value:
                        f"{value:.6f}",
                )
            )

        else:

            print(
                "The loaded model does not "
                "expose feature_importances_."
            )

    # =================================================================
    # 10. POSITIVE ROWS — RAINFALL DETAILS
    # =================================================================

    print_header(
        "10. POSITIVE ROWS — RAINFALL FEATURE DETAILS"
    )

    rainfall_display_columns = [
        "district",
        "year",
        "month",
        "rain_lag_t1",
        "rain_lag_t3",
        "rain_lag_t7",
        "rain_sum_3d",
        "rain_sum_7d",
        "rain_sum_14d",
    ]

    positive_rainfall = (
        positive[
            rainfall_display_columns
        ]
        .sort_values(
            [
                "year",
                "month",
            ]
        )
    )

    print(
        positive_rainfall.to_string(
            index=False
        )
    )

    # =================================================================
    # 11. POSITIVE VALUES VS NEGATIVE PERCENTILES
    # =================================================================

    print_header(
        "11. POSITIVE VALUES VS NEGATIVE PERCENTILES"
    )

    percentile_rows = []

    for feature in RAINFALL_FEATURES:

        positive_values = pd.to_numeric(
            positive[feature],
            errors="coerce",
        ).dropna()

        negative_values = pd.to_numeric(
            negative[feature],
            errors="coerce",
        ).dropna()

        percentile_rows.append({
            "feature":
                feature,

            "negative_p25":
                negative_values.quantile(
                    0.25
                ),

            "negative_p50":
                negative_values.quantile(
                    0.50
                ),

            "negative_p75":
                negative_values.quantile(
                    0.75
                ),

            "negative_p90":
                negative_values.quantile(
                    0.90
                ),

            "negative_p95":
                negative_values.quantile(
                    0.95
                ),

            "positive_median":
                safe_median(
                    positive_values
                ),

            "positive_max":
                safe_max(
                    positive_values
                ),
        })

    percentile_df = pd.DataFrame(
        percentile_rows
    )

    print(
        percentile_df.to_string(
            index=False,
            float_format=lambda value:
                f"{value:.4f}",
        )
    )

    # =================================================================
    # 12. SAVE REPORTS
    # =================================================================

    print_header(
        "12. WRITING DIAGNOSTIC REPORTS"
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    feature_report_path = (
        REPORT_DIR
        / "feature_label_diagnostic.csv"
    )

    rainfall_report_path = (
        REPORT_DIR
        / "rainfall_feature_diagnostic.csv"
    )

    percentile_report_path = (
        REPORT_DIR
        / "rainfall_percentile_diagnostic.csv"
    )

    positive_report_path = (
        REPORT_DIR
        / "historical_positive_rows.csv"
    )

    feature_comparison.to_csv(
        feature_report_path,
        index=False,
    )

    rainfall_comparison.to_csv(
        rainfall_report_path,
        index=False,
    )

    percentile_df.to_csv(
        percentile_report_path,
        index=False,
    )

    positive.to_csv(
        positive_report_path,
        index=False,
    )

    print(
        f"Feature comparison:\n"
        f"{feature_report_path}"
    )

    print()
    print(
        f"Rainfall comparison:\n"
        f"{rainfall_report_path}"
    )

    print()
    print(
        f"Rainfall percentile comparison:\n"
        f"{percentile_report_path}"
    )

    print()
    print(
        f"Historical positive rows:\n"
        f"{positive_report_path}"
    )

    # =================================================================
    # 13. FINAL SUMMARY
    # =================================================================

    print_header(
        "13. DIAGNOSTIC SUMMARY"
    )

    print(
        f"Historical samples  : {total_count}"
    )

    print(
        f"Historical positives: {positive_count}"
    )

    print(
        f"Historical negatives : {negative_count}"
    )

    print(
        f"Historical positive rate: "
        f"{positive_rate:.4f}"
    )

    print()
    print(
        "This diagnostic is descriptive only."
    )

    print(
        "It does not select a threshold."
    )

    print(
        "It does not change the model."
    )

    print(
        "It does not use the 2025 holdout."
    )

    print()
    print(
        "Diagnostic completed successfully."
    )


# =====================================================================
# ENTRY POINT
# =====================================================================

if __name__ == "__main__":
    main()