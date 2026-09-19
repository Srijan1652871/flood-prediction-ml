# scripts/train_classifier_india.py
# ============================================================
# Model 2: India Binary Flood Classifier
# Input:   data/ml_training/flood_risk_dataset_india.csv
# Output:  models/model_classifier_india_v1.pkl
#          models/label_encoders_classifier.pkl
#          models/model_classifier_india_v1_metadata.json
# Run:     python scripts/train_classifier_india.py
# ============================================================

import os
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, confusion_matrix, classification_report
)

os.makedirs("models", exist_ok=True)

# ── Column names (adjust if your CSV uses different names) ────
CATEGORICAL_COLS = ["Soil Type", "Land Cover"]
NUMERIC_COLS     = ["Rainfall (mm)", "Elevation (m)", "River Discharge (m³/s)", "Water Level (m)"]
TARGET           = "Flood Occurred"


def load_and_explore(path):
    print(f"Loading {path}...")
    df = pd.read_csv(path, encoding="latin1")
    print(f"  Shape  : {df.shape}")
    print(f"  Columns: {df.columns.tolist()}")
    print(f"  Target distribution:\n{df[TARGET].value_counts()}")
    print(f"  Nulls  : {df.isnull().sum().sum()}")
    return df


def preprocess(df):
    """
    Encode categorical columns and build feature matrix.
    Returns X, y, and the fitted encoders (needed for inference).
    """
    df = df.copy()

    # Drop rows with any nulls
    df.dropna(inplace=True)

    encoders = {}

    for col in CATEGORICAL_COLS:
        if col in df.columns:
            le = LabelEncoder()
            df[col + "_enc"] = le.fit_transform(df[col].astype(str))
            encoders[col]    = le
            print(f"  Encoded {col}: {le.classes_.tolist()}")

    # Build feature list dynamically
    feature_cols = NUMERIC_COLS + [c + "_enc" for c in CATEGORICAL_COLS
                                   if c in df.columns]
    feature_cols = [c for c in feature_cols if c in df.columns]

    X = df[feature_cols]
    y = df[TARGET]

    print(f"\n  Features used: {feature_cols}")
    print(f"  X shape: {X.shape}  y shape: {y.shape}")

    return X, y, encoders, feature_cols


def train_model(X_train, y_train):
    """Train Random Forest with balanced class weights."""
    print("\nTraining Random Forest classifier...")
    model = RandomForestClassifier(
        n_estimators  = 200,
        max_depth     = 10,
        min_samples_split = 5,
        min_samples_leaf  = 2,
        class_weight  = "balanced",   # handles any class imbalance
        random_state  = 42,
        n_jobs        = -1,
    )
    model.fit(X_train, y_train)
    print("  Training complete.")
    return model


def evaluate(model, X_val, y_val, split_name="Validation"):
    """Full evaluation report."""
    preds = model.predict(X_val)
    probs = model.predict_proba(X_val)[:, 1]

    acc  = accuracy_score(y_val, preds)
    prec = precision_score(y_val, preds, zero_division=0)
    rec  = recall_score(y_val, preds, zero_division=0)
    f1   = f1_score(y_val, preds, zero_division=0)
    cm   = confusion_matrix(y_val, preds)

    print(f"\n  [{split_name}]")
    print(f"  Accuracy : {acc:.4f}")
    print(f"  Precision: {prec:.4f}")
    print(f"  Recall   : {rec:.4f}")
    print(f"  F1 Score : {f1:.4f}")
    print(f"  Confusion Matrix:\n{cm}")
    print(f"\n{classification_report(y_val, preds, target_names=['No Flood','Flood'])}")

    return {"accuracy": acc, "precision": prec, "recall": rec, "f1": f1}


def cross_validate(model, X, y):
    """5-fold stratified cross-validation."""
    print("\nRunning 5-fold cross-validation...")
    cv    = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(model, X, y, cv=cv, scoring="f1", n_jobs=-1)
    print(f"  F1 per fold: {[f'{s:.3f}' for s in scores]}")
    print(f"  Mean F1    : {scores.mean():.4f} ± {scores.std():.4f}")
    return scores.mean()


def save_model(model, encoders, feature_cols, metrics, n_train):
    # Save model
    joblib.dump(model, "models/model_classifier_india_v1.pkl")
    print("\n✓ Model saved: models/model_classifier_india_v1.pkl")

    # Save encoders + feature list together
    # (needed in Flask to preprocess incoming request data)
    encoder_bundle = {
        "encoders"    : encoders,
        "feature_cols": feature_cols,
        "categorical" : CATEGORICAL_COLS,
        "numeric"     : NUMERIC_COLS,
    }
    joblib.dump(encoder_bundle, "models/label_encoders_classifier.pkl")
    print("✓ Encoders saved: models/label_encoders_classifier.pkl")

    # Metadata
    meta = {
        "model_name"   : "India Binary Flood Classifier",
        "version"      : "v1",
        "algorithm"    : "RandomForestClassifier",
        "trained_on"   : datetime.now().isoformat(),
        "training_rows": n_train,
        "features"     : feature_cols,
        "n_features"   : len(feature_cols),
        "target"       : TARGET,
        "metrics"      : {k: round(v, 4) for k, v in metrics.items()},
        "hyperparams"  : {
            "n_estimators" : 200,
            "max_depth"    : 10,
            "class_weight" : "balanced",
        },
        "output"       : "0 = No Flood, 1 = Flood",
        "usage"        : (
            "bundle = joblib.load('models/label_encoders_classifier.pkl');\n"
            "model  = joblib.load('models/model_classifier_india_v1.pkl')"
        ),
    }
    with open("models/model_classifier_india_v1_metadata.json", "w") as f:
        json.dump(meta, f, indent=2)
    print("✓ Metadata saved: models/model_classifier_india_v1_metadata.json")


def main():
    print("=" * 65)
    print("PHASE 2 · TASK B — India Binary Flood Classifier")
    print("=" * 65)

    df = load_and_explore("data/ml_training/flood_risk_dataset_india.csv")

    X, y, encoders, feature_cols = preprocess(df)

    # Stratified split preserves 50/50 class balance
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"\nSplit: {len(X_train)} train  {len(X_val)} val")

    model = train_model(X_train, y_train)

    metrics_val = evaluate(model, X_val, y_val, "Validation")
    cv_f1       = cross_validate(model, X, y)

    if metrics_val["f1"] < 0.82:
        print("\n⚠ F1 below 0.82 target.")
        print("  Try: increase n_estimators to 500, add more features")
    else:
        print(f"\n✓ F1 target achieved: {metrics_val['f1']:.4f} > 0.82")

    metrics_val["cv_f1_mean"] = round(cv_f1, 4)
    save_model(model, encoders, feature_cols, metrics_val, len(X_train))

    print("\n✓ Task B complete.")


if __name__ == "__main__":
    main()
