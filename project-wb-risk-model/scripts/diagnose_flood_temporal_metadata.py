"""
diagnose_flood_temporal_metadata.py

READ-ONLY audit of the temporal information available in the flood datasets.

Checks:
1. Metadata/tags of WB_flood_2018.tif ... WB_flood_2025.tif
2. Raster CRS, bounds, dimensions, resolution, dtype and nodata
3. Whether raster metadata contains date/time/event information
4. IndoFloods flood-event CSV columns and date ranges
5. IndoFloods event years, event durations and available temporal fields
6. Whether IndoFloods contains obvious West Bengal / district / coordinate fields
7. Whether the existing WB label CSV contains temporal/event fields

IMPORTANT:
- Does NOT modify any dataset.
- Does NOT modify labels.
- Does NOT modify config.py.
- Does NOT modify the production model.

Run:
    python scripts/diagnose_flood_temporal_metadata.py
"""

import sys
from pathlib import Path
from collections import Counter

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent),
)

import numpy as np
import pandas as pd
import rasterio

from backend import config


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _print_section(title):
    print("\n")
    print("=" * 90)
    print(title)
    print("=" * 90)


def _find_existing_file(candidates):
    for path in candidates:
        if path.exists():
            return path
    return None


def _safe_lower(value):
    return str(value).strip().lower()


# ---------------------------------------------------------------------------
# 1. Flood raster audit
# ---------------------------------------------------------------------------

def audit_flood_rasters():
    _print_section(
        "1. WB FLOOD RASTER TEMPORAL / METADATA AUDIT"
    )

    flood_dir = config.FLOOD_EXTENT_DIR

    print(f"Flood extent directory:")
    print(f"  {flood_dir}")

    if not flood_dir.exists():
        print("ERROR: flood extent directory does not exist.")
        return pd.DataFrame()

    rows = []

    for year in range(2018, 2026):

        filepath = (
            flood_dir
            / config.WB_FLOOD_TIF_TEMPLATE.format(
                year=year
            )
        )

        print("\n" + "-" * 90)
        print(f"YEAR {year}")
        print(f"File: {filepath}")

        if not filepath.exists():
            print("  MISSING")
            continue

        try:
            with rasterio.open(filepath) as src:

                print(f"  Driver      : {src.driver}")
                print(f"  CRS         : {src.crs}")
                print(f"  Width       : {src.width}")
                print(f"  Height      : {src.height}")
                print(f"  Count       : {src.count}")
                print(f"  Dtype       : {src.dtypes}")
                print(f"  Nodata      : {src.nodata}")
                print(f"  Resolution  : {src.res}")
                print(f"  Bounds      : {src.bounds}")
                print(f"  Transform   : {src.transform}")

                print("\n  Dataset metadata:")

                if src.tags():
                    for key, value in sorted(
                        src.tags().items()
                    ):
                        print(
                            f"    {key} = {value}"
                        )
                else:
                    print(
                        "    <no dataset-level tags>"
                    )

                print("\n  Band 1 metadata:")

                band_tags = src.tags(
                    1
                )

                if band_tags:
                    for key, value in sorted(
                        band_tags.items()
                    ):
                        print(
                            f"    {key} = {value}"
                        )
                else:
                    print(
                        "    <no band-level tags>"
                    )

                # Image statistics
                band = src.read(
                    1,
                    masked=False,
                )

                unique_values, counts = (
                    np.unique(
                        band,
                        return_counts=True,
                    )
                )

                print("\n  Unique values:")

                # Avoid dumping huge arrays if something unexpected
                # is present.
                if len(unique_values) <= 20:
                    for value, count in zip(
                        unique_values,
                        counts,
                    ):
                        print(
                            f"    {value!r}: "
                            f"{int(count):,} pixels"
                        )
                else:
                    print(
                        f"    {len(unique_values):,} "
                        "unique values"
                    )

                # Search metadata keys/values for temporal terms.
                metadata_text = " ".join(
                    [
                        str(src.tags()),
                        str(src.tags(1)),
                    ]
                ).lower()

                temporal_keywords = [
                    "date",
                    "time",
                    "datetime",
                    "acquisition",
                    "acquired",
                    "start",
                    "end",
                    "event",
                    "timestamp",
                    "sensing",
                    "orbit",
                    "product",
                ]

                temporal_matches = [
                    keyword
                    for keyword in temporal_keywords
                    if keyword in metadata_text
                ]

                if temporal_matches:
                    print(
                        "\n  Temporal metadata keywords found:"
                    )

                    for keyword in sorted(
                        set(temporal_matches)
                    ):
                        print(
                            f"    - {keyword}"
                        )
                else:
                    print(
                        "\n  No obvious temporal metadata "
                        "keywords found."
                    )

                rows.append(
                    {
                        "year": year,
                        "file": filepath.name,
                        "width": src.width,
                        "height": src.height,
                        "crs": str(src.crs),
                        "dtype": str(
                            src.dtypes[0]
                        ),
                        "nodata": src.nodata,
                        "x_resolution":
                            src.res[0],
                        "y_resolution":
                            src.res[1],
                        "bounds_left":
                            src.bounds.left,
                        "bounds_right":
                            src.bounds.right,
                        "bounds_bottom":
                            src.bounds.bottom,
                        "bounds_top":
                            src.bounds.top,
                        "dataset_tags":
                            str(src.tags()),
                        "band_tags":
                            str(src.tags(1)),
                        "temporal_keywords":
                            ",".join(
                                sorted(
                                    set(
                                        temporal_matches
                                    )
                                )
                            ),
                        "unique_values":
                            len(unique_values),
                    }
                )

        except Exception as exc:
            print(
                f"  ERROR reading raster: {exc}"
            )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 2. IndoFloods audit
# ---------------------------------------------------------------------------

def audit_indofloods():
    _print_section(
        "2. INDOFLOODS TEMPORAL / SPATIAL FIELD AUDIT"
    )

    indofloods_dir = (
        config.DATA_LAKE_PATH
        / "indofloods"
    )

    event_path = (
        indofloods_dir
        / "floodevents_indofloods.csv"
    )

    precipitation_path = (
        indofloods_dir
        / "precipitation_variables_indofloods.csv"
    )

    print(
        f"Directory: {indofloods_dir}"
    )

    # ---------------------------------------------------------------
    # Flood events
    # ---------------------------------------------------------------

    if not event_path.exists():

        print(
            f"\nMissing: {event_path}"
        )

        events = None

    else:

        print(
            f"\nReading:\n  {event_path}"
        )

        events = pd.read_csv(
            event_path
        )

        print(
            f"\nShape: {events.shape}"
        )

        print(
            "\nColumns:"
        )

        for column in events.columns:
            print(
                f"  - {column}"
            )

        print(
            "\nDtypes:"
        )

        print(
            events.dtypes.to_string()
        )

        print(
            "\nFirst 5 rows:"
        )

        print(
            events.head().to_string(
                index=False
            )
        )

        print(
            "\nPotential temporal columns:"
        )

        temporal_candidates = []

        for column in events.columns:

            name = _safe_lower(
                column
            )

            if any(
                term in name
                for term in [
                    "date",
                    "time",
                    "year",
                    "month",
                    "day",
                    "start",
                    "end",
                    "duration",
                ]
            ):
                temporal_candidates.append(
                    column
                )

        if temporal_candidates:
            for column in temporal_candidates:
                print(
                    f"  - {column}"
                )
        else:
            print(
                "  <none detected>"
            )

        # Try parsing date-like columns.
        print(
            "\nDate-like column ranges:"
        )

        for column in temporal_candidates:

            name = _safe_lower(
                column
            )

            if (
                "date" in name
                or "time" in name
                or "start" in name
                or "end" in name
            ):

                parsed = pd.to_datetime(
                    events[column],
                    errors="coerce",
                )

                valid = parsed.notna()

                if valid.any():

                    print(
                        f"  {column}: "
                        f"{parsed[valid].min()} "
                        f"-> "
                        f"{parsed[valid].max()} "
                        f"({int(valid.sum()):,} "
                        f"parseable)"
                    )

        # Geographic / station fields
        print(
            "\nPotential geographic/station columns:"
        )

        geo_candidates = []

        for column in events.columns:

            name = _safe_lower(
                column
            )

            if any(
                term in name
                for term in [
                    "station",
                    "gauge",
                    "district",
                    "state",
                    "location",
                    "lat",
                    "lon",
                    "longitude",
                    "latitude",
                    "river",
                    "basin",
                    "country",
                    "site",
                ]
            ):
                geo_candidates.append(
                    column
                )

        if geo_candidates:
            for column in geo_candidates:

                print(
                    f"\n  {column}:"
                )

                try:
                    print(
                        events[
                            column
                        ]
                        .dropna()
                        .astype(str)
                        .drop_duplicates()
                        .head(20)
                        .to_string(
                            index=False
                        )
                    )
                except Exception:
                    print(
                        "    <unable to inspect>"
                    )
        else:
            print(
                "  <none detected>"
            )

        # West Bengal textual matches
        print(
            "\nWest Bengal-related textual matches:"
        )

        wb_terms = [
            "west bengal",
            "westbengal",
            "wb",
            "kolkata",
            "malda",
            "maldah",
            "murshidabad",
            "nadia",
            "hooghly",
            "howrah",
            "bankura",
            "birbhum",
            "darjeeling",
            "jalpaiguri",
            "cooch behar",
            "coochbehar",
            "medinipur",
            "bardhaman",
            "burdwan",
            "purulia",
            "dinajpur",
            "parganas",
        ]

        matched_columns = []

        for column in events.columns:

            if events[column].dtype == object:

                series = (
                    events[column]
                    .astype(str)
                    .str.lower()
                )

                matches = series[
                    series.apply(
                        lambda value:
                            any(
                                term in value
                                for term in wb_terms
                            )
                    )
                ]

                if not matches.empty:

                    matched_columns.append(
                        column
                    )

                    print(
                        f"\n  Column: {column}"
                    )

                    print(
                        matches
                        .drop_duplicates()
                        .head(50)
                        .to_string(
                            index=False
                        )
                    )

        if not matched_columns:
            print(
                "  No obvious West Bengal "
                "textual matches found."
            )

    # ---------------------------------------------------------------
    # Precipitation companion
    # ---------------------------------------------------------------

    if not precipitation_path.exists():

        print(
            f"\nMissing: {precipitation_path}"
        )

        precipitation = None

    else:

        print(
            f"\nReading:\n  {precipitation_path}"
        )

        precipitation = pd.read_csv(
            precipitation_path
        )

        print(
            f"\nShape: "
            f"{precipitation.shape}"
        )

        print(
            "\nColumns:"
        )

        for column in precipitation.columns:
            print(
                f"  - {column}"
            )

        print(
            "\nFirst 5 rows:"
        )

        print(
            precipitation.head().to_string(
                index=False
            )
        )

        rainfall_columns = [
            column
            for column in precipitation.columns
            if any(
                token in _safe_lower(
                    column
                )
                for token in [
                    "t1",
                    "t2",
                    "t3",
                    "t4",
                    "t5",
                    "t6",
                    "t7",
                    "t8",
                    "t9",
                    "t10",
                    "rain",
                    "precip",
                ]
            )
        ]

        print(
            "\nRainfall / precipitation columns:"
        )

        for column in rainfall_columns:
            print(
                f"  - {column}"
            )

        if events is not None:

            common = sorted(
                set(
                    events.columns
                )
                & set(
                    precipitation.columns
                )
            )

            print(
                "\nColumns shared by "
                "flood-events and precipitation files:"
            )

            if common:
                for column in common:
                    print(
                        f"  - {column}"
                    )
            else:
                print(
                    "  <none>"
                )

    return events, precipitation


# ---------------------------------------------------------------------------
# 3. Existing WB labels audit
# ---------------------------------------------------------------------------

def audit_existing_labels():
    _print_section(
        "3. EXISTING WB LABEL FILE TEMPORAL AUDIT"
    )

    candidates = [
        config.ENRICHED_LABELS_CSV,

        config.DATA_LAKE_PATH
        / "ml-training"
        / "wb_flood_labels_2018_2024_enriched.csv",

        config.DATA_LAKE_PATH
        / "ml-training"
        / "wb_flood_labels_2018_2024.csv",
    ]

    seen = set()

    for path in candidates:

        path = Path(path)

        if path in seen:
            continue

        seen.add(path)

        if not path.exists():
            continue

        print(
            f"\nFILE:\n  {path}"
        )

        try:
            df = pd.read_csv(
                path
            )

            print(
                f"Shape: {df.shape}"
            )

            print(
                "Columns:"
            )

            for column in df.columns:
                print(
                    f"  - {column}"
                )

            print(
                "\nFirst 5 rows:"
            )

            print(
                df.head().to_string(
                    index=False
                )
            )

            temporal_columns = []

            for column in df.columns:

                name = _safe_lower(
                    column
                )

                if any(
                    term in name
                    for term in [
                        "date",
                        "time",
                        "event",
                        "start",
                        "end",
                    ]
                ):
                    temporal_columns.append(
                        column
                    )

            print(
                "\nPotential event/date columns:"
            )

            if temporal_columns:
                for column in temporal_columns:
                    print(
                        f"  - {column}"
                    )
            else:
                print(
                    "  <none>"
                )

        except Exception as exc:
            print(
                f"ERROR: {exc}"
            )


# ---------------------------------------------------------------------------
# 4. Raster-vs-event conclusion helper
# ---------------------------------------------------------------------------

def print_interpretation(
    raster_df,
):
    _print_section(
        "4. AUDIT INTERPRETATION"
    )

    if raster_df.empty:
        print(
            "No flood rasters were successfully inspected."
        )
        return

    temporal_rows = raster_df[
        raster_df[
            "temporal_keywords"
        ].astype(str).str.len() > 0
    ]

    print(
        f"Rasters inspected: "
        f"{len(raster_df)}"
    )

    print(
        f"Rasters with obvious temporal "
        f"metadata keywords: "
        f"{len(temporal_rows)}"
    )

    if temporal_rows.empty:

        print(
            "\nRESULT:"
        )

        print(
            "  The raster files appear to provide "
            "spatial flood extent snapshots only."
        )

        print(
            "  Their filenames identify the YEAR, "
            "but the raster metadata does not expose "
            "an event/acquisition date."
        )

        print(
            "\nTherefore:"
        )

        print(
            "  - We should NOT invent an event date."
        )

        print(
            "  - The current peak-rainfall-month "
            "assignment remains a proxy."
        )

        print(
            "  - The next possible source of actual "
            "event timing is an external event dataset."
        )

    else:

        print(
            "\nRESULT:"
        )

        print(
            "  At least one raster contains "
            "temporal metadata."
        )

        print(
            "  Inspect the printed tags above before "
            "changing label generation."
        )

    print(
        "\nIMPORTANT:"
    )

    print(
        "  This diagnostic does not determine that "
        "any IndoFloods event corresponds to a "
        "particular WB raster."
    )

    print(
        "  A spatial/temporal join must be demonstrated "
        "before IndoFloods can be used as WB ground truth."
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():

    print("=" * 90)
    print(
        "WEST BENGAL FLOOD TEMPORAL-DATA AUDIT"
    )
    print("=" * 90)

    print(
        "\nREAD-ONLY."
    )

    print(
        "No production model, labels, config, "
        "or datasets will be modified."
    )

    raster_df = (
        audit_flood_rasters()
    )

    audit_indofloods()

    audit_existing_labels()

    print_interpretation(
        raster_df
    )

    # ---------------------------------------------------------------
    # Save raster metadata report
    # ---------------------------------------------------------------

    config.REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        config.REPORTS_DIR
        / "flood_temporal_raster_metadata.csv"
    )

    raster_df.to_csv(
        output_path,
        index=False,
    )

    print("\n")
    print("=" * 90)
    print(
        "AUDIT COMPLETE"
    )
    print("=" * 90)

    print(
        f"\nRaster metadata report:"
    )

    print(
        output_path
    )


if __name__ == "__main__":
    main()