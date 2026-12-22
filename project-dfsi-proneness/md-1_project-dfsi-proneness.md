# md-1 — `project-dfsi-proneness/` — Full Source

Standalone project. Covers Feature 5 (Long-Term Vulnerability / DFSI) only. No ML model, no external API — pure deterministic CSV/shapefile lookup, so this is the simplest of the 7 and the right one to get running first.

**Auto-generated files in this project: none.** Every file below is hand-written and belongs in version control. There are no trained models and no generated reports in this project — the only things Python creates on its own are `__pycache__/` folders, which aren't meaningful and aren't listed.

---

## File list

```
project-dfsi-proneness/
├── .env.example                    [hand-written]
├── requirements.txt                [hand-written]
├── README.md                       [hand-written]
├── backend/
│   ├── __init__.py                 [hand-written — empty]
│   ├── config.py                   [hand-written]
│   ├── proneness_algorithm.py      [hand-written]
│   ├── app.py                      [hand-written]
│   └── utils/
│       ├── __init__.py             [hand-written — empty]
│       └── district_lookup.py      [hand-written]
└── frontend/
    └── index.html                  [hand-written]
```

**Data this project reads (not created by it — must already exist in `data-lake/`):**
`boundaries/India_District.shp` (+ .dbf/.prj/.shx), `proneness/DFSI.csv`, `proneness/District_FloodImpact.csv`, `proneness/India_Flood_Inventory_v3.csv`, `proneness/dams and reservoirs (1).csv`.

---

### `.env.example`
**Full path:** `project-dfsi-proneness/.env.example`

```
# Path to the shared data-lake/ folder (see subproject_folder_structures.md)
DATA_LAKE_PATH=../data-lake

# Server config (optional -- defaults shown)
HOST=0.0.0.0
PORT=5001
FLASK_DEBUG=true
```

Copy this to `.env` before running. No API key is needed for this project — it's a pure offline lookup.

---

### `requirements.txt`
**Full path:** `project-dfsi-proneness/requirements.txt`

```
Flask==3.0.3
geopandas==0.14.4
pandas==2.2.2
shapely==2.0.4
python-dotenv==1.0.1
```

Note: `geopandas` pulls in GDAL/Fiona under the hood. On Windows, if a plain `pip install` fails on these, install via `conda install -c conda-forge geopandas` instead, or grab the prebuilt wheels from Christoph Gohlke's index before falling back to pip for the rest.

---

### `backend/__init__.py`
**Full path:** `project-dfsi-proneness/backend/__init__.py`

```python
# Intentionally empty -- makes `backend` importable as a package.
```

---

### `backend/config.py`
**Full path:** `project-dfsi-proneness/backend/config.py`

```python
"""
Configuration for project-dfsi-proneness.
All data paths are resolved relative to DATA_LAKE_PATH, which should point
at the shared data-lake/ folder described in subproject_folder_structures.md.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent  # project-dfsi-proneness/
DATA_LAKE_PATH = Path(os.getenv("DATA_LAKE_PATH", "../data-lake")).resolve()

BOUNDARIES_DIR = DATA_LAKE_PATH / "boundaries"
PRONENESS_DIR = DATA_LAKE_PATH / "proneness"

INDIA_DISTRICT_SHP = BOUNDARIES_DIR / "India_District.shp"

DFSI_CSV = PRONENESS_DIR / "DFSI.csv"
DISTRICT_FLOOD_IMPACT_CSV = PRONENESS_DIR / "District_FloodImpact.csv"
INDIA_FLOOD_INVENTORY_CSV = PRONENESS_DIR / "India_Flood_Inventory_v3.csv"
DAMS_CSV = PRONENESS_DIR / "dams and reservoirs (1).csv"
DFO_FLOOD_RECORDS_CSV = PRONENESS_DIR / "dfo_flood_records.csv"  # reserved for future global fallback use

# ---------------------------------------------------------------------------
# Shapefile attribute column names (GADM v4.1 convention: NAME_1 = state,
# NAME_2 = district). If your India_District.shp uses different column
# names, change ONLY these two lines -- nothing else needs to change.
# ---------------------------------------------------------------------------
SHP_STATE_COLUMN = "NAME_1"
SHP_DISTRICT_COLUMN = "NAME_2"

# ---------------------------------------------------------------------------
# DFSI proneness thresholds (District Flood Severity Index)
# ---------------------------------------------------------------------------
DFSI_HIGH_THRESHOLD = 17.0        # >= this -> HIGHLY PRONE
DFSI_MODERATE_THRESHOLD = 14.0    # >= this -> MODERATELY PRONE
                                   # below MODERATE threshold -> LOW PRONE

# ---------------------------------------------------------------------------
# Dam proximity
# ---------------------------------------------------------------------------
DAM_SEARCH_RADIUS_KM = 50.0
FLOOD_CONTROL_USAGE_VALUES = ["Flood Control", "Flood control", "flood control"]
POOR_CONDITION_VALUES = ["Poor", "Unreliable", "poor", "unreliable"]

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5001))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
```

---

### `backend/utils/__init__.py`
**Full path:** `project-dfsi-proneness/backend/utils/__init__.py`

```python
# Intentionally empty -- makes `backend.utils` importable as a package.
```

---

### `backend/utils/district_lookup.py`
**Full path:** `project-dfsi-proneness/backend/utils/district_lookup.py`

```python
"""
district_lookup.py

Resolves a (lat, lon) coordinate to an Indian district + state using
point-in-polygon lookup against the GADM India_District shapefile, and
performs the CSV joins needed for the DFSI proneness feature.

Instantiated ONCE at Flask startup (see app.py) and kept in memory for the
lifetime of the server -- do not re-instantiate per-request, the shapefile
load alone takes a few seconds.
"""

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from backend import config


class DistrictLookup:
    def __init__(self):
        print(f"[district_lookup] loading shapefile: {config.INDIA_DISTRICT_SHP}")
        self.districts_gdf = gpd.read_file(config.INDIA_DISTRICT_SHP)

        # Normalise to EPSG:4326 (lat/lon) if the shapefile uses a different CRS
        if self.districts_gdf.crs is not None and self.districts_gdf.crs.to_epsg() != 4326:
            self.districts_gdf = self.districts_gdf.to_crs(epsg=4326)

        if config.SHP_STATE_COLUMN not in self.districts_gdf.columns:
            raise ValueError(
                f"Expected column '{config.SHP_STATE_COLUMN}' not found in shapefile. "
                f"Available columns: {list(self.districts_gdf.columns)}. "
                f"Update SHP_STATE_COLUMN in config.py to match your shapefile."
            )
        if config.SHP_DISTRICT_COLUMN not in self.districts_gdf.columns:
            raise ValueError(
                f"Expected column '{config.SHP_DISTRICT_COLUMN}' not found in shapefile. "
                f"Available columns: {list(self.districts_gdf.columns)}. "
                f"Update SHP_DISTRICT_COLUMN in config.py to match your shapefile."
            )

        print(f"[district_lookup] loading DFSI.csv: {config.DFSI_CSV}")
        self.dfsi_df = self._load_csv_flexible(config.DFSI_CSV)

        print(f"[district_lookup] loading District_FloodImpact.csv: {config.DISTRICT_FLOOD_IMPACT_CSV}")
        self.impact_df = self._load_csv_flexible(config.DISTRICT_FLOOD_IMPACT_CSV)

        print(f"[district_lookup] loading India_Flood_Inventory_v3.csv: {config.INDIA_FLOOD_INVENTORY_CSV}")
        self.ifi_df = self._load_csv_flexible(config.INDIA_FLOOD_INVENTORY_CSV)

        print(f"[district_lookup] ready -- {len(self.districts_gdf)} district polygons loaded.")

    @staticmethod
    def _load_csv_flexible(path):
        """Load a CSV and strip whitespace from column headers. Column-name
        matching is done case-insensitively at lookup time via _find_column,
        so this project tolerates minor header differences between your
        actual CSV files and the names assumed in this code."""
        df = pd.read_csv(path)
        df.columns = [c.strip() for c in df.columns]
        return df

    @staticmethod
    def _find_column(df, candidates):
        """Return the first column name in `df` that case-insensitively
        matches one of `candidates`, or None if none match."""
        lower_map = {c.lower(): c for c in df.columns}
        for candidate in candidates:
            if candidate.lower() in lower_map:
                return lower_map[candidate.lower()]
        return None

    def resolve_district(self, lat: float, lon: float):
        """Point-in-polygon lookup. Returns a dict; 'resolved' is False if
        the point falls outside all polygons (ocean, outside India, or a
        shapefile coverage gap)."""
        point = Point(lon, lat)  # shapely uses (x, y) = (lon, lat)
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
        """Look up the DFSI score for a district. Returns None if the
        district name doesn't match anything in DFSI.csv (e.g. a spelling
        difference between the shapefile and the CSV -- worth checking
        manually if this happens a lot)."""
        district_col = self._find_column(self.dfsi_df, ["District", "district", "District_Name"])
        score_col = self._find_column(self.dfsi_df, ["DFSI", "DFSI_Score", "dfsi_score", "Severity_Index"])

        if district_col is None or score_col is None:
            return None

        match = self.dfsi_df[
            self.dfsi_df[district_col].astype(str).str.strip().str.lower() == str(district).strip().lower()
        ]
        if match.empty:
            return None
        try:
            return float(match.iloc[0][score_col])
        except (TypeError, ValueError):
            return None

    def get_flood_impact(self, district: str):
        """Look up historical fatality/injury/duration stats for a district."""
        district_col = self._find_column(self.impact_df, ["District", "district", "District_Name"])
        if district_col is None:
            return None

        match = self.impact_df[
            self.impact_df[district_col].astype(str).str.strip().str.lower() == str(district).strip().lower()
        ]
        if match.empty:
            return None

        fatalities_col = self._find_column(match, ["Total_Fatalities", "Fatalities", "Deaths"])
        injuries_col = self._find_column(match, ["Total_Injuries", "Injuries"])
        duration_col = self._find_column(match, ["Mean_Flood_Duration_Days", "Avg_Duration_Days", "Mean_Duration"])

        row = match.iloc[0]
        return {
            "total_fatalities": self._safe_num(row, fatalities_col),
            "total_injuries": self._safe_num(row, injuries_col),
            "mean_flood_duration_days": self._safe_num(row, duration_col),
        }

    def get_historical_event_count(self, district: str, state: str):
        """Counts historical flood events for a district. Falls back to a
        state-level count if no individual district-level rows exist."""
        district_col = self._find_column(self.ifi_df, ["District", "district"])
        state_col = self._find_column(self.ifi_df, ["State", "state"])

        if district_col is not None and district is not None:
            count = (
                self.ifi_df[district_col].astype(str).str.strip().str.lower() == str(district).strip().lower()
            ).sum()
            if count > 0:
                return int(count)

        if state_col is not None and state is not None:
            count = (
                self.ifi_df[state_col].astype(str).str.strip().str.lower() == str(state).strip().lower()
            ).sum()
            return int(count)

        return 0

    @staticmethod
    def _safe_num(row, col):
        if col is None:
            return None
        val = row.get(col)
        try:
            return float(val)
        except (TypeError, ValueError):
            return None
```

---

### `backend/proneness_algorithm.py`
**Full path:** `project-dfsi-proneness/backend/proneness_algorithm.py`

```python
"""
proneness_algorithm.py

Computes the long-term structural flood-vulnerability assessment for a
pinned location: DFSI score + label, historical event count, fatality/
duration stats, and nearby dam context.

Pure lookup/aggregation module -- no trained model, no live API calls,
fully deterministic given the data-lake CSVs.
"""

import math
import pandas as pd

from backend import config
from backend.utils.district_lookup import DistrictLookup

_dams_df = None  # lazy-loaded module-level cache


def _load_dams():
    global _dams_df
    if _dams_df is None:
        print(f"[proneness_algorithm] loading dams csv: {config.DAMS_CSV}")
        df = pd.read_csv(config.DAMS_CSV)
        df.columns = [c.strip() for c in df.columns]
        _dams_df = df
    return _dams_df


def _find_column(df, candidates):
    lower_map = {c.lower(): c for c in df.columns}
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


def _haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _nearby_dams(lat, lon, radius_km=None):
    if radius_km is None:
        radius_km = config.DAM_SEARCH_RADIUS_KM

    df = _load_dams()

    lat_col = _find_column(df, ["Lat", "Latitude", "lat"])
    lon_col = _find_column(df, ["Lon", "Longitude", "lon", "Long"])
    name_col = _find_column(df, ["Dam_Name", "Name", "dam_name"])
    usage_col = _find_column(df, ["Main_Usage", "MAIN_USAGE", "Usage"])
    condition_col = _find_column(df, ["Condition", "Status", "Structural_Status"])

    if lat_col is None or lon_col is None:
        return []

    results = []
    for _, row in df.iterrows():
        try:
            dam_lat = float(row[lat_col])
            dam_lon = float(row[lon_col])
        except (TypeError, ValueError):
            continue

        dist_km = _haversine_km(lat, lon, dam_lat, dam_lon)
        if dist_km <= radius_km:
            usage_val = row.get(usage_col) if usage_col else None
            condition_val = row.get(condition_col) if condition_col else None
            results.append({
                "name": row.get(name_col, "Unknown") if name_col else "Unknown",
                "distance_km": round(dist_km, 2),
                "main_usage": usage_val,
                "condition": condition_val,
                "is_flood_control": usage_val in config.FLOOD_CONTROL_USAGE_VALUES,
                "is_poor_condition": condition_val in config.POOR_CONDITION_VALUES,
            })

    results.sort(key=lambda d: d["distance_km"])
    return results


def _classify_dfsi(score):
    if score is None:
        return "UNKNOWN"
    if score >= config.DFSI_HIGH_THRESHOLD:
        return "HIGHLY PRONE"
    if score >= config.DFSI_MODERATE_THRESHOLD:
        return "MODERATELY PRONE"
    return "LOW PRONE"


def _recommendation(label):
    return {
        "HIGHLY PRONE": "Long-term infrastructure reinforcement required. "
                        "Prioritise flood-resistant construction and early warning systems.",
        "MODERATELY PRONE": "Monitor seasonal risk closely. "
                             "Maintain drainage infrastructure and review evacuation plans annually.",
        "LOW PRONE": "Standard precautions apply. No immediate structural action required.",
        "UNKNOWN": "Insufficient data to assess long-term proneness for this location.",
    }.get(label, "")


def compute_proneness(lat: float, lon: float, district_lookup: DistrictLookup):
    """Main entry point, called by the /api/flood-proneness route in app.py."""
    resolved = district_lookup.resolve_district(lat, lon)
    district = resolved["district"]
    state = resolved["state"]

    if not resolved["resolved"]:
        return {
            "lat": lat,
            "lon": lon,
            "resolved": False,
            "message": "Coordinate does not fall within any indexed Indian district "
                       "(likely ocean, outside India, or a shapefile coverage gap).",
        }

    dfsi_score = district_lookup.get_dfsi(district, state)
    label = _classify_dfsi(dfsi_score)
    impact = district_lookup.get_flood_impact(district)
    event_count = district_lookup.get_historical_event_count(district, state)
    dams = _nearby_dams(lat, lon)

    return {
        "lat": lat,
        "lon": lon,
        "resolved": True,
        "district": district,
        "state": state,
        "dfsi_score": dfsi_score,
        "proneness_label": label,
        "recommendation": _recommendation(label),
        "historical_event_count": event_count,
        "flood_impact": impact,
        "nearby_dams": dams,
        "nearby_dams_count": len(dams),
    }
```

---

### `backend/app.py`
**Full path:** `project-dfsi-proneness/backend/app.py`

```python
"""
project-dfsi-proneness -- standalone Flask app.

Serves both the API and the static frontend (index.html) from the same
origin, so no CORS configuration is needed.

Run:
    cd project-dfsi-proneness
    python backend/app.py
Then open:
    http://localhost:5001
"""

import sys
from pathlib import Path

# Allow `from backend import ...` style imports when running this file directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.utils.district_lookup import DistrictLookup
from backend.proneness_algorithm import compute_proneness

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

# ---------------------------------------------------------------------------
# Load once at startup. This is the whole point of isolating this project:
# a bad proneness result can ONLY come from this lookup, nothing else is
# loaded in this process.
# ---------------------------------------------------------------------------
print("=" * 60)
print("project-dfsi-proneness starting up")
print("=" * 60)
district_lookup = DistrictLookup()


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-dfsi-proneness",
        "districts_loaded": len(district_lookup.districts_gdf),
    })


@app.route("/api/flood-proneness")
def flood_proneness():
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")

    if lat_raw is None or lon_raw is None:
        return jsonify({"error": "Both 'lat' and 'lon' query parameters are required."}), 400

    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        return jsonify({"error": "'lat' and 'lon' must be numeric."}), 400

    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return jsonify({"error": "lat must be in [-90, 90] and lon in [-180, 180]."}), 400

    result = compute_proneness(lat, lon, district_lookup)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
```

---

### `frontend/index.html`
**Full path:** `project-dfsi-proneness/frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Flood Proneness Lookup — DFSI</title>
<style>
  :root {
    --bg: #f5f7fa;
    --card-bg: #ffffff;
    --border: #dfe3ea;
    --text: #1c2430;
    --text-muted: #667085;
    --green: #1a9c5d;
    --amber: #c98a1a;
    --red: #c0392b;
    --blue: #2563eb;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 24px 16px 60px;
  }
  .wrap { max-width: 640px; margin: 0 auto; }
  h1 { font-size: 22px; margin-bottom: 4px; }
  .subtitle { color: var(--text-muted); font-size: 14px; margin-bottom: 24px; }

  .card {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 20px;
    margin-bottom: 16px;
  }

  label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; }
  .row { display: flex; gap: 12px; margin-bottom: 14px; }
  .row > div { flex: 1; }
  input[type="number"] {
    width: 100%;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    font-size: 14px;
  }
  button {
    background: var(--blue);
    color: white;
    border: none;
    padding: 11px 18px;
    border-radius: 6px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    width: 100%;
  }
  button:hover { opacity: 0.92; }
  button:disabled { opacity: 0.5; cursor: not-allowed; }

  .hint { font-size: 12px; color: var(--text-muted); margin-top: 6px; }

  .result-label {
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--text-muted);
    margin-bottom: 4px;
  }
  .result-value { font-size: 16px; font-weight: 600; margin-bottom: 14px; }

  .badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 700;
    color: white;
  }
  .badge-high { background: var(--red); }
  .badge-moderate { background: var(--amber); }
  .badge-low { background: var(--green); }
  .badge-unknown { background: #9aa3af; }

  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border); }
  th { color: var(--text-muted); font-weight: 600; }

  .error-box {
    background: #fdecea;
    border: 1px solid #f3c1bb;
    color: var(--red);
    padding: 12px 14px;
    border-radius: 8px;
    font-size: 14px;
  }
  .empty-note { color: var(--text-muted); font-size: 13px; }
  .status-dot {
    display: inline-block; width: 8px; height: 8px; border-radius: 50%;
    background: var(--green); margin-right: 6px;
  }
  .status-dot.down { background: var(--red); }
  #serverStatus { font-size: 12px; color: var(--text-muted); margin-bottom: 20px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Flood Proneness Lookup</h1>
  <div class="subtitle">District Flood Susceptibility Index (DFSI) — long-term structural vulnerability, not a live risk score.</div>
  <div id="serverStatus"><span class="status-dot" id="statusDot"></span><span id="statusText">Checking server…</span></div>

  <div class="card">
    <div class="row">
      <div>
        <label for="lat">Latitude</label>
        <input type="number" id="lat" step="0.0001" placeholder="e.g. 24.8949" value="24.8949">
      </div>
      <div>
        <label for="lon">Longitude</label>
        <input type="number" id="lon" step="0.0001" placeholder="e.g. 87.9756" value="87.9756">
      </div>
    </div>
    <button id="checkBtn">Check Proneness</button>
    <div class="hint">Default coordinates are inside Murshidabad, West Bengal — a district historically marked HIGHLY PRONE.</div>
  </div>

  <div id="results"></div>
</div>

<script>
  const API_BASE = ""; // same-origin, Flask serves both API and this page

  const latInput = document.getElementById("lat");
  const lonInput = document.getElementById("lon");
  const checkBtn = document.getElementById("checkBtn");
  const resultsEl = document.getElementById("results");
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");

  async function checkHealth() {
    try {
      const res = await fetch(`${API_BASE}/api/health`);
      if (!res.ok) throw new Error("bad status");
      const data = await res.json();
      statusDot.classList.remove("down");
      statusText.textContent = `Server online — ${data.districts_loaded} districts indexed`;
    } catch (e) {
      statusDot.classList.add("down");
      statusText.textContent = "Server unreachable — is backend/app.py running?";
    }
  }

  function badgeClass(label) {
    switch (label) {
      case "HIGHLY PRONE": return "badge-high";
      case "MODERATELY PRONE": return "badge-moderate";
      case "LOW PRONE": return "badge-low";
      default: return "badge-unknown";
    }
  }

  function renderDams(dams) {
    if (!dams || dams.length === 0) {
      return `<div class="empty-note">No dams found within the search radius.</div>`;
    }
    const rows = dams.map(d => `
      <tr>
        <td>${d.name ?? "Unknown"}</td>
        <td>${d.distance_km} km</td>
        <td>${d.main_usage ?? "—"}</td>
        <td>${d.condition ?? "—"}${d.is_poor_condition ? " ⚠️" : ""}</td>
      </tr>
    `).join("");
    return `
      <table>
        <thead><tr><th>Dam</th><th>Distance</th><th>Usage</th><th>Condition</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  function renderResult(data) {
    if (!data.resolved) {
      resultsEl.innerHTML = `
        <div class="card">
          <div class="error-box">${data.message || "Location could not be resolved to an Indian district."}</div>
        </div>`;
      return;
    }

    const impact = data.flood_impact;
    const impactBlock = impact ? `
      <div class="result-label">Historical Impact (this district)</div>
      <div class="result-value" style="font-weight:400; font-size:14px;">
        Fatalities: ${impact.total_fatalities ?? "—"} &nbsp;|&nbsp;
        Injuries: ${impact.total_injuries ?? "—"} &nbsp;|&nbsp;
        Avg. flood duration: ${impact.mean_flood_duration_days ?? "—"} days
      </div>
    ` : `<div class="empty-note">No district-level impact record found.</div>`;

    resultsEl.innerHTML = `
      <div class="card">
        <div class="result-label">Location</div>
        <div class="result-value">${data.district}, ${data.state}</div>

        <div class="result-label">DFSI Score</div>
        <div class="result-value">
          ${data.dfsi_score !== null && data.dfsi_score !== undefined ? data.dfsi_score.toFixed(2) : "N/A"}
          &nbsp; <span class="badge ${badgeClass(data.proneness_label)}">${data.proneness_label}</span>
        </div>

        <div class="result-label">Recommendation</div>
        <div class="result-value" style="font-weight:400; font-size:14px;">${data.recommendation}</div>

        <div class="result-label">Historical Flood Events on Record</div>
        <div class="result-value">${data.historical_event_count}</div>

        ${impactBlock}
      </div>

      <div class="card">
        <div class="result-label">Nearby Dams (within 50 km)</div>
        ${renderDams(data.nearby_dams)}
      </div>
    `;
  }

  async function runCheck() {
    const lat = parseFloat(latInput.value);
    const lon = parseFloat(lonInput.value);

    if (Number.isNaN(lat) || Number.isNaN(lon)) {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">Enter valid numeric latitude and longitude.</div></div>`;
      return;
    }

    checkBtn.disabled = true;
    checkBtn.textContent = "Checking…";
    resultsEl.innerHTML = `<div class="card"><div class="empty-note">Loading…</div></div>`;

    try {
      const res = await fetch(`${API_BASE}/api/flood-proneness?lat=${lat}&lon=${lon}`);
      const data = await res.json();
      if (!res.ok) {
        resultsEl.innerHTML = `<div class="card"><div class="error-box">${data.error || "Request failed."}</div></div>`;
      } else {
        renderResult(data);
      }
    } catch (e) {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">Could not reach the server. Is backend/app.py running on port 5001?</div></div>`;
    } finally {
      checkBtn.disabled = false;
      checkBtn.textContent = "Check Proneness";
    }
  }

  checkBtn.addEventListener("click", runCheck);
  checkHealth();
</script>
</body>
</html>
```

---

### `README.md`
**Full path:** `project-dfsi-proneness/README.md`

```markdown
# project-dfsi-proneness

Standalone service for Feature 5 (Long-Term Vulnerability / DFSI). Pure
lookup — no ML model, no external API calls, fully offline once the
data-lake files are in place.

## What this project does

Given a `(lat, lon)`, resolves the Indian district via point-in-polygon,
then looks up:
- The district's DFSI (District Flood Susceptibility Index) score and
  LOW / MODERATELY / HIGHLY PRONE classification
- Historical flood event count for that district (state-level fallback
  if the district has no individual rows)
- Historical fatality/injury/duration stats, where available
- Dams within 50km, flagging flood-control dams and dams in poor condition

## Setup

1. `cp .env.example .env` and adjust `DATA_LAKE_PATH` if needed (default
   assumes `data-lake/` is a sibling folder of this project).
2. `pip install -r requirements.txt`
3. `python backend/app.py`
4. Open `http://localhost:5001`

## Data schema this code expects

Column-name matching is case-insensitive and tries a few common variants
(see `_find_column` in `district_lookup.py` / `proneness_algorithm.py`),
but if your actual CSVs use different headers, this table tells you what
to check first:

| File | Expected columns (or close variants) |
|---|---|
| `India_District.shp` | `NAME_1` (state), `NAME_2` (district) — GADM v4.1 convention. Change `SHP_STATE_COLUMN` / `SHP_DISTRICT_COLUMN` in `config.py` if yours differ. |
| `DFSI.csv` | `District`, `DFSI` (or `DFSI_Score`) |
| `District_FloodImpact.csv` | `District`, `Total_Fatalities`, `Total_Injuries`, `Mean_Flood_Duration_Days` |
| `India_Flood_Inventory_v3.csv` | `District`, `State` (one row per flood event) |
| `dams and reservoirs (1).csv` | `Lat`, `Lon`, `Dam_Name`, `Main_Usage`, `Condition` |

If a lookup returns `null`/`None` for something, the most likely cause is
a column-name or district-name-spelling mismatch — print
`district_lookup.dfsi_df.columns` (etc.) in a Python shell to check.

## API contract

`GET /api/flood-proneness?lat={lat}&lon={lon}`

Success response:
```json
{
  "lat": 24.8949,
  "lon": 87.9756,
  "resolved": true,
  "district": "Murshidabad",
  "state": "West Bengal",
  "dfsi_score": 18.5,
  "proneness_label": "HIGHLY PRONE",
  "recommendation": "Long-term infrastructure reinforcement required...",
  "historical_event_count": 42,
  "flood_impact": {
    "total_fatalities": 120,
    "total_injuries": 340,
    "mean_flood_duration_days": 6.5
  },
  "nearby_dams": [
    {"name": "...", "distance_km": 12.4, "main_usage": "Flood Control", "condition": "Good", "is_flood_control": true, "is_poor_condition": false}
  ],
  "nearby_dams_count": 1
}
```

Unresolved location (ocean / outside India / shapefile gap):
```json
{ "lat": 0, "lon": 0, "resolved": false, "message": "Coordinate does not fall within any indexed Indian district..." }
```

`GET /api/health` → `{"status": "ok", "service": "project-dfsi-proneness", "districts_loaded": <int>}`

## Status

- [ ] Ran against real data-lake files, no column-mismatch errors
- [ ] Spot-checked a known HIGHLY PRONE district (e.g. Murshidabad, Malda) returns the expected label
- [ ] Spot-checked an ocean/out-of-India coordinate returns `resolved: false` cleanly
- [ ] **READY** once all three above are checked
```

---

## Next

Run this, confirm it's returning correct DFSI labels for a couple of known districts, then send **`generate md-2`** for `project-rainfall-history`.
