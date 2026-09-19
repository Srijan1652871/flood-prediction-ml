# scripts/validate_models.py
# ============================================================
# Model validation against real West Bengal flood events.
#
# Event 1: October 2023 — Sikkim GLOF → North Bengal
#   Expected flood=1: Jalpaiguri, Cooch Behar,
#                     Alipurduar, Darjeeling
#
# Event 2: September 2024 — BoB depression → 13 WB districts
#   Expected flood=1: Howrah, Hooghly, Paschim Medinipur,
#     Purba Medinipur, Murshidabad, Nadia, North 24 Parganas,
#     Bankura, Birbhum, Jhargram, Purba Bardhaman,
#     South 24 Parganas, Kolkata
#
# Input:   models/model_wb_districts_v1.pkl
#          models/label_encoders_wb.pkl
#          data/ml_training/wb_flood_labels_2018_2024.csv
# Output:  reports/validation_report.txt  (+ printed to console)
# Run:     python scripts/validate_models.py
# ============================================================

import os
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    precision_score, recall_score, f1_score,
    accuracy_score, confusion_matrix
)

os.makedirs("reports", exist_ok=True)

# ── Load model and encoders ───────────────────────────────────
print("Loading WB district model...")
model  = joblib.load("models/model_wb_districts_v1.pkl")
bundle = joblib.load("models/label_encoders_wb.pkl")
le_district  = bundle["district_encoder"]
feature_cols = bundle["feature_cols"]

# ── Load labels ───────────────────────────────────────────────
labels = pd.read_csv("data/ml_training/wb_flood_labels_2018_2024.csv")

# ── Rebuild features using same logic as train_wb_model.py ───
# For validation we use the stored feature values from training
# by loading the full feature matrix that was saved during training
# If you saved feat_df during training, load it here.
# Otherwise, re-run a lightweight version of build_features.

sys.path.insert(0, os.path.abspath("."))

DISTRICT_CENTROIDS = bundle["district_centroids"]

MONTH_REP_DAY = {6:"15", 7:"15", 8:"15", 9:"15", 10:"15"}

# ── Ground truth reference ─────────────────────────────────────
EVENT_1 = {
    "name"     : "October 2023 — Sikkim GLOF → North Bengal flash flood",
    "year"     : 2023, "month": 10,
    "expected_flood1": [
        "Jalpaiguri", "Cooch Behar", "Alipurduar", "Darjeeling"
    ],
    "expected_flood0": [
        "Howrah", "Kolkata", "Bankura", "Murshidabad",
        "Paschim Medinipur", "Hooghly",
    ],
}

EVENT_2 = {
    "name"     : "September 2024 — BoB depression → 13 WB districts",
    "year"     : 2024, "month": 9,
    "expected_flood1": [
        "Howrah", "Hooghly", "Paschim Medinipur", "Purba Medinipur",
        "Murshidabad", "Nadia", "North 24 Parganas", "Bankura",
        "Birbhum", "Jhargram", "Purba Bardhaman",
        "South 24 Parganas", "Kolkata",
    ],
    "expected_flood0": [
        "Darjeeling", "Kalimpong", "Paschim Bardhaman", "Purulia",
    ],
}


def prepare_event_features(year, month):
    """
    Build feature rows for all districts for a given year/month.
    Uses the label data for ground truth flood values.
    """
    from backend.utils.rainfall_lookup  import RainfallLookup
    from backend.utils.elevation_lookup import ElevationLookup
    from backend.utils.district_lookup  import DistrictLookup

    rf_lookup   = RainfallLookup()
    elev_lookup = ElevationLookup("data/terrain/merged/east_india_dem.tif")
    dl_lookup   = DistrictLookup()

    date_str = f"{year}-{month:02d}-{MONTH_REP_DAY[month]}"
    rows     = []

    event_labels = labels[
        (labels["year"] == year) & (labels["month"] == month)
    ]

    for _, row in event_labels.iterrows():
        district = row["district"]
        lat, lon = DISTRICT_CENTROIDS.get(district, (22.57, 88.36))

        try:
            lag = rf_lookup.get_lag_features(date_str, lat, lon)
        except Exception:
            lag = {k: 0.0 for k in [
                "rain_lag_t1","rain_lag_t3","rain_lag_t7",
                "rain_sum_3d","rain_sum_7d","rain_sum_14d"
            ]}

        try:
            elevation = elev_lookup.get(lat, lon)
        except Exception:
            elevation = 50.0

        try:
            info = dl_lookup.get(lat, lon)
            dfsi = info["dfsi"] if info and info["dfsi"] else 8.0
        except Exception:
            dfsi = 8.0

        try:
            dist_enc = le_district.transform([district])[0]
        except ValueError:
            dist_enc = 0

        feat_row = {
            "district"     : district,
            "district_enc" : dist_enc,
            "year"         : year,
            "month"        : month,
            "elevation"    : elevation,
            "dfsi_score"   : dfsi,
            **lag,
            "flood"        : int(row["flood"]),
        }
        rows.append(feat_row)

    elev_lookup.close()
    return pd.DataFrame(rows)


def validate_event(event, df):
    """Run model on event data and print per-district results."""
    year  = event["year"]
    month = event["month"]

    event_df = df[
        (df["year"] == year) & (df["month"] == month)
    ].copy()

    if event_df.empty:
        print(f"  No data found for {year}-{month:02d}")
        return None

    X        = event_df[feature_cols]
    y_true   = event_df["flood"].values
    y_pred   = model.predict(X)
    y_prob   = model.predict_proba(X)[:, 1]

    event_df["predicted"] = y_pred
    event_df["probability"] = y_prob.round(3)

    # ── Overall metrics ───────────────────────────────────────
    acc  = accuracy_score(y_true, y_pred)
    rec  = recall_score(y_true, y_pred, zero_division=0)
    prec = precision_score(y_true, y_pred, zero_division=0)
    f1   = f1_score(y_true, y_pred, zero_division=0)
    cm   = confusion_matrix(y_true, y_pred)

    lines = []
    lines.append("\n" + "=" * 65)
    lines.append(f"EVENT: {event['name']}")
    lines.append("=" * 65)
    lines.append(f"  Accuracy : {acc:.4f}")
    lines.append(f"  Recall   : {rec:.4f}  (target: > 0.75)")
    lines.append(f"  Precision: {prec:.4f}")
    lines.append(f"  F1       : {f1:.4f}")
    lines.append(f"  Confusion Matrix: TN={cm[0][0]} FP={cm[0][1]} "
                 f"FN={cm[1][0]} TP={cm[1][1]}")

    # ── Per-district table ────────────────────────────────────
    lines.append(f"\n  {'District':<25} {'Actual':>8} "
                 f"{'Predicted':>10} {'Prob':>7} {'Status':>8}")
    lines.append("  " + "-" * 65)

    correct = 0
    missed_floods   = []
    false_alarms    = []

    for _, r in event_df.sort_values("district").iterrows():
        actual    = int(r["flood"])
        predicted = int(r["predicted"])
        prob      = r["probability"]
        match     = actual == predicted

        if match:
            correct += 1
            status = "✓"
        elif actual == 1 and predicted == 0:
            status = "✗ MISSED"
            missed_floods.append(r["district"])
        else:
            status = "✗ FALSE+"
            false_alarms.append(r["district"])

        lines.append(f"  {r['district']:<25} {actual:>8} "
                     f"{predicted:>10} {prob:>7.3f} {status:>8}")

    lines.append(f"\n  Districts correct: {correct}/{len(event_df)}")

    if missed_floods:
        lines.append(f"  Missed floods    : {', '.join(missed_floods)}")
    if false_alarms:
        lines.append(f"  False alarms     : {', '.join(false_alarms)}")

    # ── Expectation check ─────────────────────────────────────
    lines.append("\n  Expected flood=1 districts:")
    for d in event["expected_flood1"]:
        row = event_df[event_df["district"] == d]
        if row.empty:
            lines.append(f"    {d}: not in dataset")
        else:
            pred = int(row.iloc[0]["predicted"])
            flag = "✓" if pred == 1 else "✗ MISSED"
            lines.append(f"    {d}: predicted={pred}  {flag}")

    # Verdict
    n_expected = len(event["expected_flood1"])
    n_correct_exp = sum(
        1 for d in event["expected_flood1"]
        if not event_df[event_df["district"] == d].empty
        and int(event_df[event_df["district"] == d].iloc[0]["predicted"]) == 1
    )
    lines.append(f"\n  Verdict: {n_correct_exp}/{n_expected} expected "
                 f"flood districts correctly flagged  "
                 f"{'✓ PASS' if n_correct_exp >= n_expected * 0.75 else '✗ NEEDS RETRAINING'}")

    output = "\n".join(lines)
    print(output)

    return {
        "event"       : event["name"],
        "accuracy"    : acc, "recall": rec,
        "precision"   : prec, "f1": f1,
        "correct_expected": n_correct_exp,
        "total_expected"  : n_expected,
        "missed_floods"   : missed_floods,
        "false_alarms"    : false_alarms,
        "raw_output"      : output,
    }


def main():
    print("=" * 65)
    print("PHASE 2 · TASK E — Model Validation (Corrected Events)")
    print("=" * 65)
    print("\nNote: Validating against WEST BENGAL events only.")
    print("(Original roadmap incorrectly referenced Odisha/Assam events)")

    # ── Build features for both events ───────────────────────
    print("\nPreparing features for Event 1 (Oct 2023)...")
    df_2023 = prepare_event_features(2023, 10)

    print("Preparing features for Event 2 (Sep 2024)...")
    df_2024 = prepare_event_features(2024, 9)

    combined = pd.concat([df_2023, df_2024], ignore_index=True)

    # ── Run validation ────────────────────────────────────────
    result1 = validate_event(EVENT_1, combined)
    result2 = validate_event(EVENT_2, combined)

    # ── Final verdict ─────────────────────────────────────────
    print("\n" + "=" * 65)
    print("FINAL VALIDATION VERDICT")
    print("=" * 65)

    e1_pass = (result1 and
               result1["correct_expected"] >= result1["total_expected"] * 0.75)
    e2_pass = (result2 and
               result2["correct_expected"] >= result2["total_expected"] * 0.75)

    print(f"\n  Event 1 (Oct 2023 Sikkim GLOF):  "
          f"{'✓ PASS' if e1_pass else '✗ FAIL'}")
    print(f"  Event 2 (Sep 2024 BoB depression):"
          f"  {'✓ PASS' if e2_pass else '✗ FAIL'}")

    if e1_pass and e2_pass:
        print("\n  ✓ Both events validated. Model ready for Phase 3.")
    else:
        print("\n  ✗ Retraining needed. Suggestions:")
        print("    - Increase class_weight for flood=1 to {0:1, 1:3}")
        print("    - Add more rainfall lag features (t-14, t-21)")
        print("    - Check IMD rainfall values for those dates/districts")

    # ── Save report ───────────────────────────────────────────
    report_lines = [
        "PHASE 2 VALIDATION REPORT",
        "=" * 65,
        f"Event 1 pass: {e1_pass}",
        f"Event 2 pass: {e2_pass}",
    ]
    if result1:
        report_lines.append(result1["raw_output"])
    if result2:
        report_lines.append(result2["raw_output"])

    with open("reports/validation_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    print("\n✓ Validation report saved: reports/validation_report.txt")
    print("\n✓ Task E complete.")


if __name__ == "__main__":
    main()
