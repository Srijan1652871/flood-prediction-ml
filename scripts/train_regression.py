# scripts/train_regression.py
# ============================================================
# Model 1: Flood Probability Regressor
# Input:   data/ml_training/train.csv  (1,117,957 rows)
#          data/ml_training/test.csv   (745,305 rows)
# Output:  models/model_regression_v1.pkl
#          models/model_regression_v1_metadata.json
# Run:     python scripts/train_regression.py
# ============================================================

import os
import json
import time
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error
from sklearn.preprocessing import StandardScaler
import xgboost as xgb

os.makedirs("models", exist_ok=True)
os.makedirs("reports", exist_ok=True)

# ── Feature columns (all 20 from Kaggle S4E5) ────────────────
FEATURES = [
    "MonsoonIntensity", "TopographyDrainage", "RiverManagement",
    "Deforestation", "Urbanization", "ClimateChange",
    "DamsQuality", "Siltation", "AgriculturalPractices",
    "Encroachments", "IneffectiveDisasterPreparedness",
    "DrainageSystems", "CoastalVulnerability", "Landslides",
    "Watersheds", "DeterioratingInfrastructure",
    "PopulationScore", "WetlandLoss", "InadequatePlanning",
    "PoliticalFactors",
]
TARGET = "FloodProbability"


def load_data():
    print("Loading train.csv (1.1M rows) — takes ~30 seconds...")
    t0 = time.time()
    train = pd.read_csv("data/ml_training/train.csv")
    print(f"  Loaded in {time.time()-t0:.1f}s  shape={train.shape}")

    print("Loading test.csv...")
    test = pd.read_csv("data/ml_training/test.csv")
    print(f"  shape={test.shape}")

    return train, test


def check_data(df, name):
    print(f"\n{name} data check:")
    print(f"  Shape    : {df.shape}")
    print(f"  Nulls    : {df.isnull().sum().sum()}")
    if TARGET in df.columns:
        print(f"  Target   : min={df[TARGET].min():.4f}  "
              f"max={df[TARGET].max():.4f}  "
              f"mean={df[TARGET].mean():.4f}")


def train_baseline(X_train, y_train, X_val, y_val):
    """Linear Regression baseline — records minimum acceptable R²."""
    print("\n[Baseline] Training Linear Regression...")
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_train)
    X_v_s  = scaler.transform(X_val)

    lr = LinearRegression()
    lr.fit(X_tr_s, y_train)

    r2_tr = r2_score(y_train, lr.predict(X_tr_s))
    r2_v  = r2_score(y_val,   lr.predict(X_v_s))
    print(f"  Train R² : {r2_tr:.4f}")
    print(f"  Val   R² : {r2_v:.4f}  ← baseline to beat")
    return r2_v


def train_xgboost(X_train, y_train, X_val, y_val):
    """XGBoost regressor — main model."""
    print("\n[XGBoost] Training regressor (may take 5–10 mins)...")

    model = xgb.XGBRegressor(
        n_estimators    = 500,
        learning_rate   = 0.05,
        max_depth       = 6,
        subsample       = 0.8,
        colsample_bytree= 0.8,
        min_child_weight= 3,
        reg_alpha       = 0.1,
        reg_lambda      = 1.0,
        random_state    = 42,
        n_jobs          = -1,
        early_stopping_rounds = 30,
        eval_metric     = "rmse",
        verbosity       = 0,
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        verbose=50,
    )

    pred_train = model.predict(X_train)
    pred_val   = model.predict(X_val)

    r2_tr  = r2_score(y_train, pred_train)
    r2_v   = r2_score(y_val,   pred_val)
    rmse_v = np.sqrt(mean_squared_error(y_val, pred_val))

    print(f"\n  Train R² : {r2_tr:.4f}")
    print(f"  Val   R² : {r2_v:.4f}")
    print(f"  Val  RMSE: {rmse_v:.4f}")
    print(f"  Best iter: {model.best_iteration}")

    return model, r2_tr, r2_v, rmse_v


def evaluate_on_test(model, test_df):
    """Score on held-out test.csv (no target column)."""
    # test.csv has no FloodProbability column — we predict and
    # compare to sample_submission.csv baseline
    X_test = test_df[FEATURES]
    preds  = model.predict(X_test)

    sample = pd.read_csv("data/ml_training/sample_submission.csv")
    baseline_r2 = r2_score(
        np.full(len(preds), 0.5),   # naive 0.5 baseline
        preds
    )
    print(f"\n  Predictions on test.csv: "
          f"min={preds.min():.3f}  max={preds.max():.3f}  "
          f"mean={preds.mean():.3f}")
    return preds


def save_model(model, r2_train, r2_val, rmse_val, n_train):
    path = "models/model_regression_v1.pkl"
    joblib.dump(model, path)
    print(f"\n✓ Model saved: {path}")

    meta = {
        "model_name"     : "Flood Probability Regressor",
        "version"        : "v1",
        "algorithm"      : "XGBoostRegressor",
        "trained_on"     : datetime.now().isoformat(),
        "training_rows"  : n_train,
        "features"       : FEATURES,
        "n_features"     : len(FEATURES),
        "target"         : TARGET,
        "r2_train"       : round(r2_train, 4),
        "r2_val"         : round(r2_val,   4),
        "rmse_val"       : round(rmse_val,  4),
        "hyperparams"    : {
            "n_estimators"    : 500,
            "learning_rate"   : 0.05,
            "max_depth"       : 6,
            "subsample"       : 0.8,
        },
        "output_range"   : "0.0 – 1.0 (multiply by 100 for risk score)",
        "usage"          : "joblib.load('models/model_regression_v1.pkl')",
    }

    meta_path = "models/model_regression_v1_metadata.json"
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"✓ Metadata saved: {meta_path}")

    return meta


def main():
    print("=" * 65)
    print("PHASE 2 · TASK A — Flood Probability Regression Model")
    print("=" * 65)

    # ── Load ─────────────────────────────────────────────────
    train_df, test_df = load_data()
    check_data(train_df, "Train")

    X = train_df[FEATURES]
    y = train_df[TARGET]

    # ── Split (80/20 internal validation) ────────────────────
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    print(f"\nSplit: {len(X_train):,} train  {len(X_val):,} val")

    # ── Baseline ─────────────────────────────────────────────
    baseline_r2 = train_baseline(X_train, y_train, X_val, y_val)

    # ── XGBoost ──────────────────────────────────────────────
    model, r2_tr, r2_v, rmse_v = train_xgboost(
        X_train, y_train, X_val, y_val
    )

    improvement = r2_v - baseline_r2
    print(f"\n  Improvement over baseline: +{improvement:.4f} R²")

    if r2_v < 0.85:
        print("\n  ⚠ R² below 0.85 target.")
        print("  Try: increase n_estimators to 800, reduce learning_rate to 0.03")
    else:
        print("\n  ✓ R² target achieved (> 0.85)")

    # ── Test set ──────────────────────────────────────────────
    evaluate_on_test(model, test_df)

    # ── Save ──────────────────────────────────────────────────
    save_model(model, r2_tr, r2_v, rmse_v, len(X_train))

    print("\n✓ Task A complete.")


if __name__ == "__main__":
    main()
