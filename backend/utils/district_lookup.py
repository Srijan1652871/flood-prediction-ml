# backend/utils/district_lookup.py
# ============================================================
# Usage in Flask:
#   from backend.utils.district_lookup import DistrictLookup
#   dl = DistrictLookup()
#
#   info = dl.get(lat=24.18, lon=88.27)
#   # → {"district": "Murshidabad", "state": "West Bengal",
#   #    "dfsi": 17.2, "label": "HIGHLY PRONE", ...}
# ============================================================

import os
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point


class DistrictLookup:
    """
    Loads India district shapefile + DFSI + flood impact data once.
    Provides instant per-request district identification and
    proneness scoring for any coordinate in India.
    """

    # GADM uses different spellings from common usage.
    # This dictionary normalises GADM → standard names
    # so they match your wb_flood_labels_2018_2024.csv
    GADM_NAME_MAP = {
        "Haora":               "Howrah",
        "Hugli":               "Hooghly",
        "Puruliya":            "Purulia",
        "Koch Bihar":          "Cooch Behar",
        "Jalpaiguri":          "Jalpaiguri",
        "Darjiling":           "Darjeeling",
        "Uttar Dinajpur":      "Uttar Dinajpur",
        "Dakshin Dinajpur":    "Dakshin Dinajpur",
        "Maldah":              "Malda",
        "Murshidabad":         "Murshidabad",
        "Nadia":               "Nadia",
        "North Twenty Four Parganas": "North 24 Parganas",
        "South Twenty Four Parganas": "South 24 Parganas",
        "Paschim Medinipur":   "Paschim Medinipur",
        "Purba Medinipur":     "Purba Medinipur",
        "Barddhaman":          "Purba Bardhaman",
        "Birbhum":             "Birbhum",
        "Bankura":             "Bankura",
        "Kolkata":             "Kolkata",
        "Jhargram":            "Jhargram",
        "Alipurduar":          "Alipurduar",
        "Kalimpong":           "Kalimpong",
        "Paschim Bardhaman":   "Paschim Bardhaman",
    }

    # DFSI thresholds for proneness labels
    DFSI_THRESHOLDS = {
        "HIGHLY PRONE":      17.0,
        "MODERATELY PRONE":  14.0,
        # below 14.0 → LOW PRONE
    }

    def __init__(self):
        print("Loading district lookup data...")

        # ── Shapefile ────────────────────────────────────────
        shp_path = "data/map_data/boundaries/India_District.shp"
        if not os.path.exists(shp_path):
            raise FileNotFoundError(f"Shapefile not found: {shp_path}")
        self.districts = gpd.read_file(shp_path)

        # ── DFSI ─────────────────────────────────────────────
        dfsi_path = "data/proneness_algorithm/DFSI.csv"
        self.dfsi = pd.read_csv(dfsi_path)
        # Normalise column names (handle variations)
        self.dfsi.rename(columns={"Unnamed: 0": "District"}, inplace=True)
        self.dfsi.columns = [str(c).strip() for c in self.dfsi.columns]

        # ── Flood Impact ─────────────────────────────────────
        impact_path = "data/proneness_algorithm/District_FloodImpact.csv"
        self.impact = pd.read_csv(impact_path)
        self.impact.rename(columns={"Dist_Name": "District"}, inplace=True)
        self.impact.columns = [str(c).strip() for c in self.impact.columns]

        # ── IFI v3 (state-level event counts) ────────────────
        ifi_path = "data/proneness_algorithm/India_Flood_Inventory_v3.csv"
        self.ifi = pd.read_csv(ifi_path, encoding="latin1")
        self.ifi.columns = [str(c).strip() for c in self.ifi.columns]

        # ── DFO (global fallback) ─────────────────────────────
        dfo_path = "data/proneness_algorithm/dfo_flood_records.csv"
        self.dfo = pd.read_csv(dfo_path, encoding="latin1")
        self.dfo.columns = [c.strip() for c in self.dfo.columns]

        print(
            f"[OK] DistrictLookup ready: "
            f"{len(self.districts)} districts, "
            f"{len(self.dfsi)} DFSI records"
        )

    def _normalise_name(self, gadm_name: str) -> str:
        """Convert GADM district name to standard spelling."""
        return self.GADM_NAME_MAP.get(gadm_name, gadm_name)

    def _get_dfsi_score(self, district: str) -> float | None:
        """Look up DFSI score for a district."""
        # Try exact match first
        row = self.dfsi[self.dfsi["District"].str.strip() == district]
        if row.empty:
            # Try case-insensitive partial match
            row = self.dfsi[
                self.dfsi["District"].str.lower().str.contains(
                    district.lower()[:6], na=False
                )
            ]
        if not row.empty:
            return float(row.iloc[0]["DFSI"])
        return None

    def _get_proneness_label(self, dfsi_score: float | None) -> str:
        """Convert DFSI score to proneness label."""
        if dfsi_score is None:
            return "UNKNOWN"
        if dfsi_score >= self.DFSI_THRESHOLDS["HIGHLY PRONE"]:
            return "HIGHLY PRONE"
        elif dfsi_score >= self.DFSI_THRESHOLDS["MODERATELY PRONE"]:
            return "MODERATELY PRONE"
        else:
            return "LOW PRONE"

    def _get_historical_events(self, state: str) -> int:
        """Count historical flood events in a state from IFI v3."""
        try:
            col = [c for c in self.ifi.columns
                   if "state" in c.lower()][0]
            count = len(self.ifi[
                self.ifi[col].str.strip().str.lower() ==
                state.strip().lower()
            ])
            return count
        except Exception:
            return 0

    def _get_impact_data(self, district: str) -> dict:
        """Get flood impact stats for a district."""
        row = self.impact[
            self.impact["District"].str.strip() == district
        ]
        if row.empty:
            row = self.impact[
                self.impact["District"].str.lower().str.contains(
                    district.lower()[:6], na=False
                )
            ]
        if not row.empty:
            r = row.iloc[0]
            return {
                "total_fatalities":   int(r.get("Human_fatality", 0) or 0),
                "flood_duration_avg": float(r.get("Mean_Flood_Duration", 0) or 0),
                "percent_flooded":    0.0,
            }
        return {
            "total_fatalities": 0,
            "flood_duration_avg": 0.0,
            "percent_flooded": 0.0,
        }

    def get(self, lat: float, lon: float) -> dict | None:
        """
        Main lookup function — called per API request.

        Args:
            lat: latitude
            lon: longitude

        Returns:
            dict with district info, DFSI, proneness label,
            and flood history. Returns None if outside India.
        """
        point = Point(lon, lat)

        # ── Point-in-polygon ──────────────────────────────────
        match = self.districts[self.districts.geometry.contains(point)]
        if match.empty:
            return None   # outside India

        row          = match.iloc[0]
        gadm_name    = str(row.get("NAME_2", row.get("DISTRICT", "")))
        state        = str(row.get("NAME_1", row.get("ST_NM", "")))
        district     = self._normalise_name(gadm_name)

        # ── DFSI score ────────────────────────────────────────
        dfsi_score   = self._get_dfsi_score(district)
        label        = self._get_proneness_label(dfsi_score)

        # ── Historical events ─────────────────────────────────
        hist_events  = self._get_historical_events(state)

        # ── Impact data ───────────────────────────────────────
        impact       = self._get_impact_data(district)

        return {
            "district":        district,
            "gadm_name":       gadm_name,
            "state":           state,
            "dfsi":            dfsi_score,
            "proneness_label": label,
            "historical_flood_events_in_state": hist_events,
            **impact,
        }

    def get_wb_districts(self) -> list:
        """
        Return list of all West Bengal district names.
        Used to filter results for the WB sub-model in Phase 2.
        """
        # Shapefile uses ST_NM for state name, DISTRICT for district name
        col_state = "NAME_1" if "NAME_1" in self.districts.columns else "ST_NM"
        col_dist = "NAME_2" if "NAME_2" in self.districts.columns else "DISTRICT"

        wb_rows = self.districts[
            self.districts[col_state].str.contains("West Bengal", na=False)
        ]
        return [
            self._normalise_name(str(r[col_dist]))
            for _, r in wb_rows.iterrows()
        ]


# ── Standalone test ───────────────────────────────────────────
if __name__ == "__main__":
    dl = DistrictLookup()

    test_cases = [
        ("Kolkata",          22.57,  88.36,  "HIGHLY PRONE"),
        ("Murshidabad",      24.18,  88.27,  "HIGHLY PRONE"),
        ("Jalpaiguri",       26.54,  88.72,  "HIGHLY PRONE"),
        ("Darjeeling",       27.04,  88.26,  "LOW PRONE"),
        ("Mumbai",           19.07,  72.88,  "LOW/MODERATE"),
        ("Jaipur",           26.92,  75.82,  "LOW PRONE"),
    ]

    print(f"\n{'Location':<15} {'District':<25} {'DFSI':>6} "
          f"{'Label':<18} {'Expected':<18}")
    print("-" * 85)

    for name, lat, lon, expected in test_cases:
        info = dl.get(lat, lon)
        if info:
            print(
                f"[OK] {name:<14} {info['district']:<25} "
                f"{str(info['dfsi'] or 'N/A'):>6} "
                f"{info['proneness_label']:<18} {expected}"
            )
        else:
            print(f"[FAIL] {name}: No match found")

    print("\nWest Bengal districts:")
    wb = dl.get_wb_districts()
    print(f"  {len(wb)} districts: {', '.join(wb[:5])} ...")
