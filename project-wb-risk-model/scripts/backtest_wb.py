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