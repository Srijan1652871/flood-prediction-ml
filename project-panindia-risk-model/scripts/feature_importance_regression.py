"""
feature_importance_regression.py
Plots the trained XGBoost model's built-in feature_importances_.

Run:
    cd project-panindia-risk-model
    python scripts/feature_importance_regression.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backend import config


def main():
    model = joblib.load(config.MODEL_PATH)
    importances = model.feature_importances_

    pairs = sorted(zip(config.FEATURE_COLUMNS, importances), key=lambda p: p[1])
    labels = [p[0] for p in pairs]
    values = [p[1] for p in pairs]

    plt.figure(figsize=(9, 7))
    plt.barh(labels, values, color="#2563eb")
    plt.xlabel("Feature Importance")
    plt.title("Pan-India Model -- Feature Importance")
    plt.tight_layout()

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(config.FEATURE_IMPORTANCE_PNG, dpi=150)
    print(f"Wrote {config.FEATURE_IMPORTANCE_PNG}")


if __name__ == "__main__":
    main()
