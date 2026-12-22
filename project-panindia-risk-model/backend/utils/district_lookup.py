"""
district_lookup.py
All-India point-in-polygon district resolution + DFSI join.
"""

import re

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from backend import config


SHP_STATE_COLUMN = "ST_NM"
SHP_DISTRICT_COLUMN = "DISTRICT"


def _find_column(df, candidates):
    """
    Find a dataframe column using case-insensitive matching.
    """
    lower_map = {str(c).strip().lower(): c for c in df.columns}

    for candidate in candidates:
        key = str(candidate).strip().lower()
        if key in lower_map:
            return lower_map[key]

    return None


def _normalize_district_name(value):
    """
    Normalize district names for generic cross-source matching.

    This intentionally avoids any state-specific alias table.

    Examples:
        "North 24 Parganas" -> "north24parganas"
        "North-24 Parganas" -> "north24parganas"
        " North   24   Parganas " -> "north24parganas"
    """
    if value is None or pd.isna(value):
        return ""

    value = str(value).strip().lower()

    # Normalize common punctuation/spacing differences.
    value = re.sub(r"[^a-z0-9]+", "", value)

    return value


class DistrictLookup:
    def __init__(self):
        print(
            f"[district_lookup] loading shapefile: "
            f"{config.INDIA_DISTRICT_SHP}"
        )

        # ------------------------------------------------------------------
        # Load district boundaries
        # ------------------------------------------------------------------
        self.gdf = gpd.read_file(config.INDIA_DISTRICT_SHP)

        if self.gdf.crs is not None and self.gdf.crs.to_epsg() != 4326:
            self.gdf = self.gdf.to_crs(epsg=4326)

        if (
            SHP_STATE_COLUMN not in self.gdf.columns
            or SHP_DISTRICT_COLUMN not in self.gdf.columns
        ):
            raise ValueError(
                f"Expected columns "
                f"{SHP_STATE_COLUMN}/{SHP_DISTRICT_COLUMN} not found. "
                f"Available: {list(self.gdf.columns)}."
            )

        # ------------------------------------------------------------------
        # Load DFSI data
        # ------------------------------------------------------------------
        print(f"[district_lookup] loading DFSI: {config.DFSI_CSV}")

        self.dfsi_df = pd.read_csv(config.DFSI_CSV)
        self.dfsi_df.columns = [
            str(c).strip() for c in self.dfsi_df.columns
        ]

        # "Unnamed: 0" is intentionally included because the national
        # DFSI.csv uses that column for district names.
        self.dfsi_district_col = _find_column(
            self.dfsi_df,
            [
                "District",
                "district",
                "Unnamed: 0",
            ],
        )

        self.dfsi_score_col = _find_column(
            self.dfsi_df,
            [
                "DFSI",
                "DFSI_Score",
                "Severity_Index",
            ],
        )

        if self.dfsi_district_col is None:
            raise ValueError(
                "Could not identify the DFSI district column. "
                f"Available columns: {list(self.dfsi_df.columns)}."
            )

        if self.dfsi_score_col is None:
            raise ValueError(
                "Could not identify the DFSI score column. "
                f"Available columns: {list(self.dfsi_df.columns)}."
            )

        # ------------------------------------------------------------------
        # Precompute normalized DFSI district names.
        #
        # This allows generic matching without maintaining a state-specific
        # alias table.
        # ------------------------------------------------------------------
        self.dfsi_df["_normalized_district"] = (
            self.dfsi_df[self.dfsi_district_col]
            .apply(_normalize_district_name)
        )

        # Remove empty district names from the lookup table.
        self.dfsi_df = self.dfsi_df[
            self.dfsi_df["_normalized_district"] != ""
        ].copy()

        print(
            f"[district_lookup] DFSI district column: "
            f"{self.dfsi_district_col}"
        )
        print(
            f"[district_lookup] DFSI score column: "
            f"{self.dfsi_score_col}"
        )
        print(
            f"[district_lookup] ready -- "
            f"{len(self.gdf)} districts loaded."
        )

    def resolve(self, lat: float, lon: float):
        """
        Resolve latitude/longitude to district and state using
        point-in-polygon lookup.

        Returns:
            (district, state)

        If the point is outside all district polygons:
            (None, None)
        """
        point = Point(lon, lat)

        matches = self.gdf[self.gdf.contains(point)]

        if matches.empty:
            return None, None

        row = matches.iloc[0]

        return (
            str(row[SHP_DISTRICT_COLUMN]),
            str(row[SHP_STATE_COLUMN]),
        )

    def get_dfsi(self, district: str):
        """
        Look up DFSI score for a district using normalized district names.

        Returns:
            float DFSI score, or None if no match is found.
        """
        if (
            self.dfsi_district_col is None
            or self.dfsi_score_col is None
            or district is None
        ):
            return None

        normalized_district = _normalize_district_name(district)

        if not normalized_district:
            return None

        match = self.dfsi_df[
            self.dfsi_df["_normalized_district"]
            == normalized_district
        ]

        if match.empty:
            return None

        try:
            return float(match.iloc[0][self.dfsi_score_col])
        except (TypeError, ValueError):
            return None