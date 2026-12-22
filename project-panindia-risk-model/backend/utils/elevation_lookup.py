"""
elevation_lookup.py

Local DEM first, Open-Elevation API fallback for anything outside the
DEM's coverage bbox (lat 21-27N, lon 85-89E). Most of India falls
OUTSIDE this box, so the fallback is the common path for this project,
not an edge case -- every live response reports which source was used.
"""

import requests
import rasterio

from backend import config


class ElevationLookup:
    def __init__(self):
        print(f"[elevation_lookup] opening DEM: {config.DEM_TIF}")
        self.dataset = rasterio.open(config.DEM_TIF)
        self.bounds = self.dataset.bounds
        self.nodata = self.dataset.nodata
        print(f"[elevation_lookup] DEM coverage: lat {self.bounds.bottom:.2f}-{self.bounds.top:.2f}, "
              f"lon {self.bounds.left:.2f}-{self.bounds.right:.2f} -- everything outside this "
              f"uses the Open-Elevation API fallback.")

    def get_elevation(self, lat: float, lon: float):
        """Returns (elevation_m: float|None, source: str)."""
        if self.bounds.left <= lon <= self.bounds.right and self.bounds.bottom <= lat <= self.bounds.top:
            value = next(self.dataset.sample([(lon, lat)]))[0]
            if not (self.nodata is not None and value == self.nodata) and value >= -400:
                return float(value), "dem"

        try:
            resp = requests.get(
                "https://api.open-elevation.com/api/v1/lookup",
                params={"locations": f"{lat},{lon}"},
                timeout=6,
            )
            if resp.status_code == 200:
                results = resp.json().get("results", [])
                if results:
                    return float(results[0]["elevation"]), "open_elevation_api"
        except requests.RequestException:
            pass

        return None, "unavailable"
