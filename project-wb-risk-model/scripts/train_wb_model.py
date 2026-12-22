"""
train_wb_model.py

Trains model_wb_districts_v2.pkl on data/generated/wb_flood_labels_2018_2024_enriched.csv.
Run scripts/generate_labels_from_sentinel.py first if that file doesn't exist.

Also saves label_encoders_wb.pkl -- the SAME district encoding must be
used at both training and inference time, which is why it's saved
alongside the model rather than re-derived ad hoc later.

Run:
    cd project-wb-risk-model
    python scripts/train_wb_model.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

from backend import config
from backend.utils.district_lookup import DistrictLookup


def main():
    if not config.ENRICHED_LABELS_CSV.exists():
        raise FileNotFoundError(
            f"{config.ENRICHED_LABELS_CSV} not found. Run scripts/generate_labels_from_sentinel.py first."
        )

    df = pd.read_csv(config.ENRICHED_LABELS_CSV)
    print(f"Loaded {len(df)} rows from {config.ENRICHED_LABELS_CSV}")

    print("Building district encoder + centroids ...")
    district_lookup = DistrictLookup()
    district_names = district_lookup.all_district_names()
    district_to_code = {name: i for i, name in enumerate(district_names)}
    code_to_district = {i: name for name, i in district_to_code.items()}
    centroids = district_lookup.all_district_centroids()

    df["district_enc"] = df["district"].map(district_to_code)
    if df["district_enc"].isna().any():
        missing = df[df["district_enc"].isna()]["district"].unique()
        raise ValueError(f"Districts in training CSV not found in shapefile: {missing}")
    df["district_enc"] = df["district_enc"].astype(int)

    X = df[config.FEATURE_COLUMNS]
    y = df["flood"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print(f"Training on {len(X_train)} rows (internal 80/20 split, quick sanity check only -- "
          f"run scripts/validate_wb_model.py for the real 2025-holdout evaluation).")

    model = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",  # addresses class imbalance -- do not remove
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    metrics = {
        "internal_split_accuracy": round(accuracy_score(y_test, y_pred), 4),
        "internal_split_precision": round(precision_score(y_test, y_pred, zero_division=0), 4),
        "internal_split_recall": round(recall_score(y_test, y_pred, zero_division=0), 4),
        "internal_split_f1": round(f1_score(y_test, y_pred, zero_division=0), 4),
    }
    print("Internal 80/20 split metrics (NOT the real validation number):")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, config.MODEL_PATH)
    joblib.dump(
        {"district_to_code": district_to_code, "code_to_district": code_to_district,
         "district_centroids": centroids},
        config.ENCODERS_PATH,
    )
    with open(config.MODEL_METADATA_PATH, "w") as f:
        json.dump({
            "algorithm": "RandomForestClassifier",
            "n_estimators": 300,
            "class_weight": "balanced",
            "feature_columns": config.FEATURE_COLUMNS,
            "training_rows": len(df),
            "training_positive_rows": int(df["flood"].sum()),
            "internal_split_metrics": metrics,
            "note": "internal_split_metrics is a sanity check on a random 80/20 split of the "
                    "SAME distribution the model trained on -- NOT a substitute for "
                    "validate_wb_model.py's evaluation against the independent 2025 holdout.",
        }, f, indent=2)

    print(f"\nSaved model to {config.MODEL_PATH}")
    print(f"Saved encoders to {config.ENCODERS_PATH}")
    print(f"Saved metadata to {config.MODEL_METADATA_PATH}")
    print("\nNext: python scripts/validate_wb_model.py")


if __name__ == "__main__":
    main()
