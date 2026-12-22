"""
test_medinipur_2021.py

Historical unseen-year test for Paschim Medinipur and Purba Medinipur 2021.

Training data:
    2018-2020 only

Test data:
    Paschim Medinipur, 2021
    Purba Medinipur, 2021

Purpose:
    Check whether a model trained without seeing any 2021 labels
    identifies the 2021 flood labels for the two Medinipur districts.

This is diagnostic only.
It does NOT modify the production model.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from backend import config
from backend.utils.district_lookup import DistrictLookup


def build_district_encoder(district_lookup):
    """Build the same deterministic district encoder used by training."""

    district_names = district_lookup.all_district_names()

    return {
        name: i
        for i, name in enumerate(district_names)
    }


def main():

    print("=" * 70)
    print("MEDINIPUR 2021 UNSEEN-YEAR TEST")
    print("=" * 70)

    # ---------------------------------------------------------
    # Load labels
    # ---------------------------------------------------------

    if not config.ENRICHED_LABELS_CSV.exists():
        raise FileNotFoundError(
            f"Training labels not found: "
            f"{config.ENRICHED_LABELS_CSV}"
        )

    df = pd.read_csv(
        config.ENRICHED_LABELS_CSV
    )

    print(
        f"\nLoaded {len(df)} total rows."
    )

    # ---------------------------------------------------------
    # District encoder
    # ---------------------------------------------------------

    district_lookup = DistrictLookup()

    district_to_code = build_district_encoder(
        district_lookup
    )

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
            f"Unknown districts: {unknown}"
        )

    # ---------------------------------------------------------
    # TRAIN ONLY ON 2018-2020
    # ---------------------------------------------------------

    train_df = df[
        df["year"].between(2018, 2020)
    ].copy()

    # ---------------------------------------------------------
    # TEST ONLY PASCHIM MEDINIPUR + PURBA MEDINIPUR 2021
    # ---------------------------------------------------------

    test_df = df[
        (df["year"] == 2021)
        &
        (
            df["district"].str.lower().isin(
                [
                    "paschim medinipur",
                    "purba medinipur",
                ]
            )
        )
    ].copy()

    if test_df.empty:
        raise RuntimeError(
            "No Paschim Medinipur or Purba Medinipur "
            "2021 rows found."
        )

    print(
        f"\nTraining rows: {len(train_df)}"
    )

    print(
        f"Training positive rows: "
        f"{int(train_df['flood'].sum())}"
    )

    print(
        f"Test rows: {len(test_df)}"
    )

    print(
        f"Actual 2021 Medinipur flood rows: "
        f"{int(test_df['flood'].sum())}"
    )

    # ---------------------------------------------------------
    # Train model
    # ---------------------------------------------------------

    X_train = train_df[
        config.FEATURE_COLUMNS
    ]

    y_train = train_df[
        "flood"
    ]

    X_test = test_df[
        config.FEATURE_COLUMNS
    ]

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

    # ---------------------------------------------------------
    # Predict 2021 Medinipur districts
    # ---------------------------------------------------------

    probabilities = model.predict_proba(
        X_test
    )[:, 1]

    predictions = (
        probabilities >= 0.50
    ).astype(int)

    test_df = test_df.copy()

    test_df["predicted_probability"] = probabilities

    test_df["predicted_flood"] = predictions

    # ---------------------------------------------------------
    # Print detailed results
    # ---------------------------------------------------------

    print(
        "\n" + "=" * 70
    )

    print(
        "MEDINIPUR 2021 RESULTS"
    )

    print(
        "=" * 70
    )

    print(
        test_df[
            [
                "district",
                "year",
                "month",
                "flood",
                "predicted_probability",
                "predicted_flood",
            ]
        ]
        .sort_values(
            ["district", "month"]
        )
        .to_string(index=False)
    )

    # ---------------------------------------------------------
    # District-level interpretation
    # ---------------------------------------------------------

    print(
        "\n" + "=" * 70
    )

    print(
        "DISTRICT-LEVEL INTERPRETATION"
    )

    print(
        "=" * 70
    )

    for district in [
        "Paschim Medinipur",
        "Purba Medinipur",
    ]:

        district_df = test_df[
            test_df["district"].str.lower()
            == district.lower()
        ].copy()

        if district_df.empty:
            print(
                f"\nWARNING: No rows found for {district}"
            )
            continue

        actual_flood = (
            district_df["flood"] == 1
        ).any()

        predicted_flood = (
            district_df["predicted_flood"] == 1
        ).any()

        maximum_probability = (
            district_df[
                "predicted_probability"
            ].max()
        )

        actual_flood_months = (
            district_df.loc[
                district_df["flood"] == 1,
                "month"
            ]
            .tolist()
        )

        predicted_flood_months = (
            district_df.loc[
                district_df["predicted_flood"] == 1,
                "month"
            ]
            .tolist()
        )

        print(
            f"\n{district}"
        )

        print(
            "-" * len(district)
        )

        print(
            f"Actual 2021 flood label: "
            f"{'YES' if actual_flood else 'NO'}"
        )

        print(
            f"Actual flood months: "
            f"{actual_flood_months if actual_flood_months else 'None'}"
        )

        print(
            f"Maximum predicted probability: "
            f"{maximum_probability:.4f} "
            f"({maximum_probability * 100:.2f}%)"
        )

        print(
            f"Predicted flood at 0.50 threshold: "
            f"{'YES' if predicted_flood else 'NO'}"
        )

        print(
            f"Predicted flood months: "
            f"{predicted_flood_months if predicted_flood_months else 'None'}"
        )

        if actual_flood and predicted_flood:

            print(
                "\nRESULT: CORRECT"
            )

            print(
                "The model trained only on 2018-2020 "
                "identified the district as flood-affected "
                "in the unseen year 2021."
            )

        elif actual_flood and not predicted_flood:

            print(
                "\nRESULT: MISSED"
            )

            print(
                "The district is labelled as flood-affected "
                "in 2021, but the model did not cross "
                "the 0.50 classification threshold."
            )

        elif not actual_flood and predicted_flood:

            print(
                "\nRESULT: FALSE POSITIVE"
            )

            print(
                "The model predicted a flood, but the "
                "2021 district label is negative."
            )

        else:

            print(
                "\nRESULT: CORRECT NEGATIVE"
            )

            print(
                "The model did not predict a flood and "
                "the 2021 district label is negative."
            )

    # ---------------------------------------------------------
    # NOTE
    # ---------------------------------------------------------

    print(
        "\n" + "=" * 70
    )

    print(
        "NOTE:"
    )

    print(
        "This test evaluates unseen-year generalization."
    )

    print(
        "The model is trained only on 2018-2020 "
        "and tested on 2021."
    )

    print(
        "The actual flood label comes from the current "
        "raster-derived project labels."
    )

    print(
        "It does not claim to predict the exact "
        "date or month of the historical flood."
    )


if __name__ == "__main__":
    main()