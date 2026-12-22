# md-3 — `project-map-viewer/` — Full Source

Standalone project. Covers Features 1, 2, and 9 (Real-Time Interactive Map, Location Pinning & Search, Temporal & Layer Controls). No ML model, no risk logic — purely map rendering and pre-compiled GeoJSON serving.

**Scope note:** this project deliberately does NOT include a "Check Flood Risk" button, since that functionality belongs to `project-wb-risk-model` and `project-panindia-risk-model`. Clicking the map here just shows the pinned coordinate — the point of this project is to verify the map, search, and historical layers render correctly in complete isolation from any model.

**Data footprint note:** unlike the original combined app, this project does NOT need `India_District.shp` (full-India boundaries) — everything here is West Bengal-focused, so only `west_bengal_districts.shp` is used. Leaving out data a project doesn't actually need is intentional, not an oversight.

**Auto-generated file in this project:** `data/flood_history.geojson` — produced by running `scripts/convert_ifi_to_geojson.py` once. Not checked in as-is; regenerate it if the source IFI data changes.

---

## File list

```
project-map-viewer/
├── .env.example                       [hand-written]
├── requirements.txt                   [hand-written]
├── README.md                          [hand-written]
├── backend/
│   ├── __init__.py                    [hand-written — empty]
│   ├── config.py                      [hand-written]
│   └── app.py                         [hand-written]
├── scripts/
│   └── convert_ifi_to_geojson.py      [hand-written]
├── data/
│   └── flood_history.geojson          [🔧 AUTO-GENERATED — produced by convert_ifi_to_geojson.py, not shown]
└── frontend/
    └── index.html                     [hand-written]
```

**Data this project reads (must already exist in `data-lake/`):**
`boundaries/west_bengal_districts.shp` (+ .dbf/.prj/.shx/.cpg), `proneness/India_Flood_Inventory_v3.csv` (used once, by the conversion script), `wb_monthly_geojson/{year}/wb_flood_{year}_{month}.geojson` (2018–2025, served live at every request).

---

### `.env.example`
**Full path:** `project-map-viewer/.env.example`

```
# Path to the shared data-lake/ folder (see subproject_folder_structures.md)
DATA_LAKE_PATH=../data-lake

# Server config (optional -- defaults shown)
HOST=0.0.0.0
PORT=5003
FLASK_DEBUG=true
```

No API key needed — Nominatim search is called client-side from the browser and doesn't require a key.

---

### `requirements.txt`
**Full path:** `project-map-viewer/requirements.txt`

```
Flask==3.0.3
geopandas==0.14.4
pandas==2.2.2
shapely==2.0.4
python-dotenv==1.0.1
```

`geopandas`/`shapely` are only used by `scripts/convert_ifi_to_geojson.py` (a one-time conversion) — the Flask app itself just serves already-built GeoJSON files and doesn't touch shapefiles at request time.

---

### `backend/__init__.py`
**Full path:** `project-map-viewer/backend/__init__.py`

```python
# Intentionally empty -- makes `backend` importable as a package.
```

---

### `backend/config.py`
**Full path:** `project-map-viewer/backend/config.py`

```python
"""
Configuration for project-map-viewer.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent  # project-map-viewer/
DATA_LAKE_PATH = Path(os.getenv("DATA_LAKE_PATH", "../data-lake")).resolve()

WB_DISTRICTS_SHP = DATA_LAKE_PATH / "boundaries" / "west_bengal_districts.shp"
INDIA_FLOOD_INVENTORY_CSV = DATA_LAKE_PATH / "proneness" / "India_Flood_Inventory_v3.csv"
WB_MONTHLY_GEOJSON_DIR = DATA_LAKE_PATH / "wb_monthly_geojson"

# Project-local, generated once by scripts/convert_ifi_to_geojson.py
FLOOD_HISTORY_GEOJSON = BASE_DIR / "data" / "flood_history.geojson"

# ---------------------------------------------------------------------------
# Map / temporal control settings
# ---------------------------------------------------------------------------
AVAILABLE_YEARS = list(range(2018, 2026))       # 2018-2025
MONSOON_MONTHS = [6, 7, 8, 9, 10]               # June - October
MONTH_NAMES = {6: "June", 7: "July", 8: "August", 9: "September", 10: "October"}

MAP_CENTER_LAT = 23.5
MAP_CENTER_LON = 87.5
MAP_DEFAULT_ZOOM = 7

# GeoJSON property key candidates -- the frontend tries these in order when
# reading each feature's district name / flood status, so small naming
# differences in your actual precompiled files don't break rendering.
DISTRICT_NAME_PROPERTY_CANDIDATES = ["district", "District", "DISTRICT", "NAME_2", "District_Name"]
FLOOD_STATUS_PROPERTY_CANDIDATES = ["flood", "Flood", "flood_status", "FLOOD"]

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5003))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
```

---

### `backend/app.py`
**Full path:** `project-map-viewer/backend/app.py`

```python
"""
project-map-viewer -- standalone Flask app.

Serves pre-compiled GeoJSON files for the WB Districts layer and the
Flood History layer, plus the static frontend. No shapefiles are read at
request time -- only at build-time by scripts/convert_ifi_to_geojson.py.

Run:
    cd project-map-viewer
    python backend/app.py
Then open:
    http://localhost:5003
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, jsonify, send_from_directory

from backend import config

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

print("=" * 60)
print("project-map-viewer starting up")
print("=" * 60)
print(f"WB monthly GeoJSON dir: {config.WB_MONTHLY_GEOJSON_DIR}")
print(f"Flood history GeoJSON:  {config.FLOOD_HISTORY_GEOJSON} "
      f"({'found' if config.FLOOD_HISTORY_GEOJSON.exists() else 'MISSING -- run scripts/convert_ifi_to_geojson.py'})")


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-map-viewer",
        "flood_history_available": config.FLOOD_HISTORY_GEOJSON.exists(),
    })


@app.route("/api/map-config")
def map_config():
    """Single source of truth for the frontend's year/month dropdowns and
    initial map view, so these values only need to be correct in one place."""
    return jsonify({
        "available_years": config.AVAILABLE_YEARS,
        "monsoon_months": config.MONSOON_MONTHS,
        "month_names": config.MONTH_NAMES,
        "map_center": {"lat": config.MAP_CENTER_LAT, "lon": config.MAP_CENTER_LON},
        "default_zoom": config.MAP_DEFAULT_ZOOM,
    })


@app.route("/api/wb-geojson/<int:year>/<int:month>")
def wb_geojson(year, month):
    filepath = config.WB_MONTHLY_GEOJSON_DIR / str(year) / f"wb_flood_{year}_{month:02d}.geojson"

    if not filepath.exists():
        return jsonify({
            "error": f"No pre-compiled GeoJSON found for {year}-{month:02d}.",
            "expected_path": str(filepath),
        }), 404

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    return jsonify(data)


@app.route("/api/flood-history")
def flood_history():
    if not config.FLOOD_HISTORY_GEOJSON.exists():
        return jsonify({
            "error": "flood_history.geojson has not been generated yet. "
                     "Run scripts/convert_ifi_to_geojson.py first.",
        }), 404

    with open(config.FLOOD_HISTORY_GEOJSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    return jsonify(data)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
```

---

### `scripts/convert_ifi_to_geojson.py`
**Full path:** `project-map-viewer/scripts/convert_ifi_to_geojson.py`

```python
"""
convert_ifi_to_geojson.py

Builds the canonical Flood History layer: joins West Bengal district
polygons with historical flood-event counts from the India Flood
Inventory (IFI v3), and writes the result as data/flood_history.geojson.

This is the ONLY source of the Flood History layer for this project --
resolves the ambiguity flagged earlier where a different, nonexistent
`data/map_data/flood_zones/` path was referenced in old documentation.

Run once (re-run if the source IFI CSV is updated):
    cd project-map-viewer
    python scripts/convert_ifi_to_geojson.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import geopandas as gpd

from backend import config


def _find_column(df_or_gdf, candidates):
    lower_map = {c.lower(): c for c in df_or_gdf.columns}
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


def main():
    print(f"Loading WB districts shapefile: {config.WB_DISTRICTS_SHP}")
    districts_gdf = gpd.read_file(config.WB_DISTRICTS_SHP)

    if districts_gdf.crs is not None and districts_gdf.crs.to_epsg() != 4326:
        districts_gdf = districts_gdf.to_crs(epsg=4326)

    district_col = _find_column(districts_gdf, config.DISTRICT_NAME_PROPERTY_CANDIDATES)
    if district_col is None:
        raise ValueError(
            f"Could not find a district-name column in {config.WB_DISTRICTS_SHP}. "
            f"Available columns: {list(districts_gdf.columns)}. "
            f"Add the correct name to DISTRICT_NAME_PROPERTY_CANDIDATES in config.py."
        )

    print(f"Loading IFI v3: {config.INDIA_FLOOD_INVENTORY_CSV}")
    ifi_df = pd.read_csv(config.INDIA_FLOOD_INVENTORY_CSV)
    ifi_df.columns = [c.strip() for c in ifi_df.columns]

    ifi_district_col = _find_column(ifi_df, ["District", "district"])
    ifi_state_col = _find_column(ifi_df, ["State", "state"])

    if ifi_district_col is None:
        raise ValueError(
            f"Could not find a 'District' column in {config.INDIA_FLOOD_INVENTORY_CSV}. "
            f"Available columns: {list(ifi_df.columns)}."
        )

    # Filter to West Bengal only, if a State column exists -- otherwise use
    # every row (harmless: districts not matching any WB polygon just won't
    # join below).
    if ifi_state_col is not None:
        wb_ifi = ifi_df[ifi_df[ifi_state_col].astype(str).str.strip().str.lower() == "west bengal"]
    else:
        wb_ifi = ifi_df

    event_counts = (
        wb_ifi[ifi_district_col]
        .astype(str).str.strip().str.lower()
        .value_counts()
        .rename("historical_event_count")
    )

    districts_gdf["_district_key"] = districts_gdf[district_col].astype(str).str.strip().str.lower()
    districts_gdf = districts_gdf.merge(
        event_counts, left_on="_district_key", right_index=True, how="left"
    )
    districts_gdf["historical_event_count"] = districts_gdf["historical_event_count"].fillna(0).astype(int)
    districts_gdf["historically_flood_prone"] = districts_gdf["historical_event_count"] > 0
    districts_gdf = districts_gdf.drop(columns=["_district_key"])

    # Keep the output GeoJSON small and predictable: district name,
    # event count, and the boolean flag, plus geometry.
    output_gdf = districts_gdf[[district_col, "historical_event_count", "historically_flood_prone", "geometry"]].rename(
        columns={district_col: "district"}
    )

    config.FLOOD_HISTORY_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    if config.FLOOD_HISTORY_GEOJSON.exists():
        config.FLOOD_HISTORY_GEOJSON.unlink()  # to_file with GeoJSON driver won't overwrite cleanly otherwise

    output_gdf.to_file(config.FLOOD_HISTORY_GEOJSON, driver="GeoJSON")

    print(f"\nWrote {config.FLOOD_HISTORY_GEOJSON}")
    print(f"{(output_gdf['historically_flood_prone']).sum()} of {len(output_gdf)} WB districts "
          f"have at least one recorded historical flood event.")


if __name__ == "__main__":
    main()
```

---

### `frontend/index.html`
**Full path:** `project-map-viewer/frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Flood Map Viewer — West Bengal</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css" />
<style>
  :root {
    --bg: #f5f7fa;
    --card-bg: #ffffff;
    --border: #dfe3ea;
    --text: #1c2430;
    --text-muted: #667085;
    --blue: #2563eb;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body {
    font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
    color: var(--text);
    display: flex;
    flex-direction: column;
  }
  header {
    padding: 14px 20px;
    background: var(--card-bg);
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
  }
  header h1 { font-size: 18px; margin: 0; }
  #serverStatus { font-size: 12px; color: var(--text-muted); }
  .status-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #1a9c5d; margin-right: 6px; }
  .status-dot.down { background: #c0392b; }

  .search-row { display: flex; gap: 8px; align-items: center; }
  #searchInput {
    padding: 8px 12px; border: 1px solid var(--border); border-radius: 6px;
    font-size: 13px; width: 220px;
  }
  #searchBtn, .toggle-btn, select {
    padding: 8px 12px; border: 1px solid var(--border); border-radius: 6px;
    font-size: 13px; background: white; cursor: pointer;
  }
  #searchBtn { background: var(--blue); color: white; border: none; }

  .controls {
    padding: 10px 20px;
    background: var(--card-bg);
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }
  .toggle-btn.active { background: var(--blue); color: white; }
  .controls label { font-size: 12px; color: var(--text-muted); margin-right: 4px; }

  #map { flex: 1; min-height: 0; }

  #coordBox {
    position: absolute;
    top: 130px;
    right: 20px;
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 16px;
    font-size: 13px;
    z-index: 1000;
    display: none;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  }
  #coordBox .label { color: var(--text-muted); font-size: 11px; text-transform: uppercase; }
  #coordBox .note { color: var(--text-muted); font-size: 11px; margin-top: 6px; max-width: 220px; }
</style>
</head>
<body>
<header>
  <h1>Flood Map Viewer</h1>
  <div id="serverStatus"><span class="status-dot" id="statusDot"></span><span id="statusText">Checking server…</span></div>
  <div class="search-row">
    <input type="text" id="searchInput" placeholder="Search a place, e.g. Kolkata">
    <button id="searchBtn">Search</button>
  </div>
</header>

<div class="controls">
  <button class="toggle-btn active" id="toggleDistricts">WB Districts</button>
  <button class="toggle-btn" id="toggleHistory">Flood History</button>
  <label for="yearSelect">Year</label>
  <select id="yearSelect"></select>
  <label for="monthSelect">Month</label>
  <select id="monthSelect"></select>
</div>

<div id="map"></div>

<div id="coordBox">
  <div class="label">Pinned Location</div>
  <div id="coordText">—</div>
  <div class="note">This project only displays the map. Flood risk scoring lives in project-wb-risk-model / project-panindia-risk-model.</div>
</div>

<script src="https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
  const API_BASE = "";

  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");
  const yearSelect = document.getElementById("yearSelect");
  const monthSelect = document.getElementById("monthSelect");
  const toggleDistricts = document.getElementById("toggleDistricts");
  const toggleHistory = document.getElementById("toggleHistory");
  const coordBox = document.getElementById("coordBox");
  const coordText = document.getElementById("coordText");
  const searchInput = document.getElementById("searchInput");
  const searchBtn = document.getElementById("searchBtn");

  let map, pinMarker;
  let districtsLayer = null;
  let historyLayer = null;
  let districtsVisible = true;
  let historyVisible = false;
  let mapConfig = null;

  function getProp(properties, candidates) {
    for (const key of candidates) {
      if (properties[key] !== undefined) return properties[key];
    }
    return undefined;
  }

  const DISTRICT_NAME_KEYS = ["district", "District", "DISTRICT", "NAME_2", "District_Name"];
  const FLOOD_STATUS_KEYS = ["flood", "Flood", "flood_status", "FLOOD"];

  function districtStyle(feature) {
    const floodVal = getProp(feature.properties, FLOOD_STATUS_KEYS);
    const isFlooded = floodVal === 1 || floodVal === "1" || floodVal === true;
    return {
      fillColor: isFlooded ? "#c0392b" : "#1a9c5d",
      fillOpacity: 0.45,
      color: isFlooded ? "#922b21" : "#166a41",
      weight: 1,
    };
  }

  function historyStyle(feature) {
    const prone = feature.properties.historically_flood_prone;
    return {
      fillColor: "#e67e22",
      fillOpacity: prone ? 0.35 : 0.05,
      color: "#c9701a",
      weight: 1,
      dashArray: "4,3",
    };
  }

  function bindDistrictPopup(feature, layer) {
    const name = getProp(feature.properties, DISTRICT_NAME_KEYS) ?? "Unknown district";
    const floodVal = getProp(feature.properties, FLOOD_STATUS_KEYS);
    const isFlooded = floodVal === 1 || floodVal === "1" || floodVal === true;
    layer.bindTooltip(`<b>${name}</b><br>${isFlooded ? "Flooded this period" : "No flood recorded"}`);
  }

  function bindHistoryPopup(feature, layer) {
    const name = feature.properties.district ?? "Unknown district";
    const count = feature.properties.historical_event_count ?? 0;
    layer.bindTooltip(`<b>${name}</b><br>${count} historical flood event(s) on record`);
  }

  async function loadMapConfig() {
    const res = await fetch(`${API_BASE}/api/map-config`);
    mapConfig = await res.json();

    mapConfig.available_years.forEach(y => {
      const opt = document.createElement("option");
      opt.value = y;
      opt.textContent = y;
      if (y === mapConfig.available_years[mapConfig.available_years.length - 1]) opt.selected = true;
      yearSelect.appendChild(opt);
    });

    mapConfig.monsoon_months.forEach(m => {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = mapConfig.month_names[m] ?? m;
      if (m === mapConfig.monsoon_months[mapConfig.monsoon_months.length - 1]) opt.selected = true;
      monthSelect.appendChild(opt);
    });

    map = L.map("map").setView([mapConfig.map_center.lat, mapConfig.map_center.lon], mapConfig.default_zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    map.on("click", onMapClick);

    await refreshDistrictsLayer();
  }

  function onMapClick(e) {
    const { lat, lng } = e.latlng;
    if (pinMarker) map.removeLayer(pinMarker);
    pinMarker = L.marker([lat, lng]).addTo(map);
    coordText.textContent = `${lat.toFixed(4)}, ${lng.toFixed(4)}`;
    coordBox.style.display = "block";
  }

  async function refreshDistrictsLayer() {
    if (districtsLayer) {
      map.removeLayer(districtsLayer);
      districtsLayer = null;
    }
    if (!districtsVisible) return;

    const year = yearSelect.value;
    const month = monthSelect.value;

    try {
      const res = await fetch(`${API_BASE}/api/wb-geojson/${year}/${month}`);
      if (!res.ok) {
        console.warn(`No GeoJSON for ${year}-${month}`);
        return;
      }
      const geojson = await res.json();
      districtsLayer = L.geoJSON(geojson, { style: districtStyle, onEachFeature: bindDistrictPopup }).addTo(map);
    } catch (e) {
      console.error("Failed to load WB districts layer", e);
    }
  }

  async function refreshHistoryLayer() {
    if (historyLayer) {
      map.removeLayer(historyLayer);
      historyLayer = null;
    }
    if (!historyVisible) return;

    try {
      const res = await fetch(`${API_BASE}/api/flood-history`);
      if (!res.ok) {
        console.warn("Flood history layer not available -- run convert_ifi_to_geojson.py");
        return;
      }
      const geojson = await res.json();
      historyLayer = L.geoJSON(geojson, { style: historyStyle, onEachFeature: bindHistoryPopup }).addTo(map);
    } catch (e) {
      console.error("Failed to load flood history layer", e);
    }
  }

  toggleDistricts.addEventListener("click", () => {
    districtsVisible = !districtsVisible;
    toggleDistricts.classList.toggle("active", districtsVisible);
    refreshDistrictsLayer();
  });

  toggleHistory.addEventListener("click", () => {
    historyVisible = !historyVisible;
    toggleHistory.classList.toggle("active", historyVisible);
    refreshHistoryLayer();
  });

  yearSelect.addEventListener("change", refreshDistrictsLayer);
  monthSelect.addEventListener("change", refreshDistrictsLayer);

  async function runSearch() {
    const query = searchInput.value.trim();
    if (!query) return;

    try {
      const res = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(query + ", India")}&limit=1`
      );
      const results = await res.json();
      if (results.length === 0) {
        alert("Location not found.");
        return;
      }
      const { lat, lon } = results[0];
      map.setView([parseFloat(lat), parseFloat(lon)], 11);
      if (pinMarker) map.removeLayer(pinMarker);
      pinMarker = L.marker([parseFloat(lat), parseFloat(lon)]).addTo(map);
      coordText.textContent = `${parseFloat(lat).toFixed(4)}, ${parseFloat(lon).toFixed(4)}`;
      coordBox.style.display = "block";
    } catch (e) {
      alert("Search failed -- check your internet connection (Nominatim is a live external service).");
    }
  }

  searchBtn.addEventListener("click", runSearch);
  searchInput.addEventListener("keydown", (e) => { if (e.key === "Enter") runSearch(); });

  async function checkHealth() {
    try {
      const res = await fetch(`${API_BASE}/api/health`);
      if (!res.ok) throw new Error("bad status");
      const data = await res.json();
      statusDot.classList.remove("down");
      statusText.textContent = data.flood_history_available
        ? "Server online — flood history layer ready"
        : "Server online — flood history layer NOT generated yet";
    } catch (e) {
      statusDot.classList.add("down");
      statusText.textContent = "Server unreachable — is backend/app.py running?";
    }
  }

  checkHealth();
  loadMapConfig();
</script>
</body>
</html>
```

---

### `README.md`
**Full path:** `project-map-viewer/README.md`

```markdown
# project-map-viewer

Standalone service for Features 1, 2, and 9 (map display, pin/search,
temporal + layer controls). No ML model, no risk logic — this project's
only job is verifying the map renders correctly.

## Setup

1. `cp .env.example .env` and adjust `DATA_LAKE_PATH` if needed.
2. `pip install -r requirements.txt`
3. **Generate the flood-history layer once:** `python scripts/convert_ifi_to_geojson.py`
   (the app will still run without this — the Flood History toggle will
   just return a 404 with a clear message until you run it)
4. `python backend/app.py`
5. Open `http://localhost:5003`

## Resolving the flood-history-source ambiguity

Earlier project documentation referenced a `data/map_data/flood_zones/`
path for the Flood History layer that never actually existed anywhere in
the real data tree. This project treats `data/flood_history.geojson`
(generated by `convert_ifi_to_geojson.py` from `India_Flood_Inventory_v3.csv`
+ `west_bengal_districts.shp`) as the single, canonical source. If you have
a different intended source for this layer, swap it in
`convert_ifi_to_geojson.py` rather than reviving the old path.

## Property-name flexibility

The pre-compiled `wb_monthly_geojson/*.geojson` files are assumed to have
a `flood` property (`1`/`0`) and a district-name property. The frontend
and backend both try a few common variants (see `DISTRICT_NAME_PROPERTY_CANDIDATES`
/ `FLOOD_STATUS_PROPERTY_CANDIDATES` in `config.py`, and the matching JS
arrays in `index.html`). If your polygons render but show up all one
color regardless of month, open a `.geojson` file in a text editor and
check the actual property names.

## API contract

- `GET /api/wb-geojson/<year>/<month>` → raw GeoJSON FeatureCollection, or `404` if that month wasn't pre-compiled
- `GET /api/flood-history` → raw GeoJSON FeatureCollection, or `404` if not yet generated
- `GET /api/map-config` → `{"available_years": [...], "monsoon_months": [...], "month_names": {...}, "map_center": {...}, "default_zoom": 7}`
- `GET /api/health` → `{"status": "ok", "service": "project-map-viewer", "flood_history_available": bool}`

## Status

- [ ] `convert_ifi_to_geojson.py` runs without error and reports a sensible flood-prone-district count
- [ ] WB Districts layer renders and re-colors correctly when changing year/month
- [ ] Flood History layer renders with visibly different districts flagged
- [ ] Search bar correctly pans/pins a known place (e.g. "Kolkata")
- [ ] **READY** once all four above are checked
```

---

## Next

Run this, confirm both layers render and the search bar works, then send **`generate md-4`** for `project-wb-risk-model`.
