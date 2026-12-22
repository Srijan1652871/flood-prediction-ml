"""
validate_against_india_grounded.py

Checks whether the model's PROXY-based predictions correlate with real
flood outcomes in flood_risk_dataset_india.csv (real lat/lon, balanced).

This dataset does not use the model's 20 synthetic Kaggle columns, so this
builds the same proxy row used for live scoring rather than attempting a
direct (and wrong) column match.

This is a signal-quality check (ROC-AUC), not a native-feature-space
accuracy number.

For validation efficiency, this script uses the dataset's own
'Elevation (m)' column instead of calling the live Open-Elevation API
for every validation row.

Run:
    cd project-panindia-risk-model
    python scripts/validate_against_india_grounded.py
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
from sklearn.metrics import roc_auc_score

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.risk_algorithm import build_proxy_feature_row


# ---------------------------------------------------------------------------
# Column candidates
# ---------------------------------------------------------------------------

LAT_CANDIDATES = [
    "Latitude",
    "lat",
    "Lat",
]

LON_CANDIDATES = [
    "Longitude",
    "lon",
    "Lon",
    "Long",
]

TARGET_CANDIDATES = [
    "Flood Occurred",
    "FloodOccurred",
    "Flood_Occurred",
    "Flood",
    "flood",
    "target",
    "label",
]

ELEVATION_CANDIDATES = [
    "Elevation (m)",
    "Elevation",
    "elevation",
    "elevation_m",
]


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _find_column(df, candidates):
    """
    Find a dataframe column using case-insensitive candidate matching.
    Returns the actual dataframe column name, or None.
    """
    lower_map = {str(c).lower(): c for c in df.columns}

    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]

    return None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():

    # -----------------------------------------------------------------------
    # 1. Check dataset
    # -----------------------------------------------------------------------

    if not config.INDIA_GROUNDED_CSV.exists():
        print(
            f"SKIPPED -- {config.INDIA_GROUNDED_CSV} not found."
        )
        return

    df = pd.read_csv(config.INDIA_GROUNDED_CSV)

    print(
        f"Loaded {len(df)} rows. "
        f"Columns: {list(df.columns)}"
    )

    # -----------------------------------------------------------------------
    # 2. Detect required columns
    # -----------------------------------------------------------------------

    lat_col = _find_column(
        df,
        LAT_CANDIDATES
    )

    lon_col = _find_column(
        df,
        LON_CANDIDATES
    )

    target_col = _find_column(
        df,
        TARGET_CANDIDATES
    )

    elevation_col = _find_column(
        df,
        ELEVATION_CANDIDATES
    )

    if lat_col is None or lon_col is None:
        print(
            "ABORTED -- could not find lat/lon columns. "
            "Add your actual names to "
            "LAT_CANDIDATES/LON_CANDIDATES at the top of this script."
        )
        return

    if target_col is None:
        print(
            "ABORTED -- could not find a binary flood-occurred target column. "
            "Add your actual name to TARGET_CANDIDATES at the top of this script."
        )
        return

    if elevation_col is None:
        print(
            "ABORTED -- could not find an elevation column. "
            "Add your actual name to ELEVATION_CANDIDATES at the top of this script."
        )
        return

    print(f"Using latitude column: {lat_col}")
    print(f"Using longitude column: {lon_col}")
    print(f"Using target column: {target_col}")
    print(f"Using elevation column: {elevation_col}")

    # -----------------------------------------------------------------------
    # 3. Load model and supporting lookups
    # -----------------------------------------------------------------------

    print("Loading model + lookups ...")

    model = joblib.load(config.MODEL_PATH)

    with open(config.MODEL_METADATA_PATH) as f:
        metadata = json.load(f)

    feature_stats = {
        feat: tuple(vals)
        for feat, vals in metadata["feature_stats"].items()
    }

    # District lookup is still needed because the live proxy feature
    # construction uses district-level DFSI.
    district_lookup = DistrictLookup()

    # Rainfall lookup is still needed because the live proxy feature
    # construction uses rainfall-derived features.
    rainfall_lookup = RainfallLookup()

    # IMPORTANT:
    # We intentionally do NOT initialize ElevationLookup() here.
    #
    # The original validator called:
    #
    #     elevation_lookup.get_elevation(lat, lon)
    #
    # for every row.
    #
    # Locations outside the local DEM caused the lookup to call the
    # Open-Elevation API, potentially resulting in thousands of sequential
    # network requests.
    #
    # This validation dataset already contains:
    #
    #     Elevation (m)
    #
    # so we use that value directly.

    # -----------------------------------------------------------------------
    # 4. Run validation
    # -----------------------------------------------------------------------

    predictions = []
    true_labels = []

    total_rows = len(df)

    print()
    print(
        f"Starting validation over {total_rows} rows..."
    )
    print()

    for index, row in df.iterrows():

        # ---------------------------------------------------------------
        # Geographic coordinates
        # ---------------------------------------------------------------

        try:
            lat = float(row[lat_col])
            lon = float(row[lon_col])
        except (TypeError, ValueError):
            print(
                f"WARNING -- skipping row {index}: "
                f"invalid latitude/longitude."
            )
            continue

        # ---------------------------------------------------------------
        # District + DFSI
        # ---------------------------------------------------------------

        district, _state = district_lookup.resolve(
            lat,
            lon
        )

        dfsi_score = (
            district_lookup.get_dfsi(district)
            if district
            else None
        )

        # ---------------------------------------------------------------
        # Elevation
        # ---------------------------------------------------------------

        elevation_raw = pd.to_numeric(
            row[elevation_col],
            errors="coerce"
        )

        if pd.isna(elevation_raw):
            elevation_m = None
        else:
            elevation_m = float(elevation_raw)

        # ---------------------------------------------------------------
        # Rainfall
        # ---------------------------------------------------------------

        # Keep the same validation date used by the original script.
        rain_features, _ = rainfall_lookup.get_lag_and_sum_features(
            lat,
            lon,
            date(2024, 8, 28)
        )

        # ---------------------------------------------------------------
        # Build the same proxy feature row used by live scoring
        # ---------------------------------------------------------------

        proxy_row = build_proxy_feature_row(
            rain_features["rain_sum_7d"],
            elevation_m,
            dfsi_score,
            feature_stats
        )

        # ---------------------------------------------------------------
        # Model prediction
        # ---------------------------------------------------------------

        X = pd.DataFrame(
            [proxy_row],
            columns=config.FEATURE_COLUMNS
        )

        prediction = float(
            model.predict(X)[0]
        )

        predictions.append(prediction)

        # ---------------------------------------------------------------
        # Actual target
        # ---------------------------------------------------------------

        try:
            true_label = int(row[target_col])
        except (TypeError, ValueError):
            print(
                f"WARNING -- skipping row {index}: "
                f"invalid target value {row[target_col]!r}."
            )

            # Remove the prediction that was just appended because this
            # row cannot participate in ROC-AUC.
            predictions.pop()
            continue

        true_labels.append(true_label)

        # ---------------------------------------------------------------
        # Progress reporting
        # ---------------------------------------------------------------

        processed = index + 1

        if processed % 500 == 0 or processed == total_rows:
            print(
                f"Processed {processed}/{total_rows} rows..."
            )

    # -----------------------------------------------------------------------
    # 5. Basic validation checks
    # -----------------------------------------------------------------------

    print()
    print(
        f"Finished processing. "
        f"Valid rows evaluated: {len(predictions)}"
    )

    if len(predictions) == 0:
        print(
            "ABORTED -- no valid predictions were generated."
        )
        return

    unique_labels = sorted(set(true_labels))

    print(
        f"Target classes found: {unique_labels}"
    )

    if len(unique_labels) < 2:
        print(
            "ABORTED -- ROC-AUC requires both positive and negative "
            "target classes."
        )
        return

    # -----------------------------------------------------------------------
    # 6. ROC-AUC
    # -----------------------------------------------------------------------

    try:
        auc = roc_auc_score(
            true_labels,
            predictions
        )

        auc_line = f"ROC-AUC: {auc:.4f}"

    except ValueError as e:

        auc_line = (
            f"Could not compute ROC-AUC: {e}"
        )

    # -----------------------------------------------------------------------
    # 7. Report
    # -----------------------------------------------------------------------

    report_lines = [
        "Pan-India Model vs. India-Grounded Real-World Dataset (PROXY FEATURES)",
        f"Rows evaluated: {len(predictions)}",
        auc_line,
        "0.5 = no better than random. Meaningfully above 0.5 means proxy-based scoring",
        "ranks real flood locations riskier than non-flood ones, despite not using the",
        "model's true native feature space.",
    ]

    report_text = "\n".join(
        report_lines
    )

    print()
    print(report_text)

    # -----------------------------------------------------------------------
    # 8. Save report
    # -----------------------------------------------------------------------

    config.REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        config.INDIA_GROUNDED_REPORT_PATH,
        "w"
    ) as f:
        f.write(report_text)

    print()
    print(
        f"Wrote {config.INDIA_GROUNDED_REPORT_PATH}"
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()