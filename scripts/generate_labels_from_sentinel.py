import rasterio
import rasterio.mask
import geopandas as gpd
import pandas as pd
import numpy as np

def main():
    print("Loading shapefile...")
    gdf = gpd.read_file('data/map_data/boundaries/west_bengal_districts.shp')
    col_dist = "district"

    records = []

    print("Processing rasters...")
    for year in range(2018, 2026):
        raster_path = f'data/image_processing/flood_extent/WB_flood_{year}.tif'
        try:
            with rasterio.open(raster_path) as src:
                # Reproject shapefile to match raster CRS if necessary
                gdf_proj = gdf.to_crs(src.crs)
                
                for idx, row in gdf_proj.iterrows():
                    dist_name = row[col_dist]
                    geom = row.geometry
                    
                    try:
                        out_image, out_transform = rasterio.mask.mask(src, [geom], crop=True)
                        
                        # Assuming the nodata value is properly handled or we just count positive pixels
                        nodata = src.nodata
                        
                        if nodata is not None:
                            valid_mask = (out_image != nodata)
                        else:
                            valid_mask = np.ones_like(out_image, dtype=bool)
                            
                        data = out_image[valid_mask]
                        
                        if len(data) > 0:
                            flooded_pixels = (data > 0).sum()
                            pct = float(flooded_pixels) / len(data)
                        else:
                            pct = 0.0
                            
                        records.append({
                            "district": dist_name,
                            "year": year,
                            "flood_extent_pct": pct
                        })
                    except ValueError:
                        # District outside raster bounds
                        records.append({
                            "district": dist_name,
                            "year": year,
                            "flood_extent_pct": 0.0
                        })
        except Exception as e:
            print(f"Skipping {year}: {e}")

    df_new = pd.DataFrame(records)
    df_new["district"] = df_new["district"].astype(str).str.strip().str.title()
    
    print("Loading existing labels...")
    df_old = pd.read_csv('data/ml_training/wb_flood_labels_2018_2024.csv')
    df_old["district"] = df_old["district"].astype(str).str.strip().str.title()

    print("Merging datasets...")
    df_merged = pd.merge(df_old, df_new, on=["district", "year"], how="outer")
    
    # Fill NaNs for any missing records
    df_merged["flood_extent_pct"] = df_merged["flood_extent_pct"].fillna(0.0)
    
    # The new rows might have NaN for the original 'flood' binary target.
    # We create a synthetic binary target for missing values: flood if extent > 15%
    if 'flood' in df_merged.columns:
        df_merged.loc[df_merged['flood'].isna() & (df_merged['flood_extent_pct'] > 0.15), 'flood'] = 1
        df_merged.loc[df_merged['flood'].isna() & (df_merged['flood_extent_pct'] <= 0.15), 'flood'] = 0
        df_merged['flood'] = df_merged['flood'].astype(int)

    if 'month' in df_merged.columns:
        df_merged['month'] = df_merged['month'].fillna(9)


    out_path = 'data/ml_training/wb_flood_labels_2018_2024_enriched.csv'
    df_merged.to_csv(out_path, index=False)
    print(f"Enriched dataset saved to {out_path}!")

if __name__ == "__main__":
    main()
