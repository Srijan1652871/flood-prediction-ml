import sys
from pathlib import Path

# Add project root to Python path so "backend" can be imported
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


from backend.risk_algorithm import compute_risk, WBModel
from backend.utils.district_lookup import DistrictLookup
from backend.utils.elevation_lookup import ElevationLookup
from backend.utils.rainfall_lookup import RainfallLookup
from backend.satellite_lookup import SatelliteLookup


# ---------------------------------------------------------
# Test locations
# ---------------------------------------------------------

LOCATIONS = [
    {
        "name": "Kolkata",
        "lat": 22.5726,
        "lon": 88.3639,
    },
    {
        "name": "Howrah",
        "lat": 22.5958,
        "lon": 88.2636,
    },
    {
        "name": "Siliguri",
        "lat": 26.7271,
        "lon": 88.3953,
    },
    {
        "name": "Darjeeling",
        "lat": 27.0410,
        "lon": 88.2663,
    },
    {
        "name": "Malda",
        "lat": 25.0108,
        "lon": 88.1411,
    },
    {
        "name": "Murshidabad",
        "lat": 24.1750,
        "lon": 88.2802,
    },
    {
        "name": "Durgapur",
        "lat": 23.5204,
        "lon": 87.3119,
    },
    {
        "name": "Purulia",
        "lat": 23.3321,
        "lon": 86.3652,
    },
    {
        "name": "Midnapore",
        "lat": 22.4250,
        "lon": 87.3191,
    },
    {
        "name": "Digha",
        "lat": 21.6270,
        "lon": 87.5074,
    },
]


# ---------------------------------------------------------
# Initialize the same components required by compute_risk()
# ---------------------------------------------------------

print("=" * 70)
print("INITIALIZING FLOOD RISK MODEL")
print("=" * 70)

print("\nLoading district lookup...")
district_lookup = DistrictLookup()

print("Loading elevation lookup...")
elevation_lookup = ElevationLookup()

print("Loading rainfall lookup...")
rainfall_lookup = RainfallLookup()

print("Loading satellite lookup...")
satellite_lookup = SatelliteLookup()

print("Loading WB RandomForest model...")
wb_model = WBModel()

print("\nAll model components initialized successfully.")


# ---------------------------------------------------------
# Run tests
# ---------------------------------------------------------

results = []

for location in LOCATIONS:

    name = location["name"]
    lat = location["lat"]
    lon = location["lon"]

    print("\n")
    print("=" * 70)
    print(f"LOCATION: {name}")
    print(f"Coordinates: {lat}, {lon}")
    print("=" * 70)

    try:

        result = compute_risk(
            lat=lat,
            lon=lon,
            district_lookup=district_lookup,
            elevation_lookup=elevation_lookup,
            rainfall_lookup=rainfall_lookup,
            satellite_lookup=satellite_lookup,
            wb_model=wb_model,
        )

        # -------------------------------------------------
        # Coordinate resolution
        # -------------------------------------------------

        if not result.get("resolved", False):

            print("\nNOT RESOLVED")
            print(result.get("message", "Unknown resolution error"))
            continue

        # -------------------------------------------------
        # Basic risk result
        # -------------------------------------------------

        district = result.get("district")
        risk_score = result.get("risk_score")
        risk_label = result.get("risk_label")

        print(f"\nDistrict        : {district}")
        print(f"Risk Score      : {risk_score}/100")
        print(f"Risk Label      : {risk_label}")

        # -------------------------------------------------
        # Component scores
        # -------------------------------------------------

        print("\nComponent Scores:")

        components = result.get("contributing_factors", {})

        for component_name, component_data in components.items():

            score = component_data.get("score")
            maximum = component_data.get("max")

            print(
                f"  {component_name.capitalize():15s}: "
                f"{score}/{maximum}"
            )

        # -------------------------------------------------
        # WB RandomForest result
        # -------------------------------------------------

        wb_result = result.get("wb_model", {})

        print("\nWB RandomForest:")

        if "error" in wb_result:

            print(f"  Error            : {wb_result['error']}")

        else:

            probability = wb_result.get("flood_probability")
            predicted = wb_result.get("flood_predicted")

            print(f"  Flood Probability: {probability}%")
            print(f"  Flood Predicted  : {predicted}")

            if "district_code_used" in wb_result:
                print(
                    f"  District Code    : "
                    f"{wb_result['district_code_used']}"
                )

            # -------------------------------------------------
            # SHAP breakdown
            # -------------------------------------------------

            shap_breakdown = wb_result.get("shap_breakdown_pct")

            if shap_breakdown:

                print("\n  SHAP Breakdown:")

                for bucket, percentage in shap_breakdown.items():

                    print(
                        f"    {bucket:15s}: "
                        f"{percentage}%"
                    )

        # -------------------------------------------------
        # Raw input values
        # -------------------------------------------------

        raw_inputs = result.get("raw_inputs", {})

        print("\nRaw Inputs:")

        print(
            f"  Elevation       : "
            f"{raw_inputs.get('elevation_m')}"
        )

        print(
            f"  Elevation Source: "
            f"{raw_inputs.get('elevation_source')}"
        )

        print(
            f"  Clay %          : "
            f"{raw_inputs.get('clay_pct')}"
        )

        print(
            f"  R-Factor        : "
            f"{raw_inputs.get('r_factor')}"
        )

        print(
            f"  Pressure        : "
            f"{raw_inputs.get('pressure_hpa')} hPa"
        )

        print(
            f"  Pressure Source : "
            f"{raw_inputs.get('pressure_source')}"
        )

        print(
            f"  Rain 7d         : "
            f"{raw_inputs.get('rain_sum_7d')}"
        )

        print(
            f"  Rain 14d        : "
            f"{raw_inputs.get('rain_sum_14d')}"
        )

        # -------------------------------------------------
        # Satellite
        # -------------------------------------------------

        print(
            f"\nSatellite Available: "
            f"{result.get('satellite_available')}"
        )

        # -------------------------------------------------
        # Scoring date
        # -------------------------------------------------

        print(
            f"Scoring Date       : "
            f"{result.get('scoring_date')}"
        )

        print(
            f"Proxy Date         : "
            f"{result.get('scoring_date_is_proxy')}"
        )

        # -------------------------------------------------
        # Warnings
        # -------------------------------------------------

        warnings = result.get("warnings", [])

        if warnings:

            print("\nWarnings:")

            for warning in warnings:
                print(f"  - {warning}")

        # -------------------------------------------------
        # Save compact result for summary
        # -------------------------------------------------

        results.append(
            {
                "location": name,
                "district": district,
                "risk_score": risk_score,
                "risk_label": risk_label,
                "flood_probability": wb_result.get(
                    "flood_probability"
                ),
                "flood_predicted": wb_result.get(
                    "flood_predicted"
                ),
            }
        )

    except Exception as e:

        print("\nERROR")
        print(f"Type   : {type(e).__name__}")
        print(f"Message: {e}")

        results.append(
            {
                "location": name,
                "district": "ERROR",
                "risk_score": None,
                "risk_label": "ERROR",
                "flood_probability": None,
                "flood_predicted": None,
            }
        )


# ---------------------------------------------------------
# Final summary
# ---------------------------------------------------------

print("\n\n")
print("=" * 90)
print("FINAL SUMMARY")
print("=" * 90)

print(
    f"{'Location':15s} "
    f"{'District':25s} "
    f"{'Risk':10s} "
    f"{'Score':8s} "
    f"{'Flood %':10s} "
    f"{'Predicted'}"
)

print("-" * 90)

for result in results:

    print(
        f"{result['location']:15s} "
        f"{str(result['district']):25s} "
        f"{str(result['risk_label']):10s} "
        f"{str(result['risk_score']):8s} "
        f"{str(result['flood_probability']):10s} "
        f"{str(result['flood_predicted'])}"
    )

print("=" * 90)