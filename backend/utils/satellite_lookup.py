import os
import rasterio
import numpy as np

class SatelliteLookup:
    TIF_PATH_TEMPLATE = "data/image_processing/flood_extent/WB_flood_{year}.tif"
    LATEST_AVAILABLE_YEAR = 2025   # update as new Copernicus files are added

    def __init__(self):
        # We can optionally verify bounding boxes here
        pass

    def get(self, lat, lon, year=None):
        """
        Returns:
          flood_pixel_value   : 1 (flooded) or 0 (not flooded) at exact pin
          flood_extent_pct    : % of pixels within a roughly 5km radius that are flooded
          satellite_data_available : True only for WB locations with a TIF file
          source              : filename used
        """
        # West Bengal rough bounding box for quick rejection
        if not (21.0 <= lat <= 28.0 and 85.0 <= lon <= 90.0):
            return {
                "flood_pixel_value": 0,
                "flood_extent_pct": 0.0,
                "satellite_data_available": False,
                "source": "Out of Bounds"
            }

        # Determine the year to use
        if year is None:
            # Not in future mode, so we use the most recent available year up to current year
            import datetime
            current_year = datetime.datetime.now().year
            target_year = min(current_year, self.LATEST_AVAILABLE_YEAR)
            # Make sure the file exists; if not, walk back
            while target_year >= 2018:
                file_path = self.TIF_PATH_TEMPLATE.format(year=target_year)
                if os.path.exists(file_path):
                    break
                target_year -= 1
        else:
            target_year = year

        file_path = self.TIF_PATH_TEMPLATE.format(year=target_year)
        if not os.path.exists(file_path):
            return {
                "flood_pixel_value": 0,
                "flood_extent_pct": 0.0,
                "satellite_data_available": False,
                "source": "No file"
            }

        try:
            with rasterio.open(file_path) as src:
                # Get row and col for lat/lon
                row, col = src.index(lon, lat)
                
                # Check if point is actually within the raster
                if row < 0 or col < 0 or row >= src.height or col >= src.width:
                    return {
                        "flood_pixel_value": 0,
                        "flood_extent_pct": 0.0,
                        "satellite_data_available": False,
                        "source": "Out of Bounds (Raster)"
                    }
                
                # Read 5km window. Resolution is likely ~10m or 30m. Let's assume a ~50 pixel window (roughly 1.5km if 30m, 500m if 10m).
                # To be safer computationally, we'll read a 100x100 window.
                window_size = 100
                r_start = max(0, row - window_size // 2)
                r_end = min(src.height, row + window_size // 2)
                c_start = max(0, col - window_size // 2)
                c_end = min(src.width, col + window_size // 2)
                
                # Read the window
                from rasterio.windows import Window
                w = Window.from_slices((r_start, r_end), (c_start, c_end))
                data = src.read(1, window=w)
                
                # Extract pixel value
                # Note: row/col relative to window
                rel_row = row - r_start
                rel_col = col - c_start
                flood_pixel_value = int(data[rel_row, rel_col]) if data[rel_row, rel_col] > 0 else 0
                
                # Calculate extent
                valid_data = data[data != src.nodata] if src.nodata is not None else data
                if len(valid_data) > 0:
                    flood_extent_pct = float(np.sum(valid_data > 0)) / valid_data.size * 100.0
                else:
                    flood_extent_pct = 0.0
                    
                return {
                    "flood_pixel_value": 1 if flood_pixel_value > 0 else 0,
                    "flood_extent_pct": round(flood_extent_pct, 2),
                    "satellite_data_available": True,
                    "source": os.path.basename(file_path)
                }
        except Exception as e:
            print(f"Error reading satellite TIF for {lat}, {lon}: {e}")
            return {
                "flood_pixel_value": 0,
                "flood_extent_pct": 0.0,
                "satellite_data_available": False,
                "source": "Error"
            }
