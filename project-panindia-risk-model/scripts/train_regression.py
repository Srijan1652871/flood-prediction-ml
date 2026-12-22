"""
train_regression.py

Trains model_regression_v1.pkl (XGBoost) on train.csv (Kaggle Playground
S4E5 schema). Computes per-feature (min, max, mean) and saves them into
metadata -- these ARE what build_proxy_feature_row() uses at inference
time. If train.csv doesn't have exactly the 20 expected column names,
this fails loudly rather than silently training on the wrong columns.

Run:
    cd project-panindia-risk-model
    python scripts/train_regression.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from xgboost import XGBRegressor

from backend import config


def main():
    if not config.TRAIN_CSV.exists():
        raise FileNotFoundError(f"{config.TRAIN_CSV} not found.")

    print(f"Loading {config.TRAIN_CSV} ...")
    df = pd.read_csv(config.TRAIN_CSV)
    print(f"Loaded {len(df)} rows, columns: {list(df.columns)}")

    missing = [c for c in config.FEATURE_COLUMNS + [config.TARGET_COLUMN] if c not in df.columns]
    if missing:
        raise ValueError(
            f"train.csv is missing expected columns: {missing}. Actual columns: {list(df.columns)}. "
            f"If your file uses different names, update FEATURE_COLUMNS / TARGET_COLUMN in config.py."
        )

    feature_stats = {
        feat: (float(df[feat].min()), float(df[feat].max()), float(df[feat].mean()))
        for feat in config.FEATURE_COLUMNS
    }

    X = df[config.FEATURE_COLUMNS]
    y = df[config.TARGET_COLUMN]
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.15, random_state=42)

    print(f"Training on {len(X_train)} rows, genuine held-out validation on {len(X_val)} rows.")

    model = XGBRegressor(
        n_estimators=400, max_depth=6, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_val)
    metrics = {
        "r2": round(r2_score(y_val, y_pred), 4),
        "rmse": round(mean_squared_error(y_val, y_pred, squared=False), 4),
        "mae": round(mean_absolute_error(y_val, y_pred), 4),
    }
    print("Genuine held-out validation metrics:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, config.MODEL_PATH)
    with open(config.MODEL_METADATA_PATH, "w") as f:
        json.dump({
            "algorithm": "XGBRegressor",
            "n_estimators": 400,
            "feature_columns": config.FEATURE_COLUMNS,
            "target_column": config.TARGET_COLUMN,
            "training_rows": len(df),
            "internal_holdout_metrics": metrics,
            "feature_stats": feature_stats,
            "note": "internal_holdout_metrics is a genuine 15% held-out split never seen "
                    "during training. See validate_regression.py for the Kaggle test.csv "
                    "submission-file generation (no local score possible there -- Kaggle "
                    "doesn't distribute test labels).",
        }, f, indent=2)

    print(f"\nSaved model to {config.MODEL_PATH}")
    print(f"Saved metadata (incl. feature_stats) to {config.MODEL_METADATA_PATH}")
    print("\nNext: python scripts/validate_regression.py")


if __name__ == "__main__":
    main()
