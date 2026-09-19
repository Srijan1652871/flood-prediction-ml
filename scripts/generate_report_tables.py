# scripts/generate_report_tables.py
# ============================================================
# Generates project report appendix tables:
#   Table 1: Dataset Register (DS-01 to DS-27)
#   Table 2: Model Performance Summary
#   Table 3: Back-Test Results
# Saves: reports/report_appendix_tables.xlsx
# Run:   python scripts/generate_report_tables.py
#        (Run AFTER backtest.py and cross_validate_rainfall.py)
# ============================================================

import os
import json
import pandas as pd
import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side
)

os.makedirs("reports", exist_ok=True)

# ── TABLE 1: Dataset Register ─────────────────────────────────
DATASETS = [
    # ID, Name, Source, Size, Role
    ("DS-01", "train.csv",                         "Kaggle S4E5",         "1.1M rows",  "ML Training — primary regression model"),
    ("DS-02", "test.csv",                          "Kaggle S4E5",         "745K rows",  "Validation — Model 1 R² evaluation"),
    ("DS-03", "flood.csv",                         "Kaggle S4E5",         "50K rows",   "ML Training — fast EDA and hyperparameter tuning"),
    ("DS-04", "flood_risk_dataset_india.csv",      "Kaggle",              "10K rows",   "ML Training — India binary classifier (Model 2)"),
    ("DS-05", "wb_flood_labels_2018_2024.csv",     "Self-compiled",       "770 rows",   "ML Training — WB district ground truth (Model 3)"),
    ("DS-06", "Pluvial_Flood_Dataset.xlsx",        "Kaggle",              "144K pixels","Risk Algorithm — TWI threshold calibration"),
    ("DS-07", "dams and reservoirs.csv",           "Kaggle",              "6,862 dams", "Proneness — flood control dam proximity modifier"),
    ("DS-08", "dfo_flood_records.csv",             "Dartmouth FO",        "5,130 events","Proneness — global event fallback (non-India)"),
    ("DS-09", "floodevents_indofloods.csv",        "IIT Delhi / Zenodo",  "4,548 events","ML Training — real Indian flood events (Model 3)"),
    ("DS-10", "precipitation_variables.csv",       "IIT Delhi / Zenodo",  "4,548 rows", "ML Training — T1d–T10d antecedent rainfall features"),
    ("DS-11", "catchment_characteristics.csv",     "IIT Delhi / Zenodo",  "155 catchments","Risk Algorithm — Indian terrain threshold calibration"),
    ("DS-12", "metadata_indofloods.csv",           "IIT Delhi / Zenodo",  "214 stations","GIS — gauge station registry + danger levels"),
    ("DS-13", "INDOFLOODS gauge shapefiles",       "IIT Delhi / Zenodo",  "11 shapefiles","GIS — Eastern India catchment boundary polygons"),
    ("DS-14", "R-Factor_India.tif + .xlsx",        "IRED / Zenodo",       "252×243 grid","Risk Algorithm — rainfall erosivity (Terrain Proneness)"),
    ("DS-15", "MFI_India.tif + FI_India.tif",     "IRED / Zenodo",       "India-wide",  "Risk Algorithm — monsoon concentration amplifier"),
    ("DS-16", "India_District.shp",                "IRED / Zenodo",       "641 districts","GIS — point-in-polygon engine for all API requests"),
    ("DS-17", "DFSI.csv",                          "IFI-Impacts / Zenodo","744 districts","Proneness — District Flood Severity Index primary lookup"),
    ("DS-18", "India_Flood_Inventory_v3.csv",      "IFI-Impacts / Zenodo","6,876 events","Proneness — state-level historical event count"),
    ("DS-19", "District_FloodedArea.csv + Impact", "IFI-Impacts / Zenodo","732 districts","Proneness — % flooded area + fatalities per district"),
    ("DS-20", "IndianFloodInventory_v1.csv",       "IFI / Zenodo",        "4,738 events","Validation — historical trend analysis (1926–2019)"),
    ("DS-21", "india_flood_inventory_corrected.shp","IFI / GitHub",       "1,006 polygons","Image Processing — historical flood polygon overlay"),
    ("DS-22", "kuntla_flooddatabase.csv",          "GloFlo / Zenodo",     "45,932 rows", "ML Training — global benchmark, Curve Number calibration"),
    ("DS-23", "OpenWeatherMap API",                "openweathermap.org",  "Live API",    "Real-Time Risk — rainfall + pressure + country code"),
    ("DS-24", "WB_flood_YYYY.tif (×8)",            "Copernicus GFM",      "8 GeoTIFFs",  "Image Processing + ML — Sentinel-1 flood extent masks"),
    ("DS-25", "wb_flood_YYYY_MM.geojson (×37)",   "Self-generated",      "37 files",    "Frontend — WB district choropleth map layer"),
    ("DS-26", "IMD rainfall .grd files",           "IMD / imdlib",        "85 files",    "Risk Algorithm — historical + 2025 daily rainfall"),
    ("DS-27", "SRTM tiles + east_india_dem.tif",  "USGS EarthExplorer",  "35 tiles",    "Real-Time Risk — local elevation lookup (replaces API)"),
]


def build_dataset_table():
    df = pd.DataFrame(DATASETS, columns=[
        "Dataset ID", "File / Name", "Source",
        "Size / Coverage", "Role in Project"
    ])
    return df


# ── TABLE 2: Model Performance ────────────────────────────────
def build_model_performance_table():
    """
    Loads actual metrics from saved metadata JSON files.
    Falls back to placeholder if JSON not found.
    """
    rows = []

    for model_key, meta_path, display_name in [
        ("regression",  "models/model_regression_v1_metadata.json",    "Model 1 — Flood Probability Regressor"),
        ("classifier",  "models/model_classifier_india_v1_metadata.json", "Model 2 — India Binary Classifier"),
        ("wb",          "models/model_wb_districts_v1_metadata.json",   "Model 3 — WB District Temporal Classifier"),
    ]:
        row = {"Model": display_name}

        if os.path.exists(meta_path):
            with open(meta_path) as f:
                meta = json.load(f)

            row["Algorithm"]    = meta.get("algorithm", "—")
            row["Training Rows"] = f"{meta.get('training_rows', 0):,}"
            row["Features"]     = meta.get("n_features", "—")

            metrics = meta.get("metrics_test") or meta.get("metrics", {})
            if "r2_val" in meta:
                row["R² (val)"]    = meta["r2_val"]
                row["RMSE"]        = meta.get("rmse_val", "—")
                row["Accuracy"]    = "—"
                row["Precision"]   = "—"
                row["Recall"]      = "—"
                row["F1"]          = "—"
            else:
                row["R² (val)"]    = "—"
                row["RMSE"]        = "—"
                row["Accuracy"]    = metrics.get("accuracy", "—")
                row["Precision"]   = metrics.get("precision", "—")
                row["Recall"]      = metrics.get("recall", "—")
                row["F1"]          = metrics.get("f1", "—")

            row["Validation event"] = meta.get("test_year",
                "test.csv holdout" if model_key == "regression" else "Stratified holdout")
        else:
            # Placeholder — fill from your actual training outputs
            row["Algorithm"] = "See metadata JSON"
            for col in ["R² (val)","RMSE","Accuracy","Precision","Recall","F1"]:
                row[col] = "Run training script"
            row["Training Rows"] = "—"
            row["Features"] = "—"
            row["Validation event"] = "—"
            print(f"  ⚠ Metadata not found: {meta_path}")

        rows.append(row)

    return pd.DataFrame(rows)


# ── TABLE 3: Back-test results ────────────────────────────────
def build_backtest_table():
    csv_path = "reports/backtest_results.csv"
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        # Select key columns for report
        cols = [
            "event_name", "date", "location", "model_used",
            "risk_score", "risk_label", "proneness_label",
            "dfsi_score", "historical_events",
            "risk_pass", "prone_pass", "overall_pass", "notes"
        ]
        cols_present = [c for c in cols if c in df.columns]
        return df[cols_present]
    else:
        print("  ⚠ backtest_results.csv not found — run backtest.py first")
        return pd.DataFrame([{
            "event_name": "Run scripts/backtest.py first",
            "notes": "This table is auto-generated from back-test script output"
        }])


# ── Write to Excel ────────────────────────────────────────────
def style_header(ws, row=1, fill_color="1A4D7A"):
    """Apply dark blue header style to a worksheet row."""
    fill   = PatternFill("solid", fgColor=fill_color)
    font   = Font(bold=True, color="FFFFFF", size=10)
    align  = Alignment(horizontal="center", vertical="center", wrap_text=True)
    border = Border(
        bottom=Side(style="medium", color="FFFFFF")
    )
    for cell in ws[row]:
        if cell.value:
            cell.fill   = fill
            cell.font   = font
            cell.alignment = align
            cell.border = border


def style_wb_rows(ws, df):
    """Highlight WB-scope rows in green."""
    if "model_used" not in df.columns:
        return
    green_fill = PatternFill("solid", fgColor="E8F5EE")
    for i, row_data in enumerate(df.itertuples(), start=2):
        model = getattr(row_data, "model_used", "")
        if "WB" in str(model):
            for cell in ws[i]:
                cell.fill = green_fill


def write_excel(ds_df, model_df, backtest_df):
    path = "reports/report_appendix_tables.xlsx"
    writer = pd.ExcelWriter(path, engine="openpyxl")

    # Sheet 1 — Dataset Register
    ds_df.to_excel(writer, sheet_name="Table 1 — Dataset Register",
                   index=False)
    ws1 = writer.sheets["Table 1 — Dataset Register"]
    style_header(ws1)
    ws1.column_dimensions["A"].width = 8
    ws1.column_dimensions["B"].width = 35
    ws1.column_dimensions["C"].width = 22
    ws1.column_dimensions["D"].width = 16
    ws1.column_dimensions["E"].width = 48

    # Sheet 2 — Model Performance
    model_df.to_excel(writer, sheet_name="Table 2 — Model Performance",
                      index=False)
    ws2 = writer.sheets["Table 2 — Model Performance"]
    style_header(ws2, fill_color="1F6B3A")
    for col in ["A","B","C","D","E","F","G","H","I","J"]:
        ws2.column_dimensions[col].width = 20

    # Sheet 3 — Back-Test Results
    backtest_df.to_excel(writer, sheet_name="Table 3 — Back-Test Results",
                         index=False)
    ws3 = writer.sheets["Table 3 — Back-Test Results"]
    style_header(ws3, fill_color="8A1F1F")
    style_wb_rows(ws3, backtest_df)
    for col in ["A","B","C","D","E","F","G","H","I","J","K","L","M"]:
        ws3.column_dimensions[col].width = 22

    writer.close()
    print(f"\n✓ Excel report saved: {path}")
    print(f"  Sheet 1: {len(ds_df)} dataset entries")
    print(f"  Sheet 2: {len(model_df)} model records")
    print(f"  Sheet 3: {len(backtest_df)} back-test events")


def main():
    print("=" * 65)
    print("PHASE 5 · TASK D — Report Appendix Tables")
    print("=" * 65)

    print("\n[1] Building Dataset Register (27 entries)...")
    ds_df = build_dataset_table()
    print(f"  ✓ {len(ds_df)} datasets")

    print("\n[2] Building Model Performance table...")
    model_df = build_model_performance_table()
    print(f"  ✓ {len(model_df)} model records")

    print("\n[3] Loading Back-Test Results...")
    backtest_df = build_backtest_table()
    print(f"  ✓ {len(backtest_df)} events")

    print("\n[4] Writing Excel file...")
    write_excel(ds_df, model_df, backtest_df)

    print("\n✓ Task D complete.")
    print("\nNext: Open reports/report_appendix_tables.xlsx")
    print("Copy each sheet into your project report appendix.")


if __name__ == "__main__":
    main()
