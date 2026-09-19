# backend/utils/rainfall_lookup.py
# ============================================================
# Usage:
#   from backend.utils.rainfall_lookup import RainfallLookup
#   rf = RainfallLookup()
#
#   mm = rf.get_daily(date_str='2024-09-18', lat=22.57, lon=88.36)
#   avg = rf.get_annual_average(lat=22.57, lon=88.36)
#   history = rf.get_7year_history(lat=22.57, lon=88.36)
# ============================================================

import os
import numpy as np
from datetime import datetime, date

try:
    import imdlib as imd
    IMDLIB_AVAILABLE = True
except ImportError:
    IMDLIB_AVAILABLE = False
    print("WARNING: imdlib not installed. pip install imdlib")


class RainfallLookup:
    """
    Reads IMD 0.25° gridded rainfall data from local .grd files.

    Grid specification (fixed by IMD):
        Lat range : 6.5°N – 38.5°N  (129 grid points, step 0.25°)
        Lon range : 66.5°E – 100.0°E (134 grid points, step 0.25°)
        Resolution: 0.25° ≈ 27.5 km per cell
    """

    # IMD grid specification — do not change
    LAT_START = 6.5
    LON_START = 66.5
    STEP      = 0.25
    N_LAT     = 129
    N_LON     = 134

    ANNUAL_DIR = "data/risk_algorithm/rainfall/annual/"
    DAILY_DIR  = "data/risk_algorithm/rainfall/daily_2025/"

    YEARS      = list(range(2018, 2025))   # 2018–2024

    def __init__(self):
        if not IMDLIB_AVAILABLE:
            raise ImportError("imdlib is required. Run: pip install imdlib")
        self._cache = {}   # year → xarray dataset (loaded on demand)
        print("RainfallLookup initialised.")

    def _lat_to_idx(self, lat: float) -> int:
        """Convert latitude to IMD grid row index."""
        return round((lat - self.LAT_START) / self.STEP)

    def _lon_to_idx(self, lon: float) -> int:
        """Convert longitude to IMD grid column index."""
        return round((lon - self.LON_START) / self.STEP)

    def _load_year(self, year: int):
        """Load a year's data into cache (lazy loading)."""
        if year in self._cache:
            return self._cache[year]

        if year in self.YEARS:
            file_dir = self.ANNUAL_DIR
            fn_format = "yearwise"
        elif year == 2025:
            file_dir = self.DAILY_DIR
            fn_format = "daily"
        else:
            raise ValueError(f"Year {year} not available. Use 2018–2025.")

        if not os.path.isdir(file_dir):
            raise FileNotFoundError(
                f"Rainfall directory not found: {file_dir}\n"
                f"Check your data folder structure."
            )

        data = imd.open_data(
            "rain", year, year,
            fn_format=fn_format,
            file_dir=file_dir
        )
        self._cache[year] = data.get_xarray()
        return self._cache[year]

    def get_daily(self, date_str: str, lat: float, lon: float) -> float:
        """
        Return rainfall in mm for a specific date and location.

        Args:
            date_str : 'YYYY-MM-DD'
            lat      : latitude (6.5–38.5°N)
            lon      : longitude (66.5–100.0°E)

        Returns:
            Rainfall in mm (float). Returns 0.0 if no data.
        """
        year = int(date_str[:4])

        try:
            ds   = self._load_year(year)
            val  = float(
                ds['rain'].sel(time=date_str, method="nearest")
                  .interp(lat=lat, lon=lon)
                  .values
            )
            return max(0.0, round(val, 2)) if not np.isnan(val) else 0.0
        except Exception as e:
            print(f"Rainfall lookup failed ({date_str}, {lat}, {lon}): {e}")
            return 0.0

    def get_seasonal_total(self,
                           year: int,
                           lat: float,
                           lon: float,
                           start_month: int = 6,
                           end_month:   int = 10) -> float:
        """
        Return total monsoon-season rainfall (mm) for a given year.

        Default window: June–October (months 6–10).
        Used to build the annual rainfall bar chart in the frontend.
        """
        try:
            ds = self._load_year(year)

            # Filter to monsoon months
            ds_season = ds.sel(
                time=(ds.time.dt.month >= start_month) &
                     (ds.time.dt.month <= end_month)
            )

            total = float(
                ds_season['rain'].interp(lat=lat, lon=lon)
                         .sum()
                         .values
            )
            return max(0.0, round(total, 1)) if not np.isnan(total) else 0.0

        except Exception as e:
            print(f"Seasonal total failed (year={year}, {lat},{lon}): {e}")
            return 0.0

    def get_7year_history(self,
                          lat: float,
                          lon: float,
                          start_month: int = 6,
                          end_month:   int = 10) -> dict:
        """
        Return monsoon-season rainfall totals for 2018–2024.

        Used by the frontend bar chart (Phase 4 Task D).
        Returns dict: {year: total_mm, ...}
        """
        result = {}
        for year in self.YEARS:
            result[year] = self.get_seasonal_total(
                year, lat, lon, start_month, end_month
            )
        return result

    def get_annual_average(self,
                           lat: float,
                           lon: float,
                           start_month: int = 6,
                           end_month:   int = 10) -> float:
        """
        Return 7-year average monsoon rainfall (2018–2024).
        Used to flag above/below-average years in the frontend.
        """
        history = self.get_7year_history(lat, lon, start_month, end_month)
        vals    = [v for v in history.values() if v > 0]
        return round(sum(vals) / len(vals), 1) if vals else 0.0

    def get_lag_features(self,
                         date_str: str,
                         lat: float,
                         lon: float) -> dict:
        """
        Return antecedent rainfall lag features for ML model input.

        Computes:  3-day sum, 7-day sum, 14-day sum, and
                   lag values t-1, t-3, t-7 days before date_str.

        Used in Phase 2 to build ML training features.
        Used in Phase 3 to build the feature vector per API request.
        """
        from datetime import timedelta

        ref_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        features = {}

        # Individual lag days
        for lag in [1, 3, 7]:
            d = (ref_date - timedelta(days=lag)).strftime("%Y-%m-%d")
            features[f"rain_lag_t{lag}"] = self.get_daily(d, lat, lon)

        # Rolling sums
        for window in [3, 7, 14]:
            total = 0.0
            for d in range(1, window + 1):
                day = (ref_date - timedelta(days=d)).strftime("%Y-%m-%d")
                total += self.get_daily(day, lat, lon)
            features[f"rain_sum_{window}d"] = round(total, 2)

        return features


# ── Standalone test ───────────────────────────────────────────
if __name__ == "__main__":
    rf = RainfallLookup()

    # Test 1 — daily lookup on a known flood event date
    print("Test 1: Daily rainfall on 2024-09-18 (WB flood event)")
    rain = rf.get_daily("2024-09-18", 22.57, 88.36)
    print(f"  Kolkata 18 Sep 2024: {rain} mm  (expect > 30mm)")

    # Test 2 — seasonal total for 2024
    print("\nTest 2: 2024 monsoon total for Kolkata")
    total = rf.get_seasonal_total(2024, 22.57, 88.36)
    print(f"  Jun–Oct 2024 total: {total} mm")

    # Test 3 — 7-year history
    print("\nTest 3: 7-year monsoon history for Howrah")
    history = rf.get_7year_history(22.58, 88.31)
    for yr, mm in history.items():
        bar = "█" * int(mm / 100)
        print(f"  {yr}: {mm:7.1f} mm  {bar}")

    # Test 4 — lag features for ML
    print("\nTest 4: Lag features for 2024-09-18 Kolkata")
    lags = rf.get_lag_features("2024-09-18", 22.57, 88.36)
    for k, v in lags.items():
        print(f"  {k}: {v} mm")
