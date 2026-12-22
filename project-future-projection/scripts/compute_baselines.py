"""
compute_baselines.py

Fits a per-WB-district linear trend (monsoon total rainfall vs. year,
2018-2024) and saves it to data/wb_rainfall_baselines.json. This is
what projection_algorithm.py scales rainfall by.

A 7-point fit projected even 3 years out is a rough directional trend,
not a precise forecast -- the R^2 saved alongside each slope is there
specifically so you can see which districts have a trend worth trusting
(check for r_squared < 0.1 warnings printed below) versus which are
close to noise.

Run:
    cd project-future-projection
    python scripts/compute_baselines.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.utils.rainfall_lookup import RainfallLookup


def main():
    print("Loading WB district shapefile ...")
    district_lookup = DistrictLookup()
    print("Preloading rainfall grids ...")
    rainfall_lookup = RainfallLookup()

    district_names = district_lookup.all_district_names()
    centroids = district_lookup.all_district_centroids()

    baselines = {}
    weak_fit_warnings = []

    for district in district_names:
        lat, lon = centroids[district]

        yearly_totals = []
        for year in config.TRAINING_YEARS:
            monsoon_total = sum(
                rainfall_lookup.get_monthly_total(lat, lon, year, month)
                for month in config.MONSOON_MONTHS
            )
            yearly_totals.append(monsoon_total)

        years_arr = np.array(config.TRAINING_YEARS, dtype=float)
        totals_arr = np.array(yearly_totals, dtype=float)

        slope, intercept = np.polyfit(years_arr, totals_arr, 1)

        predicted = slope * years_arr + intercept
        ss_res = float(np.sum((totals_arr - predicted) ** 2))
        ss_tot = float(np.sum((totals_arr - totals_arr.mean()) ** 2))
        r_squared = (1 - ss_res / ss_tot) if ss_tot > 0 else 0.0

        baseline_total_mm_actual = float(totals_arr[-1])  # real BASELINE_YEAR (2024) total

        baselines[district] = {
            "slope_mm_per_year": round(float(slope), 3),
            "intercept": round(float(intercept), 3),
            "baseline_year": config.BASELINE_YEAR,
            "baseline_total_mm_actual": round(baseline_total_mm_actual, 2),
            "years_used": config.TRAINING_YEARS,
            "yearly_totals_mm": [round(t, 2) for t in yearly_totals],
            "r_squared": round(float(r_squared), 4),
        }

        if r_squared < 0.1:
            weak_fit_warnings.append(
                f"{district}: r_squared={r_squared:.3f} -- trend is close to noise, "
                f"projections for this district should be treated with extra caution."
            )

        print(f"  {district}: slope={slope:.2f} mm/yr, r^2={r_squared:.3f}, "
              f"{config.BASELINE_YEAR} actual={baseline_total_mm_actual:.1f}mm")

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.BASELINES_JSON, "w") as f:
        json.dump(baselines, f, indent=2)

    print(f"\nWrote {config.BASELINES_JSON} ({len(baselines)} districts)")
    if weak_fit_warnings:
        print(f"\n{len(weak_fit_warnings)} district(s) with a weak trend fit (r^2 < 0.1):")
        for w in weak_fit_warnings:
            print(f"  {w}")


if __name__ == "__main__":
    main()
