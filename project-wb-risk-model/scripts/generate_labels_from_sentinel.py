"""
generate_labels_from_sentinel.py

Builds the WB training label set from real Copernicus GFM flood-extent
rasters (2018-2024) + real IMD rainfall. See the design note at the top
of this document for exactly how `month` and `flood` are assigned --
short version: one flood mask per YEAR, so flood=1 is assigned only to
each flooded district-year's single peak-rainfall monsoon month.

Output: data/generated/wb_flood_labels_2018_2024_enriched.csv
(project-local -- does NOT write into the shared data-lake)

Run:
    cd project-wb-risk-model
    python scripts/generate_labels_from_sentinel.py
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from backend.utils.flood_label import district_flood_fraction

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.satellite_lookup import read_year_tif

def main():
    print("Loading WB district shapefile + DFSI ...")
    district_lookup = DistrictLookup()
    print("Preloading rainfall grids ...")
    rainfall_lookup = RainfallLookup()

    district_names = district_lookup.all_district_names()
    centroids = district_lookup.all_district_centroids()

    rows = []
    for year in config.TRAINING_YEARS:
        print(f"\n=== {year} ===")
        with read_year_tif(year) as tif_dataset:
            for district in district_names:
                district_geom = district_lookup.gdf[
                    district_lookup.gdf[district_lookup.district_col] == district
                ].geometry.iloc[0]

                flood_fraction = district_flood_fraction(tif_dataset, district_geom)
                flooded_this_year = flood_fraction >= config.FLOOD_PIXEL_THRESHOLD

                lat, lon = centroids[district]
                monthly_totals = {
                    month: rainfall_lookup.get_monthly_total(lat, lon, year, month)
                    for month in config.MONSOON_MONTHS
                }
                peak_month = max(monthly_totals, key=monthly_totals.get)
                dfsi_score = district_lookup.get_dfsi(district) or 0.0

                for month in config.MONSOON_MONTHS:
                    last_day = date(year, month, 28)  # always valid, keeps 14-day lag window in-month
                    rain_features, _ = rainfall_lookup.get_lag_and_sum_features(lat, lon, last_day)
                    flood_label = 1 if (flooded_this_year and month == peak_month) else 0

                    rows.append({
                        "district": district,
                        "year": year,
                        "month": month,
                        "dfsi_score": dfsi_score,
                        **rain_features,
                        "flood": flood_label,
                        "_lat": lat, "_lon": lon,
                    })

                print(f"  {district}: flood_fraction={flood_fraction:.3f} "
                      f"flooded={'YES' if flooded_this_year else 'no'} peak_month={peak_month}")

    print("\nFilling elevation per district (one DEM read per district, not per row) ...")
    elevation_lookup = ElevationLookup()
    elev_cache = {}
    for row in rows:
        key = row["district"]
        if key not in elev_cache:
            elev_m, _source = elevation_lookup.get_elevation(row["_lat"], row["_lon"])
            elev_cache[key] = elev_m if elev_m is not None else 0.0
        row["elevation"] = elev_cache[key]
        del row["_lat"], row["_lon"]

    df = pd.DataFrame(rows)
    config.GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.ENRICHED_LABELS_CSV, index=False)

    print(f"\nWrote {config.ENRICHED_LABELS_CSV}")
    print(f"{len(df)} rows, {int(df['flood'].sum())} positive (flood=1), "
          f"{len(df) - int(df['flood'].sum())} negative (flood=0).")


if __name__ == "__main__":
    main()
