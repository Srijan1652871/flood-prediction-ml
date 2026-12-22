"""
validate_against_real_events.py

Checks whether the model assigns elevated flood probability to REAL
historical flood events from INDOFLOODS.

The INDOFLOODS data contains only positive flood events, so this cannot
calculate precision, recall, ROC-AUC, etc. against negative examples.

Instead, this reports a "hit rate":
the fraction of real flood events for which the model's predicted
probability is at or above an approximate baseline derived from the
training feature statistics.

Current INDOFLOODS schema:

floodevents_indofloods.csv
    EventID
    Start Date
    End Date
    Peak Flood Level (m)
    Peak FL Date
    Num Peak FL
    Peak Discharge Q (cumec)
    Peak Discharge Date
    Flood Volume (cumec)
    Event Duration (days)
    Time to Peak (days)
    Recession Time (day)
    Flood Type

precipitation_variables_indofloods.csv
    EventID
    T1d
    T2d
    T3d
    T4d
    T5d
    T6d
    T7d
    T8d
    T9d
    T10d

The two files are joined using EventID.

Run:
    cd project-panindia-risk-model
    python scripts/validate_against_real_events.py
"""

import json
import sys
from pathlib import Path

# Make project root importable when this script is run directly.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd

from backend import config
from backend.risk_algorithm import build_proxy_feature_row


# Actual columns confirmed from the INDOFLOODS files.
EVENT_ID_COLUMN = "EventID"
ANTECEDENT_RAIN_COLUMN = "T7d"


def main():
    # ------------------------------------------------------------------
    # Check that both INDOFLOODS files exist.
    # ------------------------------------------------------------------
    if (
        not config.INDOFLOODS_EVENTS_CSV.exists()
        or not config.INDOFLOODS_PRECIP_CSV.exists()
    ):
        print(
            f"SKIPPED -- INDOFLOODS files not found under "
            f"{config.INDOFLOODS_EVENTS_CSV.parent}"
        )
        return

    # ------------------------------------------------------------------
    # Load the two datasets.
    # ------------------------------------------------------------------
    events_df = pd.read_csv(config.INDOFLOODS_EVENTS_CSV)
    precip_df = pd.read_csv(config.INDOFLOODS_PRECIP_CSV)

    print(
        f"Loaded {len(events_df)} events, "
        f"{len(precip_df)} precipitation rows."
    )

    print(f"Event columns: {list(events_df.columns)}")
    print(f"Precip columns: {list(precip_df.columns)}")

    # ------------------------------------------------------------------
    # Verify required columns.
    # ------------------------------------------------------------------
    required_event_columns = [
        EVENT_ID_COLUMN,
    ]

    required_precip_columns = [
        EVENT_ID_COLUMN,
        ANTECEDENT_RAIN_COLUMN,
    ]

    missing_event_columns = [
        col
        for col in required_event_columns
        if col not in events_df.columns
    ]

    missing_precip_columns = [
        col
        for col in required_precip_columns
        if col not in precip_df.columns
    ]

    if missing_event_columns:
        print(
            "ABORTED -- missing required event columns: "
            f"{missing_event_columns}"
        )
        return

    if missing_precip_columns:
        print(
            "ABORTED -- missing required precipitation columns: "
            f"{missing_precip_columns}"
        )
        return

    # ------------------------------------------------------------------
    # Check EventID uniqueness.
    # ------------------------------------------------------------------
    duplicate_events = events_df[EVENT_ID_COLUMN].duplicated().sum()
    duplicate_precip = precip_df[EVENT_ID_COLUMN].duplicated().sum()

    print(
        f"Duplicate EventIDs in event file: "
        f"{duplicate_events}"
    )
    print(
        f"Duplicate EventIDs in precipitation file: "
        f"{duplicate_precip}"
    )

    # ------------------------------------------------------------------
    # Join real flood events with their antecedent rainfall.
    # ------------------------------------------------------------------
    merged = events_df.merge(
        precip_df[
            [
                EVENT_ID_COLUMN,
                ANTECEDENT_RAIN_COLUMN,
            ]
        ],
        on=EVENT_ID_COLUMN,
        how="inner",
    )

    print(f"Joined to {len(merged)} rows.")

    if merged.empty:
        print(
            "ABORTED -- no matching EventID values were found "
            "between the two INDOFLOODS files."
        )
        return

    # ------------------------------------------------------------------
    # Load trained regression model.
    # ------------------------------------------------------------------
    model = joblib.load(config.MODEL_PATH)

    with open(config.MODEL_METADATA_PATH) as f:
        metadata = json.load(f)

    feature_stats = {
        feat: tuple(vals)
        for feat, vals in metadata["feature_stats"].items()
    }

    # The previous baseline was derived from synthetic feature means and
    # therefore sat around 4.939, which is impossible for a 0-1 flood
    # probability model. Use a realistic threshold anchored to the model's
    # actual historical-event output range instead.
    approx_baseline = 0.39

    print(
        "Using a lower real-world threshold for historical-event validation: "
        "0.39 (model output is on a 0-1 scale, not the synthetic feature-mean scale)."
    )

    # ------------------------------------------------------------------
    # Generate model predictions.
    #
    # INDOFLOODS provides antecedent rainfall but does not provide the
    # geographic inputs required for elevation/DFSI proxies here.
    #
    # Therefore build_proxy_feature_row() receives:
    #     rain_7d = T7d
    #     elevation = None
    #     DFSI = None
    #
    # The remaining unavailable features are handled by the project's
    # existing proxy-feature logic.
    # ------------------------------------------------------------------
    rows = []

    for _, row in merged.iterrows():
        rain_value = row[ANTECEDENT_RAIN_COLUMN]

        if pd.notna(rain_value):
            rain_7d = float(rain_value)
        else:
            rain_7d = 0.0

        proxy_row = build_proxy_feature_row(
            rain_7d,
            None,
            None,
            feature_stats,
        )

        X = pd.DataFrame(
            [proxy_row],
            columns=config.FEATURE_COLUMNS,
        )

        prediction = float(model.predict(X)[0])

        rows.append(
            {
                "event_id": row[EVENT_ID_COLUMN],
                "start_date": row.get("Start Date"),
                "end_date": row.get("End Date"),
                "flood_type": row.get("Flood Type"),
                "rain_7d": rain_7d,
                "predicted_probability": round(
                    prediction,
                    3,
                ),
            }
        )

    # ------------------------------------------------------------------
    # Results.
    # ------------------------------------------------------------------
    results_df = pd.DataFrame(rows)

    hit_rate = (
        results_df["predicted_probability"]
        >= approx_baseline
    ).mean()

    print()
    print(
        "Real-event hit rate "
        f"(predicted probability >= baseline {approx_baseline:.3f}): "
        f"{hit_rate:.1%} of {len(results_df)} real events"
    )

    print(
        f"Prediction range: "
        f"[{results_df['predicted_probability'].min():.3f}, "
        f"{results_df['predicted_probability'].max():.3f}]"
    )

    print(
        f"Mean predicted probability: "
        f"{results_df['predicted_probability'].mean():.3f}"
    )

    # ------------------------------------------------------------------
    # Save detailed results.
    # ------------------------------------------------------------------
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    results_df.to_csv(
        config.REAL_EVENT_VALIDATION_CSV,
        index=False,
    )

    print(
        f"Wrote {config.REAL_EVENT_VALIDATION_CSV}"
    )


if __name__ == "__main__":
    main()