"""
satellite_lookup.py

Reads the Copernicus GFM WB_flood_2025.tif flood mask for the live
Satellite Flood Extent Score component. `read_year_tif()` is also
imported directly by the training/validation scripts to read the
2018-2024 (and 2025-holdout) masks for label generation.
"""

import rasterio
from rasterio.windows import Window

from backend import config


def read_year_tif(year: int):
    """Opens WB_flood_{year}.tif. Use as a context manager (`with`) or
    call .close() when done -- callers own the lifecycle."""
    filepath = config.FLOOD_EXTENT_DIR / config.WB_FLOOD_TIF_TEMPLATE.format(year=year)
    if not filepath.exists():
        raise FileNotFoundError(f"Missing flood extent file: {filepath}")
    return rasterio.open(filepath)


class SatelliteLookup:
    """Live-inference lookup against the 2025 flood mask ONLY. For
    training-time label generation across 2018-2024, use read_year_tif()
    directly (see scripts/generate_labels_from_sentinel.py)."""

    def __init__(self):
        print("[satellite_lookup] opening WB_flood_2025.tif")
        self.dataset = read_year_tif(2025)
        self.bounds = self.dataset.bounds

    def get_flood_status(self, lat: float, lon: float, window_size: int = None):
        if window_size is None:
            window_size = config.SAT_WINDOW_SIZE_PX

        if not (self.bounds.left <= lon <= self.bounds.right and self.bounds.bottom <= lat <= self.bounds.top):
            return None  # outside satellite coverage -- caller falls back to 3-component score

        row, col = self.dataset.index(lon, lat)

        point_val = next(self.dataset.sample([(lon, lat)]))[0]
        is_flood_pixel = (point_val == config.FLOOD_PIXEL_VALUE)

        half = window_size // 2
        window = Window(col - half, row - half, window_size, window_size)
        arr = self.dataset.read(1, window=window, boundless=True, fill_value=0)
        flooded_ratio = float((arr == config.FLOOD_PIXEL_VALUE).sum()) / arr.size if arr.size > 0 else 0.0

        base_points = config.SAT_BASE_POINTS if is_flood_pixel else 0.0
        extra_points = flooded_ratio * (config.SAT_MAX - config.SAT_BASE_POINTS)
        score = min(config.SAT_MAX, base_points + extra_points)

        return {
            "is_flood_pixel": bool(is_flood_pixel),
            "window_flooded_pct": round(flooded_ratio * 100, 1),
            "satellite_score": round(score, 1),
        }
