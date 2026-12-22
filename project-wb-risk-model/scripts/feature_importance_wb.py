"""
feature_importance_wb.py

Plots the trained RandomForest's built-in feature_importances_ (Gini
importance) -- a quick global view. SHAP (used live in risk_algorithm.py)
gives a per-prediction breakdown instead, which is the more meaningful
number for an individual user's "why did I get this score" question.

Run:
    cd project-wb-risk-model
    python scripts/feature_importance_wb.py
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

    plt.figure(figsize=(8, 6))
    plt.barh(labels, values, color="#2563eb")
    plt.xlabel("Feature Importance (Gini)")
    plt.title("WB Model -- Feature Importance")
    plt.tight_layout()

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(config.FEATURE_IMPORTANCE_PNG, dpi=150)
    print(f"Wrote {config.FEATURE_IMPORTANCE_PNG}")


if __name__ == "__main__":
    main()
