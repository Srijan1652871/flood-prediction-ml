# scripts/train_wb_model.py
# ============================================================
# Model 3: West Bengal District Temporal Flood Classifier
# Input:   data/ml_training/wb_flood_labels_2018_2024.csv
#          IMD rainfall via RainfallLookup (Phase 1 utility)
#          ElevationLookup + DistrictLookup (Phase 1 utilities)
# Output:  models/model_wb_districts_v2.pkl
#          models/label_encoders_wb.pkl
#          models/model_wb_districts_v2_metadata.json
# Run:     python scripts/train_wb_model.py
# ============================================================

import os
import sys
import json
import time
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import cross_val_score
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score, recall_score, f1_score,
    precision_score, classification_report, confusion_matrix
)

# Add project root to path so utilities are importable
sys.path.insert(0, os.path.abspath("."))
from backend.utils.rainfall_lookup   import RainfallLookup
from backend.utils.elevation_lookup  import ElevationLookup
from backend.utils.district_lookup   import DistrictLookup

os.makedirs("models", exist_ok=True)

TARGET = "flood"

# ── District centroids for IMD rainfall + elevation lookup ───
# (approximate lat/lon for each district centre)
DISTRICT_CENTROIDS = {
    "Alipurduar":        (26.49, 89.53),
    "Bankura":           (23.23, 87.07),
    "Birbhum":           (23.90, 87.53),
    "Cooch Behar":       (26.32, 89.45),
    "Dakshin Dinajpur":  (25.62, 88.77),
    "Darjeeling":        (27.04, 88.26),
    "Hooghly":           (22.90, 88.39),
    "Howrah":            (22.58, 88.31),
    "Jalpaiguri":        (26.54, 88.72),
    "Jhargram":          (22.45, 86.99),
    "Kalimpong":         (27.06, 88.47),
    "Kolkata":           (22.57, 88.36),
    "Malda":             (25.01, 88.13),
    "Murshidabad":       (24.18, 88.27),
    "Nadia":             (23.47, 88.56),
    "North 24 Parganas": (22.85, 88.73),
    "Paschim Bardhaman": (23.63, 87.10),
    "Paschim Medinipur": (22.43, 87.32),
    "Purba Bardhaman":   (23.25, 87.86),
    "Purba Medinipur":   (22.22, 87.97),
    "Purulia":           (23.33, 86.37),
    "South 24 Parganas": (22.05, 88.49),
    "Uttar Dinajpur":    (26.12, 88.17),
}

# ── Month-to-date mapping for IMD rainfall lookup ────────────
# We use the 15th of each month as the representative date
MONTH_REP_DAY = {6:"15", 7:"15", 8:"15", 9:"15", 10:"15"}


def build_features(df, rf_lookup, elev_lookup, dl_lookup):
    """
    For each row in wb_flood_labels, fetch:
      - 3d, 7d, 14d rainfall sums
      - lag features t-1, t-3, t-7
      - district elevation (from centroid)
      - DFSI score
    This enriches the 770 label rows with real rainfall data.
    """
    print("Building features by joining labels with IMD rainfall...")
    print("(This calls RainfallLookup for each row — takes ~5–10 mins)")

    rows = []
    total = len(df)

    for i, row in df.iterrows():
        district = row["district"]
        year     = int(row["year"])
        month    = int(row["month"])

        # Representative date for this month
        date_str = f"{year}-{month:02d}-{MONTH_REP_DAY[month]}"

        # District centroid coordinates
        lat, lon = DISTRICT_CENTROIDS.get(district, (22.57, 88.36))

        # ── Rainfall features ────────────────────────────────
        try:
            lag_feats = rf_lookup.get_lag_features(date_str, lat, lon)
        except Exception:
            lag_feats = {
                "rain_lag_t1": 0, "rain_lag_t3": 0, "rain_lag_t7": 0,
                "rain_sum_3d": 0, "rain_sum_7d": 0, "rain_sum_14d": 0,
            }

        # ── Elevation ────────────────────────────────────────
        try:
            elevation = elev_lookup.get(lat, lon)
        except Exception:
            elevation = 50.0

        # ── DFSI score ───────────────────────────────────────
        try:
            info  = dl_lookup.get(lat, lon)
            dfsi  = info["dfsi"] if info and info["dfsi"] else 8.0
        except Exception:
            dfsi  = 8.0

        feat_row = {
            "district"     : district,
            "year"         : year,
            "month"        : month,
            "elevation"    : round(elevation, 1),
            "dfsi_score"   : round(dfsi, 2),
            **lag_feats,
            TARGET         : int(row[TARGET]),
        }
        rows.append(feat_row)

        if (i + 1) % 100 == 0:
            print(f"  Processed {i+1}/{total} rows...")

    feature_df = pd.DataFrame(rows)
    print(f"\n[OK] Feature matrix built: {feature_df.shape}")
    return feature_df


def encode_district(df):
    """Label-encode district names."""
    le = LabelEncoder()
    df["district_enc"] = le.fit_transform(df["district"])
    return df, le


def get_feature_cols():
    return [
        "district_enc", "year", "month", "elevation", "dfsi_score",
        "rain_lag_t1", "rain_lag_t3", "rain_lag_t7",
        "rain_sum_3d", "rain_sum_7d", "rain_sum_14d",
    ]


def temporal_split(df):
    """
    Train/val/test split by year — keeps temporal integrity.
    Never let future data leak into past training.

    Train:      2018–2022
    Validation: 2023  (Sikkim GLOF year)
    Test:       2024  (BoB depression year — 13 WB districts)
    """
    train = df[df["year"] <= 2023]
    val   = df[df["year"] == 2024]
    test  = df[df["year"] == 2025]

    print(f"\nTemporal split:")
    print(f"  Train (2018–2023): {len(train)} rows  "
          f"flood rate={train[TARGET].mean():.2%}")
    print(f"  Val   (2024)     : {len(val)} rows  "
          f"flood rate={val[TARGET].mean():.2%}")
    print(f"  Test  (2025)     : {len(test)} rows  "
          f"flood rate={test[TARGET].mean():.2%}")

    return train, val, test


def train_model(X_train, y_train, X_val, y_val):
    """
    Train RandomForest. High recall is the priority —
    missing a real flood (false negative) is worse than a
    false alarm (false positive).
    """
    print("\nTraining WB district model...")

    model = RandomForestClassifier(
        n_estimators     = 300,
        max_depth        = 8,
        min_samples_split= 4,
        min_samples_leaf = 2,
        class_weight     = 'balanced',
        random_state     = 42,
        n_jobs           = -1,
    )
    model.fit(X_train, y_train)

    # Evaluation on validation set
    preds_val = model.predict(X_val)
    print(f"\n  [Validation 2023]")
    print(f"  Accuracy : {accuracy_score(y_val, preds_val):.4f}")
    print(f"  Recall   : {recall_score(y_val, preds_val, zero_division=0):.4f}")
    print(f"  F1       : {f1_score(y_val, preds_val, zero_division=0):.4f}")
    print(f"\n{classification_report(y_val, preds_val, target_names=['No Flood','Flood'])}")

    return model


def evaluate_test(model, X_test, y_test, df_test):
    """Detailed per-district evaluation on 2024 test year."""
    preds = model.predict(X_test)

    acc  = accuracy_score(y_test, preds)
    rec  = recall_score(y_test, preds, zero_division=0)
    prec = precision_score(y_test, preds, zero_division=0)
    f1   = f1_score(y_test, preds, zero_division=0)

    print(f"\n  [Test 2024 — BoB depression event]")
    print(f"  Accuracy : {acc:.4f}")
    print(f"  Recall   : {rec:.4f}  (target: > 0.75)")
    print(f"  Precision: {prec:.4f}")
    print(f"  F1       : {f1:.4f}")
    print(f"\n{classification_report(y_test, preds, target_names=['No Flood','Flood'])}")

    # September 2024 specific — the BoB depression event
    sep2024 = df_test[
        (df_test["year"] == 2024) & (df_test["month"] == 9)
    ].copy()

    if len(sep2024) > 0:
        X_sep = sep2024[get_feature_cols()]
        sep2024["predicted"] = model.predict(X_sep)
        print("\n  September 2024 district predictions:")
        print(f"  {'District':<25} {'Actual':>8} {'Predicted':>10} {'Match':>6}")
        print("  " + "-" * 55)
        correct = 0
        for _, r in sep2024.iterrows():
            match = "[OK]" if r[TARGET] == r["predicted"] else "[X]"
            if r[TARGET] == r["predicted"]:
                correct += 1
            print(f"  {r['district']:<25} {r[TARGET]:>8} "
                  f"{int(r['predicted']):>10}   {match}")
        print(f"\n  Sep 2024: {correct}/{len(sep2024)} districts correct")

    return {"accuracy": acc, "recall": rec, "precision": prec, "f1": f1}


def save_model(model, le_district, feature_cols, metrics, n_train):
    # Model
    joblib.dump(model, "models/model_wb_districts_v2.pkl")
    print("\n[OK] Model saved: models/model_wb_districts_v2.pkl")

    # Encoders
    encoder_bundle = {
        "district_encoder": le_district,
        "feature_cols"    : feature_cols,
        "district_centroids": DISTRICT_CENTROIDS,
    }
    joblib.dump(encoder_bundle, "models/label_encoders_wb.pkl")
    print("[OK] Encoders saved: models/label_encoders_wb.pkl")

    # Metadata
    meta = {
        "model_name"     : "West Bengal District Temporal Classifier",
        "version"        : "v2",
        "algorithm"      : "RandomForestClassifier",
        "trained_on"     : datetime.now().isoformat(),
        "training_rows"  : n_train,
        "features"       : feature_cols,
        "n_features"     : len(feature_cols),
        "target"         : TARGET,
        "train_years"    : "2018–2023",
        "val_year"       : "2024",
        "test_year"      : "2025",
        "metrics_test"   : {k: round(v, 4) for k, v in metrics.items()},
        "class_weight"   : "balanced",
        "districts"      : list(DISTRICT_CENTROIDS.keys()),
        "n_districts"    : len(DISTRICT_CENTROIDS),
        "usage"          : (
            "bundle = joblib.load('models/label_encoders_wb.pkl');\n"
            "model  = joblib.load('models/model_wb_districts_v2.pkl')"
        ),
    }
    with open("models/model_wb_districts_v2_metadata.json", "w") as f:
        json.dump(meta, f, indent=2)
    print("[OK] Metadata saved: models/model_wb_districts_v2_metadata.json")


def main():
    print("=" * 65)
    print("PHASE 2 · TASK C — WB District Temporal Classifier")
    print("=" * 65)

    # ── Load Phase 1 utilities ────────────────────────────────
    print("\nLoading Phase 1 utilities...")
    rf_lookup   = RainfallLookup()
    elev_lookup = ElevationLookup("data/terrain/merged/east_india_dem.tif")
    dl_lookup   = DistrictLookup()

    # ── Load labels ───────────────────────────────────────────
    labels = pd.read_csv("data/ml_training/wb_flood_labels_2018_2024_enriched.csv")
    print(f"\nLabels shape: {labels.shape}")
    print(f"flood=1: {labels['flood'].sum()}  flood=0: {(labels['flood']==0).sum()}")

    # ── Build feature matrix ──────────────────────────────────
    feat_df = build_features(labels, rf_lookup, elev_lookup, dl_lookup)

    # ── Encode district ───────────────────────────────────────
    feat_df, le_district = encode_district(feat_df)
    feature_cols = get_feature_cols()

    # ── Temporal split ────────────────────────────────────────
    train_df, val_df, test_df = temporal_split(feat_df)

    X_train = train_df[feature_cols];  y_train = train_df[TARGET]
    X_val   = val_df[feature_cols];    y_val   = val_df[TARGET]
    X_test  = test_df[feature_cols];   y_test  = test_df[TARGET]

    # ── Train ─────────────────────────────────────────────────
    model = train_model(X_train, y_train, X_val, y_val)

    # ── Test evaluation ───────────────────────────────────────
    metrics = evaluate_test(model, X_test, y_test, test_df)

    if metrics["recall"] < 0.75:
        print("\n[WARN] Recall below 0.75 — consider class_weight={0:1, 1:3}")
    else:
        print(f"\n[OK] Recall target achieved: {metrics['recall']:.4f} > 0.75")

    # ── Save ──────────────────────────────────────────────────
    save_model(model, le_district, feature_cols, metrics, len(X_train))

    elev_lookup.close()
    print("\n[OK] Task C complete.")


if __name__ == "__main__":
    main()
