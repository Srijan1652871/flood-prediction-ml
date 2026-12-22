"""
district_lookup.py
Same as project-wb-risk-model's current (fixed) version -- WB-only
point-in-polygon + normalized DFSI join (handles DFSI.csv's
"Unnamed: 0" district column and WB-specific spelling drift).
"""

import re

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from backend import config


SHP_DISTRICT_COLUMN_CANDIDATES = ["district", "District", "DISTRICT", "NAME_2", "District_Name"]

DFSI_DISTRICT_COLUMN_CANDIDATES = ["District", "district", "District_Name", "Unnamed: 0"]
DFSI_SCORE_COLUMN_CANDIDATES = ["DFSI", "DFSI_Score", "dfsi_score", "Severity_Index"]


def _find_column(df, candidates):
    lower_map = {str(c).strip().lower(): c for c in df.columns}
    for candidate in candidates:
        key = candidate.strip().lower()
        if key in lower_map:
            return lower_map[key]
    return None


def _normalize_district_name(name):
    if name is None:
        return ""
    name = str(name).strip().lower()
    name = name.replace("*", "")
    name = re.sub(r"\s+", " ", name).strip()

    aliases = {
        "darjeeling": "darjiling",
        "malda": "maldah",
        "north 24 parganas": "north twenty four pargan",
        "south 24 parganas": "south twenty four pargan",
        "paschim medinipur": "medinipur west",
        "purulia": "puruliya",
    }
    if name in aliases:
        name = aliases[name]

    name = name.replace("&", " and ").replace("-", " ").replace("_", " ")
    name = re.sub(r"\s+", " ", name).strip()
    return name.replace(" ", "")


class DistrictLookup:
    def __init__(self):
        print(f"[district_lookup] loading WB shapefile: {config.WB_DISTRICTS_SHP}")
        self.gdf = gpd.read_file(config.WB_DISTRICTS_SHP)
        if self.gdf.crs is not None and self.gdf.crs.to_epsg() != 4326:
            self.gdf = self.gdf.to_crs(epsg=4326)

        self.district_col = _find_column(self.gdf, SHP_DISTRICT_COLUMN_CANDIDATES)
        if self.district_col is None:
            raise ValueError(
                f"Could not find a district-name column in {config.WB_DISTRICTS_SHP}. "
                f"Available columns: {list(self.gdf.columns)}."
            )

        self.dfsi_df = pd.read_csv(config.DFSI_CSV)
        self.dfsi_df.columns = [str(c).strip() for c in self.dfsi_df.columns]
        self.dfsi_district_col = _find_column(self.dfsi_df, DFSI_DISTRICT_COLUMN_CANDIDATES)
        self.dfsi_score_col = _find_column(self.dfsi_df, DFSI_SCORE_COLUMN_CANDIDATES)

        if self.dfsi_district_col is None or self.dfsi_score_col is None:
            raise ValueError(
                f"Could not find DFSI district/score columns. Available: {list(self.dfsi_df.columns)}"
            )

        self.dfsi_df["_normalized_district"] = (
            self.dfsi_df[self.dfsi_district_col].astype(str).map(_normalize_district_name)
        )

        print(f"[district_lookup] ready -- {len(self.gdf)} WB district polygons loaded.")

    def resolve(self, lat: float, lon: float):
        point = Point(lon, lat)
        matches = self.gdf[self.gdf.contains(point)]
        if matches.empty:
            return None
        return str(matches.iloc[0][self.district_col])

    def get_dfsi(self, district: str):
        if self.dfsi_district_col is None or self.dfsi_score_col is None or district is None:
            return None
        normalized = _normalize_district_name(district)
        match = self.dfsi_df[self.dfsi_df["_normalized_district"] == normalized]
        if match.empty:
            return None
        try:
            value = float(match.iloc[0][self.dfsi_score_col])
            return None if pd.isna(value) else value
        except (TypeError, ValueError):
            return None

    def all_district_centroids(self):
        centroids = {}
        for _, row in self.gdf.iterrows():
            name = str(row[self.district_col])
            centroid = row.geometry.centroid
            centroids[name] = (centroid.y, centroid.x)
        return centroids

    def all_district_names(self):
        return sorted(self.gdf[self.district_col].astype(str).unique().tolist())
