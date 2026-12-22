import json
import sys
from backend.utils.district_lookup import DistrictLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.projection_algorithm import WBModelWrapper, load_baselines, compute_future_projection

def main():
    print("Loading dependencies...")
    district_lookup = DistrictLookup()
    elevation_lookup = ElevationLookup()
    rainfall_lookup = RainfallLookup()
    wb_model = WBModelWrapper()
    baselines = load_baselines()

    test_coords = [
        {"lat": 25.0, "lon": 88.1333, "years_ahead": 2, "desc": "Malda"},
        {"lat": 22.5726, "lon": 88.3639, "years_ahead": 1, "desc": "Kolkata"},
        {"lat": 26.7271, "lon": 88.3953, "years_ahead": 3, "desc": "Darjeeling"}
    ]

    for coord in test_coords:
        print(f"\n--- Testing {coord['desc']} ({coord['lat']}, {coord['lon']}) for {coord['years_ahead']} year(s) ahead ---")
        result = compute_future_projection(
            coord["lat"], coord["lon"], coord["years_ahead"],
            district_lookup, elevation_lookup, rainfall_lookup, wb_model, baselines
        )
        print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
