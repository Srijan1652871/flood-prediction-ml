"""
elevation_lookup.py

Point-sampling reader for the merged NASA SRTM DEM. Uses rasterio's
.sample() so the 292MB raster is never fully loaded into memory -- only
the requested pixel is read from disk per call.
"""

import rasterio
from backend import config


class ElevationLookup:
    def __init__(self):
        print(f"[elevation_lookup] opening DEM: {config.DEM_TIF}")
        self.dataset = rasterio.open(config.DEM_TIF)
        self.bounds = self.dataset.bounds
        self.nodata = self.dataset.nodata
        print(f"[elevation_lookup] ready -- coverage lat {self.bounds.bottom:.2f}-{self.bounds.top:.2f}, "
              f"lon {self.bounds.left:.2f}-{self.bounds.right:.2f}")

    def get_elevation(self, lat: float, lon: float):
        """Returns (elevation_m: float|None, source: str)."""
        if not (self.bounds.left <= lon <= self.bounds.right and self.bounds.bottom <= lat <= self.bounds.top):
            return None, "out_of_dem_coverage"

        value = next(self.dataset.sample([(lon, lat)]))[0]

        if self.nodata is not None and value == self.nodata:
            return None, "nodata"
        if value < -400:  # sanity guard against garbage reads
            return None, "nodata"

        return float(value), "dem"
