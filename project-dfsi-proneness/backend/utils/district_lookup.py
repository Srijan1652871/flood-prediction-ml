"""District polygon lookup and supporting CSV joins."""

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

from backend import config


class DistrictLookup:
	def __init__(self):
		self.districts_gdf = gpd.read_file(config.INDIA_DISTRICT_SHP)

		if self.districts_gdf.crs is not None and self.districts_gdf.crs.to_epsg() != 4326:
			self.districts_gdf = self.districts_gdf.to_crs(epsg=4326)

		for column_name in (config.SHP_STATE_COLUMN, config.SHP_DISTRICT_COLUMN):
			if column_name not in self.districts_gdf.columns:
				raise ValueError(
					f"Expected column '{column_name}' not found in shapefile. "
					f"Available columns: {list(self.districts_gdf.columns)}."
				)

		self.dfsi_df = self._load_csv_flexible(config.DFSI_CSV)
		self.impact_df = self._load_csv_flexible(config.DISTRICT_FLOOD_IMPACT_CSV)
		self.ifi_df = self._load_csv_flexible(config.INDIA_FLOOD_INVENTORY_CSV)

	@staticmethod
	def _load_csv_flexible(path):
		df = pd.read_csv(path)
		df.columns = [column.strip() for column in df.columns]
		return df

	@staticmethod
	def _find_column(df, candidates):
		lower_map = {column.lower(): column for column in df.columns}
		for candidate in candidates:
			if candidate.lower() in lower_map:
				return lower_map[candidate.lower()]
		return None

	def resolve_district(self, lat: float, lon: float):
		point = Point(lon, lat)
		matches = self.districts_gdf[self.districts_gdf.contains(point)]
		if matches.empty:
			return {"district": None, "state": None, "resolved": False}

		row = matches.iloc[0]
		return {
			"district": row[config.SHP_DISTRICT_COLUMN],
			"state": row[config.SHP_STATE_COLUMN],
			"resolved": True,
		}

	def get_dfsi(self, district: str, state: str):
		district_col = self._find_column(
			self.dfsi_df,
			["District", "District_Name", "Unnamed: 0"]
		)
		score_col = self._find_column(
			self.dfsi_df,
			["DFSI", "DFSI_Score", "Severity_Index"]
		)

		if district_col is None or score_col is None:
			return None

		match = self.dfsi_df[
			self.dfsi_df[district_col].astype(str).str.strip().str.lower()
			== str(district).strip().lower()
		]

		if match.empty:
			return None

		try:
			return float(match.iloc[0][score_col])
		except (TypeError, ValueError):
			return None

	def get_flood_impact(self, district: str):
		district_col = self._find_column(
			self.impact_df,
			["District", "District_Name", "Dist_Name"]
		)

		if district_col is None:
			return None

		match = self.impact_df[
			self.impact_df[district_col].astype(str).str.strip().str.lower()
			== str(district).strip().lower()
		]

		if match.empty:
			return None

		row = match.iloc[0]
		return {
			"total_fatalities": self._safe_num(
				row,
				self._find_column(
					match,
					["Total_Fatalities", "Fatalities", "Deaths", "Human_fatality"]
				)
			),
			"total_injuries": self._safe_num(
				row,
				self._find_column(
					match,
					["Total_Injuries", "Injuries", "Human_injured"]
				)
			),
			"mean_flood_duration_days": self._safe_num(
				row,
				self._find_column(
					match,
					[
						"Mean_Flood_Duration_Days",
						"Avg_Duration_Days",
						"Mean_Duration",
						"Mean_Flood_Duration"
					]
				)
			),
		}

	def get_historical_event_count(self, district: str, state: str):
		district_col = self._find_column(self.ifi_df, ["District"])
		state_col = self._find_column(self.ifi_df, ["State"])

		if district_col is not None and district is not None:
			count = (
				self.ifi_df[district_col].astype(str).str.strip().str.lower()
				== str(district).strip().lower()
			).sum()

			if count > 0:
				return int(count)

		if state_col is not None and state is not None:
			count = (
				self.ifi_df[state_col].astype(str).str.strip().str.lower()
				== str(state).strip().lower()
			).sum()

			return int(count)

		return 0

	@staticmethod
	def _safe_num(row, column):
		if column is None:
			return None

		try:
			return float(row.get(column))
		except (TypeError, ValueError):
			return None
