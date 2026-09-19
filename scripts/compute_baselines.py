import os
import sys
import json
import numpy as np

sys.path.insert(0, os.path.abspath("."))
from backend.utils.rainfall_lookup import RainfallLookup
from backend.utils.district_lookup import DistrictLookup

def main():
    os.makedirs("data/projections", exist_ok=True)
    
    print("Loading data lookups...")
    rain = RainfallLookup()
    dist = DistrictLookup()
    
    # We only need it for WB districts for now, but we can do it globally for centroids
    # Actually, we can just compute it for WB centroids.
    col_state = "NAME_1" if "NAME_1" in dist.districts.columns else "ST_NM"
    col_dist = "NAME_2" if "NAME_2" in dist.districts.columns else "DISTRICT"
    
    wb_districts = dist.districts[dist.districts[col_state].str.contains("West Bengal", na=False)]
    
    results = {}
    years = [2018, 2019, 2020, 2021, 2022, 2023, 2024]
    
    print(f"Computing baselines for {len(wb_districts)} WB districts...")
    for idx, row in wb_districts.iterrows():
        district_name = dist._normalise_name(str(row[col_dist]))
        # Use centroid
        geom = row["geometry"]
        lat = geom.centroid.y
        lon = geom.centroid.x
        
        # Get history (seasonal total)
        history = rain.get_7year_history(lat, lon, start_month=6, end_month=10)
        
        # We need monthly trends? Future Scopes says "each monsoon month".
        # But our hydro score uses daily/weekly lag features.
        # "The WB district Model 3 can be run in future mode by feeding the projected rainfall lag features (T1d–T14d computed from the baseline) as input instead of real IMD values."
        # If we project a daily average, we can just say `projected_seasonal_total / 150 days = daily_avg`.
        # Let's compute the trend on the seasonal total.
        y_vals = [history.get(y, 0) for y in years]
        x_vals = np.array([0, 1, 2, 3, 4, 5, 6]) # corresponding to 2018-2024
        
        if sum(y_vals) == 0:
            slope, intercept = 0, 0
        else:
            slope, intercept = np.polyfit(x_vals, y_vals, 1)
        
        results[district_name] = {
            "mean_seasonal_rain": np.mean(y_vals),
            "trend_slope": slope,
            "intercept": intercept
        }
        
    with open("data/projections/wb_rainfall_baselines.json", "w") as f:
        json.dump(results, f, indent=2)
        
    print("Done. Saved to data/projections/wb_rainfall_baselines.json")

if __name__ == "__main__":
    main()
