"""
diagnose_label_reconciliation.py

Full read-only reconciliation of the OLD flood-label calculation
against the NEW canonical flood-label calculation.

OLD method:
    rasterio.mask.mask(..., crop=True, filled=True, nodata=0)

    flood_pixels / cropped_bbox_pixels

NEW method:
    backend.utils.flood_label.district_flood_stats()

    flood_pixels / valid_pixels_inside_polygon

This script DOES NOT:
- modify training labels
- modify model files
- retrain the model
- change the threshold
- change production code

It compares all:
    20 districts × 8 years = 160 district-year combinations

Years:
    2018-2024 = training period
    2025       = holdout period
"""

from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import rasterio
from rasterio.mask import mask as rio_mask

# ---------------------------------------------------------------------
# Project imports
# ---------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend import config
from backend.utils.flood_label import district_flood_stats


# ---------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------

BOUNDARIES_PATH = (
    config.DATA_LAKE_PATH
    / "boundaries"
    / "west_bengal_districts.shp"
)

FLOOD_RASTER_DIR = (
    config.DATA_LAKE_PATH
    / "flood_extent"
)

REPORT_DIR = PROJECT_ROOT / "reports"


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

def normalize_name(value: str) -> str:
    """
    Normalize district names for safe comparison.
    """
    return (
        str(value)
        .strip()
        .lower()
        .replace("*", "")
        .replace("  ", " ")
    )


def find_district_name_column(gdf: gpd.GeoDataFrame) -> str:
    """
    Find the district-name column.
    """
    candidates = [
        "district",
        "District",
        "DISTRICT",
        "district_name",
        "District_Name",
        "NAME_2",
        "NAME",
    ]

    for column in candidates:
        if column in gdf.columns:
            return column

    raise ValueError(
        "Could not find district name column.\n"
        f"Available columns: {list(gdf.columns)}"
    )


def find_raster(year: int) -> Path:
    """
    Find the flood raster for a year.
    """
    raster_path = (
        FLOOD_RASTER_DIR
        / f"WB_flood_{year}.tif"
    )

    if not raster_path.exists():
        raise FileNotFoundError(
            f"Flood raster not found for {year}:\n"
            f"{raster_path}"
        )

    return raster_path


def old_flood_stats(
    tif_dataset,
    geometry,
) -> dict:
    """
    Reproduce the OLD production calculation exactly.

    Important:
    filled=True fills pixels outside the district polygon with 0.

    Because crop=True is also used, band.size becomes the size of the
    rectangular bounding box around the polygon, rather than the number
    of raster pixels actually inside the polygon.

    This is the behavior we are trying to quantify.
    """

    try:
        out_image, _ = rio_mask(
            tif_dataset,
            [geometry],
            crop=True,
            filled=True,
            nodata=0,
            all_touched=False,
        )

    except ValueError:
        return {
            "flood_pixels": 0,
            "denominator_pixels": 0,
            "flood_fraction": 0.0,
            "flood_percent": 0.0,
            "label": 0,
        }

    band = out_image[0]

    denominator_pixels = int(band.size)

    if denominator_pixels == 0:
        return {
            "flood_pixels": 0,
            "denominator_pixels": 0,
            "flood_fraction": 0.0,
            "flood_percent": 0.0,
            "label": 0,
        }

    flood_pixels = int(
        (band == config.FLOOD_PIXEL_VALUE).sum()
    )

    flood_fraction = (
        float(flood_pixels)
        / float(denominator_pixels)
    )

    flood_percent = flood_fraction * 100.0

    label = int(
        flood_fraction >= config.FLOOD_PIXEL_THRESHOLD
    )

    return {
        "flood_pixels": flood_pixels,
        "denominator_pixels": denominator_pixels,
        "flood_fraction": flood_fraction,
        "flood_percent": flood_percent,
        "label": label,
    }


def new_flood_stats(
    tif_dataset,
    geometry,
) -> dict:
    """
    Use the new canonical flood-label implementation.
    """

    stats = district_flood_stats(
        tif_dataset,
        geometry,
    )

    flood_fraction = float(
        stats["flood_fraction"]
    )

    flood_percent = float(
        stats["flood_percent"]
    )

    label = int(
        flood_fraction >= config.FLOOD_PIXEL_THRESHOLD
    )

    return {
        "flood_pixels": int(
            stats["flood_pixels"]
        ),
        "denominator_pixels": int(
            stats["valid_pixels"]
        ),
        "flood_fraction": flood_fraction,
        "flood_percent": flood_percent,
        "label": label,
    }


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------

def main() -> None:

    print("=" * 100)
    print("WB FLOOD LABEL RECONCILIATION - FULL DATASET")
    print("=" * 100)

    print()
    print(f"Project root : {PROJECT_ROOT}")
    print(f"Data lake    : {config.DATA_LAKE_PATH}")
    print(f"Boundaries   : {BOUNDARIES_PATH}")
    print(f"Flood rasters: {FLOOD_RASTER_DIR}")
    print(
        f"Threshold    : "
        f"{config.FLOOD_PIXEL_THRESHOLD * 100:.2f}%"
    )

    # -----------------------------------------------------------------
    # Years
    # -----------------------------------------------------------------

    training_years = list(config.TRAINING_YEARS)

    holdout_year = int(config.HOLDOUT_YEAR)

    years = training_years + [holdout_year]

    # Remove accidental duplicates while preserving order.
    years = list(dict.fromkeys(years))

    # -----------------------------------------------------------------
    # Load districts
    # -----------------------------------------------------------------

    print()
    print("[1/5] Loading district boundaries...")

    if not BOUNDARIES_PATH.exists():
        raise FileNotFoundError(
            f"Boundary shapefile not found:\n"
            f"{BOUNDARIES_PATH}"
        )

    districts_gdf = gpd.read_file(
        BOUNDARIES_PATH
    )

    district_column = find_district_name_column(
        districts_gdf
    )

    print(
        f"[districts] loaded "
        f"{len(districts_gdf)} polygons"
    )

    print(
        f"[districts] name column: "
        f"{district_column}"
    )

    print(
        f"[districts] CRS: "
        f"{districts_gdf.crs}"
    )

    if districts_gdf.crs is None:
        raise ValueError(
            "District shapefile has no CRS."
        )

    # The flood rasters are EPSG:4326.
    if str(districts_gdf.crs) != "EPSG:4326":
        print(
            "[districts] reprojecting boundaries to EPSG:4326..."
        )

        districts_gdf = districts_gdf.to_crs(
            "EPSG:4326"
        )

    # -----------------------------------------------------------------
    # Validate district count
    # -----------------------------------------------------------------

    district_names = (
        districts_gdf[district_column]
        .astype(str)
        .tolist()
    )

    if len(district_names) != 20:
        print(
            "\nWARNING:"
            f" expected 20 districts but found "
            f"{len(district_names)}."
        )

    expected_count = (
        len(district_names)
        * len(years)
    )

    print()
    print(
        f"Expected district-year comparisons: "
        f"{len(district_names)} × {len(years)} "
        f"= {expected_count}"
    )

    # -----------------------------------------------------------------
    # Full reconciliation
    # -----------------------------------------------------------------

    print()
    print(
        "[2/5] Running OLD vs NEW calculation "
        "for every district-year..."
    )

    records = []

    for year_index, year in enumerate(
        years,
        start=1,
    ):

        raster_path = find_raster(year)

        period = (
            "HISTORICAL"
            if year in training_years
            else "HOLDOUT"
        )

        print()
        print(
            f"  [{year_index}/{len(years)}] "
            f"{year} ({period})"
        )

        with rasterio.open(
            raster_path
        ) as tif_dataset:

            # ---------------------------------------------------------
            # CRS check
            # ---------------------------------------------------------

            raster_crs = tif_dataset.crs

            if raster_crs is None:
                raise ValueError(
                    f"Raster {year} has no CRS."
                )

            # ---------------------------------------------------------
            # Process every district
            # ---------------------------------------------------------

            for _, row in districts_gdf.iterrows():

                district = str(
                    row[district_column]
                )

                geometry = row.geometry

                if geometry is None:
                    raise ValueError(
                        f"Missing geometry for "
                        f"{district} ({year})."
                    )

                old = old_flood_stats(
                    tif_dataset,
                    geometry,
                )

                new = new_flood_stats(
                    tif_dataset,
                    geometry,
                )

                flood_pixels_same = (
                    old["flood_pixels"]
                    == new["flood_pixels"]
                )

                label_changed = (
                    old["label"]
                    != new["label"]
                )

                percent_difference = (
                    new["flood_percent"]
                    - old["flood_percent"]
                )

                denominator_ratio = None

                if (
                    old["denominator_pixels"]
                    > 0
                ):
                    denominator_ratio = (
                        new["denominator_pixels"]
                        / old["denominator_pixels"]
                    )

                records.append(
                    {
                        "year": year,
                        "period": period,
                        "district": district,

                        "old_flood_pixels":
                            old["flood_pixels"],

                        "new_flood_pixels":
                            new["flood_pixels"],

                        "flood_pixels_same":
                            flood_pixels_same,

                        "old_denominator_pixels":
                            old["denominator_pixels"],

                        "new_valid_pixels":
                            new["denominator_pixels"],

                        "denominator_ratio_new_over_old":
                            denominator_ratio,

                        "old_flood_fraction":
                            old["flood_fraction"],

                        "new_flood_fraction":
                            new["flood_fraction"],

                        "old_flood_percent":
                            old["flood_percent"],

                        "new_flood_percent":
                            new["flood_percent"],

                        "percent_difference_points":
                            percent_difference,

                        "old_label":
                            old["label"],

                        "new_label":
                            new["label"],

                        "label_changed":
                            label_changed,

                        "threshold_percent":
                            config.FLOOD_PIXEL_THRESHOLD
                            * 100.0,
                    }
                )

        year_records = [
            record
            for record in records
            if record["year"] == year
        ]

        old_positive = sum(
            record["old_label"]
            for record in year_records
        )

        new_positive = sum(
            record["new_label"]
            for record in year_records
        )

        changed = sum(
            int(record["label_changed"])
            for record in year_records
        )

        print(
            f"      old positives: {old_positive:2d} | "
            f"new positives: {new_positive:2d} | "
            f"label changes: {changed:2d}"
        )

    # -----------------------------------------------------------------
    # DataFrame
    # -----------------------------------------------------------------

    df = pd.DataFrame(records)

    print()
    print(
        f"Actual comparisons: {len(df)}"
    )

    if len(df) != expected_count:
        raise RuntimeError(
            "\nFULL RECONCILIATION FAILED.\n"
            f"Expected {expected_count} comparisons "
            f"but got {len(df)}."
        )

    # -----------------------------------------------------------------
    # Check numerator consistency
    # -----------------------------------------------------------------

    print()
    print(
        "[3/5] Checking flood-pixel numerator consistency..."
    )

    numerator_mismatches = df[
        ~df["flood_pixels_same"]
    ]

    print(
        "Flood-pixel numerator mismatches: "
        f"{len(numerator_mismatches)}"
    )

    if len(numerator_mismatches) > 0:

        print()
        print(
            numerator_mismatches[
                [
                    "year",
                    "district",
                    "old_flood_pixels",
                    "new_flood_pixels",
                ]
            ].to_string(index=False)
        )

    # -----------------------------------------------------------------
    # Changed labels
    # -----------------------------------------------------------------

    changed_df = df[
        df["label_changed"]
    ].copy()

    print()
    print(
        "Binary label changes: "
        f"{len(changed_df)}"
    )

    if len(changed_df) > 0:

        print()
        print(
            "Changed labels:"
        )

        print(
            changed_df[
                [
                    "year",
                    "period",
                    "district",
                    "old_flood_percent",
                    "new_flood_percent",
                    "old_label",
                    "new_label",
                ]
            ]
            .sort_values(
                ["year", "district"]
            )
            .to_string(
                index=False
            )
        )

    # -----------------------------------------------------------------
    # Year summary
    # -----------------------------------------------------------------

    year_summary = (
        df
        .groupby(
            ["year", "period"],
            as_index=False,
        )
        .agg(
            district_count=(
                "district",
                "count",
            ),
            old_positive_count=(
                "old_label",
                "sum",
            ),
            new_positive_count=(
                "new_label",
                "sum",
            ),
            label_changes=(
                "label_changed",
                "sum",
            ),
            mean_old_flood_percent=(
                "old_flood_percent",
                "mean",
            ),
            mean_new_flood_percent=(
                "new_flood_percent",
                "mean",
            ),
            max_old_flood_percent=(
                "old_flood_percent",
                "max",
            ),
            max_new_flood_percent=(
                "new_flood_percent",
                "max",
            ),
        )
    )

    # -----------------------------------------------------------------
    # Transition summary
    # -----------------------------------------------------------------

    transition_df = (
        df
        .groupby(
            [
                "old_label",
                "new_label",
            ],
            as_index=False,
        )
        .size()
        .rename(
            columns={
                "size": "count"
            }
        )
    )

    # -----------------------------------------------------------------
    # Historical vs holdout
    # -----------------------------------------------------------------

    period_summary = (
        df
        .groupby(
            "period",
            as_index=False,
        )
        .agg(
            district_year_count=(
                "district",
                "count",
            ),
            old_positive_count=(
                "old_label",
                "sum",
            ),
            new_positive_count=(
                "new_label",
                "sum",
            ),
            label_changes=(
                "label_changed",
                "sum",
            ),
            mean_old_flood_percent=(
                "old_flood_percent",
                "mean",
            ),
            mean_new_flood_percent=(
                "new_flood_percent",
                "mean",
            ),
        )
    )

    # -----------------------------------------------------------------
    # Discrepancy statistics
    # -----------------------------------------------------------------

    discrepancy_summary = pd.DataFrame(
        [
            {
                "metric":
                    "total_comparisons",
                "value":
                    len(df),
            },
            {
                "metric":
                    "flood_pixel_numerator_mismatches",
                "value":
                    len(numerator_mismatches),
            },
            {
                "metric":
                    "binary_label_changes",
                "value":
                    len(changed_df),
            },
            {
                "metric":
                    "old_positive_labels",
                "value":
                    int(df["old_label"].sum()),
            },
            {
                "metric":
                    "new_positive_labels",
                "value":
                    int(df["new_label"].sum()),
            },
            {
                "metric":
                    "new_minus_old_positive_labels",
                "value":
                    int(
                        df["new_label"].sum()
                        - df["old_label"].sum()
                    ),
            },
            {
                "metric":
                    "mean_old_flood_percent",
                "value":
                    float(
                        df[
                            "old_flood_percent"
                        ].mean()
                    ),
            },
            {
                "metric":
                    "mean_new_flood_percent",
                "value":
                    float(
                        df[
                            "new_flood_percent"
                        ].mean()
                    ),
            },
            {
                "metric":
                    "mean_percent_difference_points",
                "value":
                    float(
                        df[
                            "percent_difference_points"
                        ].mean()
                    ),
            },
        ]
    )

    # -----------------------------------------------------------------
    # Print summaries
    # -----------------------------------------------------------------

    print()
    print("=" * 100)
    print("YEAR-BY-YEAR SUMMARY")
    print("=" * 100)

    print(
        year_summary.to_string(
            index=False
        )
    )

    print()
    print("=" * 100)
    print("OLD → NEW LABEL TRANSITIONS")
    print("=" * 100)

    print(
        transition_df.to_string(
            index=False
        )
    )

    print()
    print("=" * 100)
    print("HISTORICAL vs 2025")
    print("=" * 100)

    print(
        period_summary.to_string(
            index=False
        )
    )

    print()
    print("=" * 100)
    print("CHANGED LABELS")
    print("=" * 100)

    if len(changed_df) == 0:
        print(
            "No binary labels changed."
        )
    else:
        print(
            changed_df[
                [
                    "year",
                    "period",
                    "district",
                    "old_flood_percent",
                    "new_flood_percent",
                    "old_label",
                    "new_label",
                ]
            ]
            .sort_values(
                ["year", "district"]
            )
            .to_string(
                index=False
            )
        )

    # -----------------------------------------------------------------
    # Write reports
    # -----------------------------------------------------------------

    print()
    print(
        "[4/5] Writing reconciliation reports..."
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    detailed_path = (
        REPORT_DIR
        / "label_reconciliation_all.csv"
    )

    changed_path = (
        REPORT_DIR
        / "label_reconciliation_changed.csv"
    )

    summary_path = (
        REPORT_DIR
        / "label_reconciliation_summary.csv"
    )

    transitions_path = (
        REPORT_DIR
        / "label_reconciliation_transitions.csv"
    )

    periods_path = (
        REPORT_DIR
        / "label_reconciliation_periods.csv"
    )

    df.to_csv(
        detailed_path,
        index=False,
    )

    changed_df.to_csv(
        changed_path,
        index=False,
    )

    discrepancy_summary.to_csv(
        summary_path,
        index=False,
    )

    transition_df.to_csv(
        transitions_path,
        index=False,
    )

    period_summary.to_csv(
        periods_path,
        index=False,
    )

    # -----------------------------------------------------------------
    # Final interpretation
    # -----------------------------------------------------------------

    print()
    print(
        "[5/5] Final reconciliation status..."
    )

    print()
    print("=" * 100)
    print("RECONCILIATION RESULT")
    print("=" * 100)

    print(
        f"Total district-year comparisons : "
        f"{len(df)}"
    )

    print(
        f"Expected comparisons             : "
        f"{expected_count}"
    )

    print(
        f"Flood-pixel numerator mismatches : "
        f"{len(numerator_mismatches)}"
    )

    print(
        f"Binary label changes             : "
        f"{len(changed_df)}"
    )

    print(
        f"Old positive labels              : "
        f"{int(df['old_label'].sum())}"
    )

    print(
        f"New positive labels              : "
        f"{int(df['new_label'].sum())}"
    )

    print()
    print("Reports written:")

    print(
        f"  {detailed_path}"
    )

    print(
        f"  {changed_path}"
    )

    print(
        f"  {summary_path}"
    )

    print(
        f"  {transitions_path}"
    )

    print(
        f"  {periods_path}"
    )

    print()

    if len(numerator_mismatches) == 0:
        print(
            "✓ Flood-pixel numerator is identical "
            "between OLD and NEW methods."
        )
    else:
        print(
            "!!! Flood-pixel numerator mismatch "
            "detected."
        )

    if len(changed_df) == 0:
        print(
            "✓ No binary labels change."
        )
    else:
        print(
            f"!!! {len(changed_df)} binary label(s) "
            "change under the canonical denominator."
        )

    print()
    print(
        "IMPORTANT:"
    )
    print(
        "This script is READ-ONLY."
    )
    print(
        "It does not modify labels, models, "
        "thresholds, or training files."
    )

    print()
    print(
        "Do NOT retrain the model yet."
    )

    print(
        "Use the full reconciliation results to "
        "confirm the label change set first."
    )

    print()
    print("=" * 100)
    print("DONE")
    print("=" * 100)


if __name__ == "__main__":
    main()