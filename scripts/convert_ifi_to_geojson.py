import os
import geopandas as gpd

os.makedirs("frontend/data", exist_ok=True)

SHP_PATH = "data/map_data/flood_zones/india_flood_inventory_corrected.shp"
OUT_PATH = "frontend/data/flood_history.geojson"

print(f"Loading {SHP_PATH}...")
gdf = gpd.read_file(SHP_PATH)

# Keep only essential columns to reduce file size
cols = [c for c in ["state", "district", "main_cause", "cause_index",
                     "geometry"] if c in gdf.columns]
gdf  = gdf[cols]

# Simplify geometry to reduce file size (tolerance in degrees)
gdf["geometry"] = gdf["geometry"].simplify(0.01, preserve_topology=True)

gdf.to_file(OUT_PATH, driver="GeoJSON")
print(f"✓ Saved: {OUT_PATH}  ({os.path.getsize(OUT_PATH)//1024}KB)")
