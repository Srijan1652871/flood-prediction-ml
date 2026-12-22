"""
validate_regression.py

1) Reprints the genuine held-out split metrics from training.
2) Generates a Kaggle-format submission file from test.csv. IMPORTANT:
   Kaggle does not distribute test.csv's true labels -- this script
   CANNOT compute a real score against it locally. Upload
   reports/kaggle_submission.csv to the Kaggle Playground Series S4E5
   competition page yourself for the actual score.

Run:
    cd project-panindia-risk-model
    python scripts/validate_regression.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd

from backend import config


def main():
    model = joblib.load(config.MODEL_PATH)
    with open(config.MODEL_METADATA_PATH) as f:
        metadata = json.load(f)

    report_lines = [
        "Pan-India Regression Model Validation",
        "",
        "1) Genuine held-out split (never seen during training):",
        f"   R^2:  {metadata['internal_holdout_metrics']['r2']}",
        f"   RMSE: {metadata['internal_holdout_metrics']['rmse']}",
        f"   MAE:  {metadata['internal_holdout_metrics']['mae']}",
        "",
    ]

    if config.KAGGLE_HOLDOUT_TEST_CSV.exists():
        test_df = pd.read_csv(config.KAGGLE_HOLDOUT_TEST_CSV)
        missing = [c for c in config.FEATURE_COLUMNS if c not in test_df.columns]
        if missing:
            report_lines.append(f"2) SKIPPED -- test.csv missing columns: {missing}")
        else:
            X_test = test_df[config.FEATURE_COLUMNS]
            predictions = model.predict(X_test)
            id_col = config.ID_COLUMN if config.ID_COLUMN in test_df.columns else test_df.columns[0]
            submission = pd.DataFrame({id_col: test_df[id_col], config.TARGET_COLUMN: predictions})

            config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            submission.to_csv(config.KAGGLE_SUBMISSION_PATH, index=False)

            report_lines += [
                "2) Kaggle official test.csv (NO local score possible -- labels are hidden):",
                f"   Predictions generated for {len(submission)} rows.",
                f"   Prediction range: [{predictions.min():.3f}, {predictions.max():.3f}], mean {predictions.mean():.3f}",
                f"   Submission file written to {config.KAGGLE_SUBMISSION_PATH}",
                "   Upload this to Kaggle yourself for the real score against hidden labels.",
            ]
    else:
        report_lines.append("2) SKIPPED -- ml_training/kaggle_holdout/test.csv not found.")

    report_text = "\n".join(report_lines)
    print("\n" + report_text)

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.VALIDATION_REPORT_PATH, "w") as f:
        f.write(report_text)
    print(f"\nWrote {config.VALIDATION_REPORT_PATH}")


if __name__ == "__main__":
    main()
