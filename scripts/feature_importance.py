# scripts/feature_importance.py
# ============================================================
# Feature importance analysis for all 3 trained models.
# Input:   models/*.pkl
# Output:  reports/feature_importance_regression.png
#          reports/feature_importance_classifier.png
#          reports/feature_importance_wb.png
#          reports/feature_importance_summary.csv
# Run:     python scripts/feature_importance.py
# ============================================================

import os
import json
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")   # no display needed
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

os.makedirs("reports", exist_ok=True)

COLORS = {
    "regression" : "#4a8fff",
    "classifier" : "#3dd68c",
    "wb"         : "#f5a623",
}


def load_model_and_meta(pkl_path, meta_path):
    model = joblib.load(pkl_path)
    with open(meta_path) as f:
        meta = json.load(f)
    return model, meta


def plot_importance(importances, feature_names, title, color,
                    out_path, top_n=15):
    """Plot horizontal bar chart of feature importances."""
    # Sort descending
    idx     = np.argsort(importances)[::-1][:top_n]
    vals    = importances[idx]
    names   = [feature_names[i] for i in idx]

    # Reverse for horizontal bar (top feature at top)
    vals  = vals[::-1]
    names = names[::-1]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(names, vals, color=color, alpha=0.85, edgecolor="none")

    # Value labels on bars
    for bar, val in zip(bars, vals):
        ax.text(
            bar.get_width() + 0.002, bar.get_y() + bar.get_height() / 2,
            f"{val:.3f}", va="center", ha="left", fontsize=9, color="#666"
        )

    ax.set_xlabel("Feature Importance Score", fontsize=11)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=15)
    ax.set_xlim(0, max(vals) * 1.18)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", alpha=0.3, linestyle="--")

    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved: {out_path}")

    # Return as dict for CSV summary
    return {names[i]: round(float(vals[i]), 4)
            for i in range(len(names))}


def analyse_regression():
    print("\n[1] Regression model — Model 1")
    model, meta = load_model_and_meta(
        "models/model_regression_v1.pkl",
        "models/model_regression_v1_metadata.json"
    )

    importances = model.feature_importances_
    features    = meta["features"]

    print(f"  Top 5 features:")
    idx = np.argsort(importances)[::-1]
    for i in range(5):
        print(f"    {i+1}. {features[idx[i]]:<35} {importances[idx[i]]:.4f}")

    result = plot_importance(
        importances, features,
        "Feature Importance — Flood Probability Regressor (Model 1)",
        COLORS["regression"],
        "reports/feature_importance_regression.png"
    )
    return result


def analyse_classifier():
    print("\n[2] India binary classifier — Model 2")
    model = joblib.load("models/model_classifier_india_v1.pkl")
    bundle = joblib.load("models/label_encoders_classifier.pkl")

    importances = model.feature_importances_
    features    = bundle["feature_cols"]

    print(f"  Top 5 features:")
    idx = np.argsort(importances)[::-1]
    for i in range(min(5, len(features))):
        print(f"    {i+1}. {features[idx[i]]:<35} {importances[idx[i]]:.4f}")

    result = plot_importance(
        importances, features,
        "Feature Importance — India Binary Classifier (Model 2)",
        COLORS["classifier"],
        "reports/feature_importance_classifier.png"
    )
    return result


def analyse_wb():
    print("\n[3] WB district model — Model 3")
    model  = joblib.load("models/model_wb_districts_v1.pkl")
    bundle = joblib.load("models/label_encoders_wb.pkl")

    importances = model.feature_importances_
    features    = bundle["feature_cols"]

    print(f"  Top 5 features (expect rainfall_7d_sum near top):")
    idx = np.argsort(importances)[::-1]
    for i in range(min(5, len(features))):
        print(f"    {i+1}. {features[idx[i]]:<35} {importances[idx[i]]:.4f}")

    # Check rainfall_7d_sum rank
    if "rain_sum_7d" in features:
        rank = list(idx).index(features.index("rain_sum_7d")) + 1
        print(f"\n  rain_sum_7d rank: #{rank} "
              f"({'✓ expected' if rank <= 3 else '⚠ lower than expected'})")

    result = plot_importance(
        importances, features,
        "Feature Importance — WB District Temporal Classifier (Model 3)",
        COLORS["wb"],
        "reports/feature_importance_wb.png"
    )
    return result


def save_summary(reg_imp, clf_imp, wb_imp):
    """Combine all into one CSV for the project report."""
    all_features = sorted(
        set(reg_imp) | set(clf_imp) | set(wb_imp)
    )
    rows = []
    for feat in all_features:
        rows.append({
            "feature"        : feat,
            "regression"     : reg_imp.get(feat, 0),
            "classifier_india": clf_imp.get(feat, 0),
            "wb_temporal"    : wb_imp.get(feat, 0),
        })

    df = pd.DataFrame(rows).sort_values(
        "regression", ascending=False
    )
    df.to_csv("reports/feature_importance_summary.csv", index=False)
    print(f"\n✓ Summary CSV: reports/feature_importance_summary.csv")
    print(df.to_string(index=False))


def main():
    print("=" * 65)
    print("PHASE 2 · TASK D — Feature Importance Analysis")
    print("=" * 65)

    # Check models exist
    required = [
        "models/model_regression_v1.pkl",
        "models/model_classifier_india_v1.pkl",
        "models/model_wb_districts_v1.pkl",
    ]
    for p in required:
        if not os.path.exists(p):
            print(f"ERROR: {p} not found. Run training scripts first.")
            return

    reg_imp = analyse_regression()
    clf_imp = analyse_classifier()
    wb_imp  = analyse_wb()

    save_summary(reg_imp, clf_imp, wb_imp)

    print("\n✓ Task D complete — 3 charts + summary CSV saved to reports/")


if __name__ == "__main__":
    main()
