"""
rainfall_lookup.py

Reads IMD 0.25-degree gridded daily rainfall binaries directly (no imdlib
dependency -- see the note at the top of this document for why) and
computes monsoon-season (June-October) rainfall totals for a pinned
(lat, lon), across the years in config.HISTORY_YEARS.

Instantiated ONCE at Flask startup (see app.py). All 7 years are loaded
into memory up front (~170MB total) so per-request lookups are fast.
"""

from datetime import date
from pathlib import Path

import numpy as np

from backend import config


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_year(year: int) -> int:
    return 366 if _is_leap(year) else 365


def _year_filepath(year: int) -> Path:
    return (
        config.RAINFALL_ANNUAL_DIR
        / config.RAINFALL_FILENAME_TEMPLATE.format(year=year)
    )


def _read_year_grid(year: int) -> np.ndarray:
    """Reads one year's .grd file into a (days, GRID_NLAT, GRID_NLON) array."""
    filepath = _year_filepath(year)
    if not filepath.exists():
        raise FileNotFoundError(
            f"Missing rainfall grid file for {year}: {filepath}. "
            f"Check RAINFALL_ANNUAL_DIR and RAINFALL_FILENAME_TEMPLATE in config.py."
        )

    n_days = _days_in_year(year)
    expected_values = n_days * config.GRID_NLAT * config.GRID_NLON

    raw = np.fromfile(filepath, dtype=config.GRID_DTYPE, count=expected_values)

    if raw.size != expected_values:
        raise ValueError(
            f"{filepath.name}: expected {expected_values} float values "
            f"({n_days} days x {config.GRID_NLAT} x {config.GRID_NLON}) but read {raw.size}. "
            f"The file may be corrupt, or GRID_NLAT/GRID_NLON/GRID_DTYPE in config.py "
            f"don't match this file's actual format."
        )

    return raw.reshape(n_days, config.GRID_NLAT, config.GRID_NLON)


def _latlon_to_index(lat: float, lon: float):
    """Nearest-grid-cell lookup. Out-of-range coordinates are clamped to the
    nearest edge cell rather than raising -- callers should sanity-check
    that the pinned point is actually within India before trusting the
    result, e.g. via project-dfsi-proneness's district resolution."""
    lat_idx = int(round((lat - config.GRID_LAT_START) / config.GRID_RESOLUTION))
    lon_idx = int(round((lon - config.GRID_LON_START) / config.GRID_RESOLUTION))
    lat_idx = max(0, min(config.GRID_NLAT - 1, lat_idx))
    lon_idx = max(0, min(config.GRID_NLON - 1, lon_idx))
    return lat_idx, lon_idx


def _monsoon_day_range(year: int):
    start = date(year, *config.MONSOON_START_MONTH_DAY).timetuple().tm_yday - 1
    end = date(year, *config.MONSOON_END_MONTH_DAY).timetuple().tm_yday - 1
    return start, end  # 0-indexed, inclusive


class RainfallLookup:
    def __init__(self):
        self._year_grids = {}
        print(f"[rainfall_lookup] loading {len(config.HISTORY_YEARS)} year(s) of grid data...")
        for year in config.HISTORY_YEARS:
            print(f"[rainfall_lookup]   {year} ...")
            self._year_grids[year] = _read_year_grid(year)
        print("[rainfall_lookup] ready.")

    def get_7year_history(self, lat: float, lon: float):
        lat_idx, lon_idx = _latlon_to_index(lat, lon)

        monsoon_totals_mm = {}
        warnings = []

        for year in config.HISTORY_YEARS:
            grid = self._year_grids[year]
            start_idx, end_idx = _monsoon_day_range(year)
            daily_values = grid[start_idx:end_idx + 1, lat_idx, lon_idx]

            valid_mask = daily_values > (config.MISSING_VALUE + 1.0)
            valid_values = daily_values[valid_mask]
            missing_days = int((~valid_mask).sum())

            if valid_values.size == 0:
                monsoon_totals_mm[year] = None
                warnings.append(f"{year}: no valid data at this grid cell (all {missing_days} days missing)")
            else:
                monsoon_totals_mm[year] = round(float(valid_values.sum()), 1)
                if missing_days > 0:
                    warnings.append(f"{year}: {missing_days} missing day(s) excluded from total")

        valid_totals = [v for v in monsoon_totals_mm.values() if v is not None]
        seven_year_average_mm = round(sum(valid_totals) / len(valid_totals), 1) if valid_totals else None

        deviations = {}
        if seven_year_average_mm is not None:
            for year, total in monsoon_totals_mm.items():
                if total is not None:
                    deviations[year] = round(total - seven_year_average_mm, 1)

        return {
            "lat": lat,
            "lon": lon,
            "grid_cell": {"lat_idx": lat_idx, "lon_idx": lon_idx},
            "monsoon_window": f"{config.MONSOON_START_MONTH_DAY[0]}/{config.MONSOON_START_MONTH_DAY[1]} - "
                               f"{config.MONSOON_END_MONTH_DAY[0]}/{config.MONSOON_END_MONTH_DAY[1]}",
            "monsoon_totals_mm": monsoon_totals_mm,
            "seven_year_average_mm": seven_year_average_mm,
            "deviation_from_average_mm": deviations,
            "warnings": warnings,
        }
