"""
rainfall_lookup.py

Point-value + lag/sum feature computation from IMD 0.25-degree gridded
rainfall. Reads the full-year 2018-2024 annual files AND the individual
daily 2025 files. Same binary format as project-rainfall-history -- run
that project's cross_validate_rainfall.py first if you haven't already
confirmed GRID_DTYPE is correct for your files.
"""

import calendar
from datetime import date, timedelta

import numpy as np

from backend import config


def _is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_year(year):
    return 366 if _is_leap(year) else 365


def _latlon_to_index(lat, lon):
    lat_idx = int(round((lat - config.GRID_LAT_START) / config.GRID_RESOLUTION))
    lon_idx = int(round((lon - config.GRID_LON_START) / config.GRID_RESOLUTION))
    lat_idx = max(0, min(config.GRID_NLAT - 1, lat_idx))
    lon_idx = max(0, min(config.GRID_NLON - 1, lon_idx))
    return lat_idx, lon_idx


class RainfallLookup:
    def __init__(self):
        self._annual_cache = {}
        self._daily_2025_cache = {}
        print("[rainfall_lookup] preloading annual grids 2018-2024 ...")
        for year in config.TRAINING_YEARS:
            self._annual_cache[year] = self._read_annual_year(year)
        print("[rainfall_lookup] ready.")

    def _read_annual_year(self, year):
        filepath = config.RAINFALL_ANNUAL_DIR / config.RAINFALL_ANNUAL_FILENAME_TEMPLATE.format(year=year)
        if not filepath.exists():
            raise FileNotFoundError(f"Missing annual rainfall file: {filepath}")
        n_days = _days_in_year(year)
        expected = n_days * config.GRID_NLAT * config.GRID_NLON
        raw = np.fromfile(filepath, dtype=config.GRID_DTYPE, count=expected)
        if raw.size != expected:
            raise ValueError(f"{filepath.name}: expected {expected} values, got {raw.size}.")
        return raw.reshape(n_days, config.GRID_NLAT, config.GRID_NLON)

    def _read_daily_2025(self, month, day):
        key = (month, day)
        if key not in self._daily_2025_cache:
            filepath = config.RAINFALL_DAILY_2025_DIR / config.RAINFALL_DAILY_2025_FILENAME_TEMPLATE.format(mm=month, dd=day)
            if not filepath.exists():
                self._daily_2025_cache[key] = None
            else:
                expected = config.GRID_NLAT * config.GRID_NLON
                raw = np.fromfile(filepath, dtype=config.GRID_DTYPE, count=expected)
                if raw.size != expected:
                    raise ValueError(f"{filepath.name}: expected {expected} values, got {raw.size}.")
                self._daily_2025_cache[key] = raw.reshape(config.GRID_NLAT, config.GRID_NLON)
        return self._daily_2025_cache[key]

    def get_daily_value(self, lat: float, lon: float, d: date):
        """Returns (mm: float|None, source: str) for a single calendar date."""
        lat_idx, lon_idx = _latlon_to_index(lat, lon)

        if d.year in self._annual_cache:
            grid = self._annual_cache[d.year]
            day_idx = d.timetuple().tm_yday - 1
            value = grid[day_idx, lat_idx, lon_idx]
            if value <= config.MISSING_VALUE + 1.0:
                return None, "missing"
            return float(value), "imd_annual"

        if d.year == 2025:
            daily_grid = self._read_daily_2025(d.month, d.day)
            if daily_grid is None:
                return None, "missing_daily_file"
            value = daily_grid[lat_idx, lon_idx]
            if value <= config.MISSING_VALUE + 1.0:
                return None, "missing"
            return float(value), "imd_daily_2025"

        return None, "year_not_covered"

    def get_lag_and_sum_features(self, lat: float, lon: float, end_date: date):
        """
        rain_lag_t1/t3/t7  -- single-day value exactly N days before end_date
        rain_sum_3d/7d/14d -- cumulative sum over the N days ending on (and
                               including) end_date
        Returns (features: dict, warnings: list[str]).
        """
        warnings_set = set()

        def day_value(d):
            val, source = self.get_daily_value(lat, lon, d)
            if val is None:
                warnings_set.add(f"{d.isoformat()}: {source}")
                return 0.0
            return val

        lag_t1 = day_value(end_date - timedelta(days=1))
        lag_t3 = day_value(end_date - timedelta(days=3))
        lag_t7 = day_value(end_date - timedelta(days=7))

        sum_3d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 3))
        sum_7d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 7))
        sum_14d = sum(day_value(end_date - timedelta(days=i)) for i in range(0, 14))

        features = {
            "rain_lag_t1": round(lag_t1, 2),
            "rain_lag_t3": round(lag_t3, 2),
            "rain_lag_t7": round(lag_t7, 2),
            "rain_sum_3d": round(sum_3d, 2),
            "rain_sum_7d": round(sum_7d, 2),
            "rain_sum_14d": round(sum_14d, 2),
        }
        return features, sorted(warnings_set)

    def get_monthly_total(self, lat: float, lon: float, year: int, month: int):
        """Used by generate_labels_from_sentinel.py to find each district-year's
        peak-rainfall monsoon month. Annual-file years only."""
        if year not in self._annual_cache:
            return 0.0
        grid = self._annual_cache[year]
        lat_idx, lon_idx = _latlon_to_index(lat, lon)

        n_days_in_month = calendar.monthrange(year, month)[1]
        total = 0.0
        for day in range(1, n_days_in_month + 1):
            d = date(year, month, day)
            day_idx = d.timetuple().tm_yday - 1
            value = grid[day_idx, lat_idx, lon_idx]
            if value > config.MISSING_VALUE + 1.0:
                total += value
        return round(total, 2)
