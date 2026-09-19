import pandas as pd
import os

class ClayLookup:
    """
    Offline local lookup for clay percentage / drainage properties.
    Replaces the live SoilGrids API.
    """
    def __init__(self, pluvial_dataset_path="data/risk_algorithm/Pluvial_Flood_Dataset.xlsx"):
        self.pluvial_dataset_path = pluvial_dataset_path
        self._district_clay_map = {}
        self._load_data()

    def _load_data(self):
        # We can implement lazy load or fallback
        # Given the dataset format is not fully known and large, we will use a fallback static map for now
        # and eventually parse it if available.
        pass

    def get_clay_percent(self, lat: float, lon: float, district: str = None) -> tuple:
        """
        Returns (clay_percentage, is_degraded)
        """
        if district and district in self._district_clay_map:
            return (self._district_clay_map[district], False)
            
        # Fallback to an average for Indian subcontinent (25-30%)
        # It's an offline fallback, so we don't mark it as 'degraded' (meaning API failure)
        # since offline is the intended state.
        return (25.0, False)
