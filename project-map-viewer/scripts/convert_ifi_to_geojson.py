"""
convert_ifi_to_geojson.py

Builds the canonical Flood History layer: joins West Bengal district
polygons with historical flood-event counts from the India Flood
Inventory (IFI v3), and writes the result as data/flood_history.geojson.

This is the ONLY source of the Flood History layer for this project --
resolves the ambiguity flagged earlier where a different, nonexistent
`data/map_data/flood_zones/` path was referenced in old documentation.

Run once (re-run if the source IFI CSV is updated):
    cd project-map-viewer
    python scripts/convert_ifi_to_geojson.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import geopandas as gpd

from backend import config


def _find_column(df_or_gdf, candidates):
    lower_map = {c.lower(): c for c in df_or_gdf.columns}
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


def main():
    print(f"Loading WB districts shapefile: {config.WB_DISTRICTS_SHP}")
    districts_gdf = gpd.read_file(config.WB_DISTRICTS_SHP)

    if districts_gdf.crs is not None and districts_gdf.crs.to_epsg() != 4326:
        districts_gdf = districts_gdf.to_crs(epsg=4326)

    district_col = _find_column(districts_gdf, config.DISTRICT_NAME_PROPERTY_CANDIDATES)
    if district_col is None:
        raise ValueError(
            f"Could not find a district-name column in {config.WB_DISTRICTS_SHP}. "
            f"Available columns: {list(districts_gdf.columns)}. "
            f"Add the correct name to DISTRICT_NAME_PROPERTY_CANDIDATES in config.py."
        )

    print(f"Loading IFI v3: {config.INDIA_FLOOD_INVENTORY_CSV}")
    ifi_df = pd.read_csv(config.INDIA_FLOOD_INVENTORY_CSV)
    ifi_df.columns = [c.strip() for c in ifi_df.columns]

    ifi_district_col = _find_column(ifi_df, ["Districts","District", "district"])
    ifi_state_col = _find_column(ifi_df, ["State", "state"])

    if ifi_district_col is None:
        raise ValueError(
            f"Could not find a 'District' column in {config.INDIA_FLOOD_INVENTORY_CSV}. "
            f"Available columns: {list(ifi_df.columns)}."
        )

    # Filter to West Bengal only, if a State column exists -- otherwise use
    # every row (harmless: districts not matching any WB polygon just won't
    # join below).
    if ifi_state_col is not None:
        wb_ifi = ifi_df[ifi_df[ifi_state_col].astype(str).str.strip().str.lower() == "west bengal"]
    else:
        wb_ifi = ifi_df

    event_counts = (
        wb_ifi[ifi_district_col]
        .astype(str).str.strip().str.lower()
        .value_counts()
        .rename("historical_event_count")
    )

    districts_gdf["_district_key"] = districts_gdf[district_col].astype(str).str.strip().str.lower()
    districts_gdf = districts_gdf.merge(
        event_counts, left_on="_district_key", right_index=True, how="left"
    )
    districts_gdf["historical_event_count"] = districts_gdf["historical_event_count"].fillna(0).astype(int)
    districts_gdf["historically_flood_prone"] = districts_gdf["historical_event_count"] > 0
    districts_gdf = districts_gdf.drop(columns=["_district_key"])

    # Keep the output GeoJSON small and predictable: district name,
    # event count, and the boolean flag, plus geometry.
    output_gdf = districts_gdf[[district_col, "historical_event_count", "historically_flood_prone", "geometry"]].rename(
        columns={district_col: "district"}
    )

    config.FLOOD_HISTORY_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    if config.FLOOD_HISTORY_GEOJSON.exists():
        config.FLOOD_HISTORY_GEOJSON.unlink()  # to_file with GeoJSON driver won't overwrite cleanly otherwise

    output_gdf.to_file(config.FLOOD_HISTORY_GEOJSON, driver="GeoJSON")

    print(f"\nWrote {config.FLOOD_HISTORY_GEOJSON}")
    print(f"{(output_gdf['historically_flood_prone']).sum()} of {len(output_gdf)} WB districts "
          f"have at least one recorded historical flood event.")


if __name__ == "__main__":
    main()
