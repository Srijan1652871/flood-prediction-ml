"""
district_lookup.py

WB-only point-in-polygon district resolution + DFSI join.

Also exposes district centroids and the full district name list,
used by train_wb_model.py to build the district encoder.
"""

import re

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from backend import config


SHP_DISTRICT_COLUMN_CANDIDATES = [
    "district",
    "District",
    "DISTRICT",
    "NAME_2",
    "District_Name",
]

# Actual DFSI.csv structure:
#
#   Unnamed: 0  -> district name
#   State_Name  -> state
#   DFSI        -> DFSI score
#
DFSI_DISTRICT_COLUMN_CANDIDATES = [
    "District",
    "district",
    "District_Name",
    "Unnamed: 0",
]

DFSI_SCORE_COLUMN_CANDIDATES = [
    "DFSI",
    "DFSI_Score",
    "dfsi_score",
    "Severity_Index",
]


def _find_column(df, candidates):
    """Find a dataframe column using case-insensitive matching."""

    lower_map = {
        str(c).strip().lower(): c
        for c in df.columns
    }

    for candidate in candidates:
        key = candidate.strip().lower()

        if key in lower_map:
            return lower_map[key]

    return None


def _normalize_district_name(name):
    """
    Normalize district names for matching between the WB shapefile
    and DFSI.csv.

    Handles known naming differences in the DFSI source.
    """

    if name is None:
        return ""

    name = str(name).strip().lower()

    # Remove trailing '*' used in some DFSI district names.
    name = name.replace("*", "")

    # Normalize whitespace before alias lookup.
    name = re.sub(r"\s+", " ", name).strip()

    # Known West Bengal DFSI naming differences.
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

    # Normalize punctuation/formatting.
    name = name.replace("&", " and ")
    name = name.replace("-", " ")
    name = name.replace("_", " ")

    name = re.sub(r"\s+", " ", name).strip()

    # Remove spaces for final comparison.
    return name.replace(" ", "")


class DistrictLookup:
    def __init__(self):
        print(
            f"[district_lookup] loading WB shapefile: "
            f"{config.WB_DISTRICTS_SHP}"
        )

        self.gdf = gpd.read_file(
            config.WB_DISTRICTS_SHP
        )

        if (
            self.gdf.crs is not None
            and self.gdf.crs.to_epsg() != 4326
        ):
            self.gdf = self.gdf.to_crs(
                epsg=4326
            )

        self.district_col = _find_column(
            self.gdf,
            SHP_DISTRICT_COLUMN_CANDIDATES,
        )

        if self.district_col is None:
            raise ValueError(
                f"Could not find a district-name column in "
                f"{config.WB_DISTRICTS_SHP}. "
                f"Available columns: {list(self.gdf.columns)}."
            )

        print(
            f"[district_lookup] loading DFSI.csv: "
            f"{config.DFSI_CSV}"
        )

        self.dfsi_df = pd.read_csv(
            config.DFSI_CSV
        )

        self.dfsi_df.columns = [
            str(c).strip()
            for c in self.dfsi_df.columns
        ]

        self.dfsi_district_col = _find_column(
            self.dfsi_df,
            DFSI_DISTRICT_COLUMN_CANDIDATES,
        )

        self.dfsi_score_col = _find_column(
            self.dfsi_df,
            DFSI_SCORE_COLUMN_CANDIDATES,
        )

        if self.dfsi_district_col is None:
            raise ValueError(
                "Could not find the district-name column "
                "in DFSI.csv. "
                f"Available columns: {list(self.dfsi_df.columns)}"
            )

        if self.dfsi_score_col is None:
            raise ValueError(
                "Could not find the DFSI score column "
                "in DFSI.csv. "
                f"Available columns: {list(self.dfsi_df.columns)}"
            )

        # -----------------------------------------------------
        # Build normalized DFSI lookup table once.
        # -----------------------------------------------------
        self.dfsi_df["_normalized_district"] = (
            self.dfsi_df[
                self.dfsi_district_col
            ]
            .astype(str)
            .map(_normalize_district_name)
        )

        print(
            f"[district_lookup] DFSI district column: "
            f"{self.dfsi_district_col}"
        )

        print(
            f"[district_lookup] DFSI score column: "
            f"{self.dfsi_score_col}"
        )

        # -----------------------------------------------------
        # Diagnostic: verify every WB district has a DFSI match.
        # -----------------------------------------------------
        print(
            "[district_lookup] checking WB district -> "
            "DFSI matches ..."
        )

        for district in sorted(
            self.gdf[
                self.district_col
            ]
            .astype(str)
            .unique()
        ):
            normalized = _normalize_district_name(
                district
            )

            match = self.dfsi_df[
                self.dfsi_df[
                    "_normalized_district"
                ] == normalized
            ]

            if match.empty:
                print(
                    f"[district_lookup] WARNING: "
                    f"no DFSI match for '{district}'"
                )
            else:
                try:
                    value = float(
                        match.iloc[0][
                            self.dfsi_score_col
                        ]
                    )

                    print(
                        f"[district_lookup] "
                        f"{district} -> "
                        f"DFSI {value:.6f}"
                    )

                except (TypeError, ValueError):
                    print(
                        f"[district_lookup] WARNING: "
                        f"invalid DFSI value for "
                        f"'{district}'"
                    )

        print(
            f"[district_lookup] ready -- "
            f"{len(self.gdf)} WB district polygons loaded."
        )

    def resolve(self, lat: float, lon: float):
        """Resolve latitude/longitude to a WB district."""

        point = Point(
            lon,
            lat
        )

        matches = self.gdf[
            self.gdf.contains(point)
        ]

        if matches.empty:
            return None

        return str(
            matches.iloc[0][
                self.district_col
            ]
        )

    def get_dfsi(self, district: str):
        """Return DFSI score for a district."""

        if (
            self.dfsi_district_col is None
            or self.dfsi_score_col is None
            or district is None
        ):
            return None

        normalized_district = (
            _normalize_district_name(
                district
            )
        )

        match = self.dfsi_df[
            self.dfsi_df[
                "_normalized_district"
            ] == normalized_district
        ]

        if match.empty:
            return None

        try:
            value = float(
                match.iloc[0][
                    self.dfsi_score_col
                ]
            )

            if pd.isna(value):
                return None

            return value

        except (TypeError, ValueError):
            return None

    def all_district_centroids(self):
        """Return district centroids as {district: (lat, lon)}."""

        centroids = {}

        for _, row in self.gdf.iterrows():
            name = str(
                row[self.district_col]
            )

            centroid = row.geometry.centroid

            centroids[name] = (
                centroid.y,
                centroid.x,
            )

        return centroids

    def all_district_names(self):
        """Return sorted list of all WB district names."""

        return sorted(
            self.gdf[
                self.district_col
            ]
            .astype(str)
            .unique()
            .tolist()
        )