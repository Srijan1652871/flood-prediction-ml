"""
cross_validate_rainfall.py

Runs RainfallLookup against a handful of well-known West Bengal locations
and writes the results to reports/rainfall_crossvalidation.csv.

This script does NOT automatically prove correctness -- there's no bundled
ground-truth file to diff against. It produces numbers for YOU to sanity
check against IMD's own published district rainfall normals. Look for:
  - Monsoon totals in a plausible range for West Bengal (roughly 800-2500mm
    for most districts; hill districts like Darjeeling can run higher)
  - No wild, unexplained swings between adjacent years at the same point
  - `missing_days` staying at 0 or near-0 -- a large value strongly
    suggests a byte-order problem (see GRID_DTYPE in backend/config.py)

Run:
    cd project-rainfall-history
    python scripts/cross_validate_rainfall.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from backend.rainfall_lookup import RainfallLookup

TEST_LOCATIONS = {
    "Kolkata":     (22.5726, 88.3639),
    "Malda":       (25.0000, 88.1333),
    "Darjeeling":  (27.0410, 88.2663),
    "Jalpaiguri":  (26.5199, 88.7297),
    "Murshidabad": (24.1750, 88.2800),
    "Purulia":     (23.3320, 86.3650),  # drier western district, useful contrast
}

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "reports" / "rainfall_crossvalidation.csv"


def main():
    print("Loading rainfall grids (this takes a few seconds)...")
    lookup = RainfallLookup()

    rows = []
    for name, (lat, lon) in TEST_LOCATIONS.items():
        print(f"\n{name} ({lat}, {lon})")
        result = lookup.get_7year_history(lat, lon)

        for year, total in result["monsoon_totals_mm"].items():
            rows.append({
                "location": name,
                "lat": lat,
                "lon": lon,
                "year": year,
                "monsoon_total_mm": total,
            })
            print(f"  {year}: {total} mm")

        print(f"  7-year average: {result['seven_year_average_mm']} mm")
        if result["warnings"]:
            print(f"  WARNINGS: {result['warnings']}")

        rows.append({
            "location": name,
            "lat": lat,
            "lon": lon,
            "year": "7yr_average",
            "monsoon_total_mm": result["seven_year_average_mm"],
        })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUTPUT_PATH, index=False)
    print(f"\nWrote {OUTPUT_PATH}")
    print("Now compare a few of these totals against IMD's published district rainfall normals.")


if __name__ == "__main__":
    main()
