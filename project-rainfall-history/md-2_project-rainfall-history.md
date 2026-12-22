# md-2 — `project-rainfall-history/` — Full Source

Standalone project. Covers Feature 7 (Historical Rainfall Chart) only. No ML model, no external API — reads IMD 0.25° gridded binary rainfall files directly.

**A note on `imdlib`:** the original project used the `imdlib` library to read these `.grd` files. Rather than guess at `imdlib`'s exact API/file-naming assumptions from memory (which risks silently wrong results), this version implements a small, self-contained binary reader against the IMD gridded-data format directly — 129×135 grid points, 0.25° resolution, daily float32 records. This is a deliberate, documented substitution, not an oversight: the per-year file size this produces (~24.2–24.3MB for a 365/366-day year) matches what your `data_tree.md` already reports for these exact files, which is a good sign the grid dimensions and format assumed here are correct. If numbers come out wrong, the single most likely cause is byte order — see the `DTYPE` note in `config.py`.

**Auto-generated file in this project:** `reports/rainfall_crossvalidation.csv` — produced by running `scripts/cross_validate_rainfall.py`. Not checked in as-is; regenerate it after you confirm the reader is reading your actual files correctly.

---

## File list

```
project-rainfall-history/
├── .env.example                       [hand-written]
├── requirements.txt                   [hand-written]
├── README.md                          [hand-written]
├── backend/
│   ├── __init__.py                    [hand-written — empty]
│   ├── config.py                      [hand-written]
│   ├── rainfall_lookup.py             [hand-written]
│   └── app.py                         [hand-written]
├── scripts/
│   └── cross_validate_rainfall.py     [hand-written]
├── reports/
│   └── rainfall_crossvalidation.csv   [🔧 AUTO-GENERATED — produced by cross_validate_rainfall.py, not shown]
└── frontend/
    └── index.html                     [hand-written]
```

**Data this project reads (must already exist in `data-lake/`):**
`rainfall/annual/rain_ind0.25_18.grd` … `rain_ind0.25_24.grd` (2018–2024, one file per year).

---

### `.env.example`
**Full path:** `project-rainfall-history/.env.example`

```
# Path to the shared data-lake/ folder (see subproject_folder_structures.md)
DATA_LAKE_PATH=../data-lake

# Server config (optional -- defaults shown)
HOST=0.0.0.0
PORT=5002
FLASK_DEBUG=true
```

No API key needed — this project is fully offline.

---

### `requirements.txt`
**Full path:** `project-rainfall-history/requirements.txt`

```
Flask==3.0.3
numpy==1.26.4
pandas==2.2.2
python-dotenv==1.0.1
```

`imdlib` is intentionally NOT a dependency here — see the note at the top of this document.

---

### `backend/__init__.py`
**Full path:** `project-rainfall-history/backend/__init__.py`

```python
# Intentionally empty -- makes `backend` importable as a package.
```

---

### `backend/config.py`
**Full path:** `project-rainfall-history/backend/config.py`

```python
"""
Configuration for project-rainfall-history.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent  # project-rainfall-history/
DATA_LAKE_PATH = Path(os.getenv("DATA_LAKE_PATH", "../data-lake")).resolve()

RAINFALL_ANNUAL_DIR = DATA_LAKE_PATH / "rainfall" / "annual"
RAINFALL_FILENAME_TEMPLATE = "rain_ind0.25_{yy}.grd"  # yy = 2-digit year, e.g. "18" for 2018

# ---------------------------------------------------------------------------
# IMD 0.25 deg gridded rainfall format
# ---------------------------------------------------------------------------
GRID_LAT_START = 6.5     # degrees N
GRID_LON_START = 66.5    # degrees E
GRID_RESOLUTION = 0.25   # degrees
GRID_NLAT = 129          # (38.5 - 6.5) / 0.25 + 1
GRID_NLON = 135          # (100.0 - 66.5) / 0.25 + 1
MISSING_VALUE = -999.0

# Byte order of the float32 values in the .grd files.
# '>f4' = big-endian (the common convention for IMD-distributed binaries,
#         since they were originally produced on Fortran/Unix systems).
# If get_7year_history() returns values that look wildly wrong (e.g. every
# day reads as "missing", or totals in the millions), the file is almost
# certainly the OTHER byte order -- switch this to '<f4' and retry.
GRID_DTYPE = ">f4"

# ---------------------------------------------------------------------------
# Feature 7: which years to show, and the monsoon window used for the total
# ---------------------------------------------------------------------------
HISTORY_YEARS = list(range(2018, 2025))  # 2018-2024 inclusive
MONSOON_START_MONTH_DAY = (6, 1)    # June 1
MONSOON_END_MONTH_DAY = (10, 31)    # October 31

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5002))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
```

---

### `backend/rainfall_lookup.py`
**Full path:** `project-rainfall-history/backend/rainfall_lookup.py`

```python
"""
rainfall_lookup.py

Reads IMD 0.25-degree gridded daily rainfall binaries directly (no imdlib
dependency -- see the note at the top of this document for why) and
computes monsoon-season (June-October) rainfall totals for a pinned
(lat, lon), across the years in config.HISTORY_YEARS.

Instantiated ONCE at Flask startup (see app.py). All 7 years are loaded
into memory up front (~170MB total) so per-request lookups are fast.
"""

from datetime import date
from pathlib import Path

import numpy as np

from backend import config


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_year(year: int) -> int:
    return 366 if _is_leap(year) else 365


def _year_filepath(year: int) -> Path:
    yy = str(year)[-2:]
    return config.RAINFALL_ANNUAL_DIR / config.RAINFALL_FILENAME_TEMPLATE.format(yy=yy)


def _read_year_grid(year: int) -> np.ndarray:
    """Reads one year's .grd file into a (days, GRID_NLAT, GRID_NLON) array."""
    filepath = _year_filepath(year)
    if not filepath.exists():
        raise FileNotFoundError(
            f"Missing rainfall grid file for {year}: {filepath}. "
            f"Check RAINFALL_ANNUAL_DIR and RAINFALL_FILENAME_TEMPLATE in config.py."
        )

    n_days = _days_in_year(year)
    expected_values = n_days * config.GRID_NLAT * config.GRID_NLON

    raw = np.fromfile(filepath, dtype=config.GRID_DTYPE, count=expected_values)

    if raw.size != expected_values:
        raise ValueError(
            f"{filepath.name}: expected {expected_values} float values "
            f"({n_days} days x {config.GRID_NLAT} x {config.GRID_NLON}) but read {raw.size}. "
            f"The file may be corrupt, or GRID_NLAT/GRID_NLON/GRID_DTYPE in config.py "
            f"don't match this file's actual format."
        )

    return raw.reshape(n_days, config.GRID_NLAT, config.GRID_NLON)


def _latlon_to_index(lat: float, lon: float):
    """Nearest-grid-cell lookup. Out-of-range coordinates are clamped to the
    nearest edge cell rather than raising -- callers should sanity-check
    that the pinned point is actually within India before trusting the
    result, e.g. via project-dfsi-proneness's district resolution."""
    lat_idx = int(round((lat - config.GRID_LAT_START) / config.GRID_RESOLUTION))
    lon_idx = int(round((lon - config.GRID_LON_START) / config.GRID_RESOLUTION))
    lat_idx = max(0, min(config.GRID_NLAT - 1, lat_idx))
    lon_idx = max(0, min(config.GRID_NLON - 1, lon_idx))
    return lat_idx, lon_idx


def _monsoon_day_range(year: int):
    start = date(year, *config.MONSOON_START_MONTH_DAY).timetuple().tm_yday - 1
    end = date(year, *config.MONSOON_END_MONTH_DAY).timetuple().tm_yday - 1
    return start, end  # 0-indexed, inclusive


class RainfallLookup:
    def __init__(self):
        self._year_grids = {}
        print(f"[rainfall_lookup] loading {len(config.HISTORY_YEARS)} year(s) of grid data...")
        for year in config.HISTORY_YEARS:
            print(f"[rainfall_lookup]   {year} ...")
            self._year_grids[year] = _read_year_grid(year)
        print("[rainfall_lookup] ready.")

    def get_7year_history(self, lat: float, lon: float):
        lat_idx, lon_idx = _latlon_to_index(lat, lon)

        monsoon_totals_mm = {}
        warnings = []

        for year in config.HISTORY_YEARS:
            grid = self._year_grids[year]
            start_idx, end_idx = _monsoon_day_range(year)
            daily_values = grid[start_idx:end_idx + 1, lat_idx, lon_idx]

            valid_mask = daily_values > (config.MISSING_VALUE + 1.0)
            valid_values = daily_values[valid_mask]
            missing_days = int((~valid_mask).sum())

            if valid_values.size == 0:
                monsoon_totals_mm[year] = None
                warnings.append(f"{year}: no valid data at this grid cell (all {missing_days} days missing)")
            else:
                monsoon_totals_mm[year] = round(float(valid_values.sum()), 1)
                if missing_days > 0:
                    warnings.append(f"{year}: {missing_days} missing day(s) excluded from total")

        valid_totals = [v for v in monsoon_totals_mm.values() if v is not None]
        seven_year_average_mm = round(sum(valid_totals) / len(valid_totals), 1) if valid_totals else None

        deviations = {}
        if seven_year_average_mm is not None:
            for year, total in monsoon_totals_mm.items():
                if total is not None:
                    deviations[year] = round(total - seven_year_average_mm, 1)

        return {
            "lat": lat,
            "lon": lon,
            "grid_cell": {"lat_idx": lat_idx, "lon_idx": lon_idx},
            "monsoon_window": f"{config.MONSOON_START_MONTH_DAY[0]}/{config.MONSOON_START_MONTH_DAY[1]} - "
                               f"{config.MONSOON_END_MONTH_DAY[0]}/{config.MONSOON_END_MONTH_DAY[1]}",
            "monsoon_totals_mm": monsoon_totals_mm,
            "seven_year_average_mm": seven_year_average_mm,
            "deviation_from_average_mm": deviations,
            "warnings": warnings,
        }
```

---

### `backend/app.py`
**Full path:** `project-rainfall-history/backend/app.py`

```python
"""
project-rainfall-history -- standalone Flask app.

Run:
    cd project-rainfall-history
    python backend/app.py
Then open:
    http://localhost:5002
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.rainfall_lookup import RainfallLookup

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

print("=" * 60)
print("project-rainfall-history starting up")
print("=" * 60)
rainfall_lookup = RainfallLookup()


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "project-rainfall-history",
        "years_loaded": list(rainfall_lookup._year_grids.keys()),
    })


@app.route("/api/rainfall-history")
def rainfall_history():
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

    result = rainfall_lookup.get_7year_history(lat, lon)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
```

---

### `scripts/cross_validate_rainfall.py`
**Full path:** `project-rainfall-history/scripts/cross_validate_rainfall.py`

```python
"""
cross_validate_rainfall.py

Runs RainfallLookup against a handful of well-known West Bengal locations
and writes the results to reports/rainfall_crossvalidation.csv.

This script does NOT automatically prove correctness -- there's no bundled
ground-truth file to diff against. It produces numbers for YOU to sanity
check against IMD's own published district rainfall normals. Look for:
  - Monsoon totals in a plausible range for West Bengal (roughly 800-2500mm
    for most districts; hill districts like Darjeeling can run higher)
  - No wild, unexplained swings between adjacent years at the same point
  - `missing_days` staying at 0 or near-0 -- a large value strongly
    suggests a byte-order problem (see GRID_DTYPE in backend/config.py)

Run:
    cd project-rainfall-history
    python scripts/cross_validate_rainfall.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from backend.rainfall_lookup import RainfallLookup

TEST_LOCATIONS = {
    "Kolkata":     (22.5726, 88.3639),
    "Malda":       (25.0000, 88.1333),
    "Darjeeling":  (27.0410, 88.2663),
    "Jalpaiguri":  (26.5199, 88.7297),
    "Murshidabad": (24.1750, 88.2800),
    "Purulia":     (23.3320, 86.3650),  # drier western district, useful contrast
}

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "reports" / "rainfall_crossvalidation.csv"


def main():
    print("Loading rainfall grids (this takes a few seconds)...")
    lookup = RainfallLookup()

    rows = []
    for name, (lat, lon) in TEST_LOCATIONS.items():
        print(f"\n{name} ({lat}, {lon})")
        result = lookup.get_7year_history(lat, lon)

        for year, total in result["monsoon_totals_mm"].items():
            rows.append({
                "location": name,
                "lat": lat,
                "lon": lon,
                "year": year,
                "monsoon_total_mm": total,
            })
            print(f"  {year}: {total} mm")

        print(f"  7-year average: {result['seven_year_average_mm']} mm")
        if result["warnings"]:
            print(f"  WARNINGS: {result['warnings']}")

        rows.append({
            "location": name,
            "lat": lat,
            "lon": lon,
            "year": "7yr_average",
            "monsoon_total_mm": result["seven_year_average_mm"],
        })

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUTPUT_PATH, index=False)
    print(f"\nWrote {OUTPUT_PATH}")
    print("Now compare a few of these totals against IMD's published district rainfall normals.")


if __name__ == "__main__":
    main()
```

---

### `frontend/index.html`
**Full path:** `project-rainfall-history/frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>7-Year Rainfall History</title>
<style>
  :root {
    --bg: #f5f7fa;
    --card-bg: #ffffff;
    --border: #dfe3ea;
    --text: #1c2430;
    --text-muted: #667085;
    --blue: #2563eb;
    --bar: #3b82f6;
    --avg-line: #c0392b;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 24px 16px 60px;
  }
  .wrap { max-width: 680px; margin: 0 auto; }
  h1 { font-size: 22px; margin-bottom: 4px; }
  .subtitle { color: var(--text-muted); font-size: 14px; margin-bottom: 20px; }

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
    width: 100%; padding: 10px 12px; border: 1px solid var(--border);
    border-radius: 6px; font-size: 14px;
  }
  button {
    background: var(--blue); color: white; border: none; padding: 11px 18px;
    border-radius: 6px; font-size: 14px; font-weight: 600; cursor: pointer; width: 100%;
  }
  button:hover { opacity: 0.92; }
  button:disabled { opacity: 0.5; cursor: not-allowed; }

  .result-label {
    font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em;
    color: var(--text-muted); margin-bottom: 4px;
  }
  .result-value { font-size: 16px; font-weight: 600; margin-bottom: 14px; }

  .chart {
    position: relative;
    display: flex;
    align-items: flex-end;
    gap: 10px;
    height: 200px;
    padding-top: 24px;
    margin-top: 8px;
  }
  .bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; height: 100%; justify-content: flex-end; }
  .bar {
    width: 100%;
    background: var(--bar);
    border-radius: 4px 4px 0 0;
    position: relative;
    min-height: 2px;
  }
  .bar-value { font-size: 11px; color: var(--text-muted); margin-bottom: 4px; }
  .bar-label { font-size: 12px; color: var(--text-muted); margin-top: 6px; }
  .avg-line {
    position: absolute; left: 0; right: 0; border-top: 2px dashed var(--avg-line);
  }
  .avg-caption { font-size: 11px; color: var(--avg-line); text-align: right; margin-top: 2px; }

  table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 12px; }
  th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border); }
  th { color: var(--text-muted); font-weight: 600; }

  .error-box {
    background: #fdecea; border: 1px solid #f3c1bb; color: #c0392b;
    padding: 12px 14px; border-radius: 8px; font-size: 14px;
  }
  .warn-box {
    background: #fff8e6; border: 1px solid #f0d9a0; color: #8a6a1a;
    padding: 10px 12px; border-radius: 8px; font-size: 12px; margin-top: 10px;
  }
  .empty-note { color: var(--text-muted); font-size: 13px; }
  .status-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #1a9c5d; margin-right: 6px; }
  .status-dot.down { background: #c0392b; }
  #serverStatus { font-size: 12px; color: var(--text-muted); margin-bottom: 20px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>7-Year Rainfall History</h1>
  <div class="subtitle">Monsoon-season (June–October) totals, 2018–2024, from offline IMD gridded data.</div>
  <div id="serverStatus"><span class="status-dot" id="statusDot"></span><span id="statusText">Checking server…</span></div>

  <div class="card">
    <div class="row">
      <div>
        <label for="lat">Latitude</label>
        <input type="number" id="lat" step="0.0001" value="25.0000">
      </div>
      <div>
        <label for="lon">Longitude</label>
        <input type="number" id="lon" step="0.0001" value="88.1333">
      </div>
    </div>
    <button id="checkBtn">Get Rainfall History</button>
    <div class="hint" style="font-size:12px;color:var(--text-muted);margin-top:6px;">Default coordinates are near Malda, West Bengal.</div>
  </div>

  <div id="results"></div>
</div>

<script>
  const API_BASE = "";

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
      statusText.textContent = `Server online — years loaded: ${data.years_loaded.join(", ")}`;
    } catch (e) {
      statusDot.classList.add("down");
      statusText.textContent = "Server unreachable — is backend/app.py running?";
    }
  }

  function renderChart(totals, average) {
    const years = Object.keys(totals);
    const values = years.map(y => totals[y] ?? 0);
    const maxValue = Math.max(...values, average || 0, 1);

    const avgPct = average ? (average / maxValue) * 100 : null;

    const bars = years.map(y => {
      const val = totals[y];
      const pct = val !== null ? (val / maxValue) * 100 : 0;
      return `
        <div class="bar-col">
          <div class="bar-value">${val !== null ? val.toFixed(0) : "N/A"}</div>
          <div class="bar" style="height:${pct}%;"></div>
          <div class="bar-label">${y}</div>
        </div>
      `;
    }).join("");

    const avgLine = avgPct !== null
      ? `<div class="avg-line" style="bottom:${avgPct}%;"></div>`
      : "";

    return `
      <div class="chart">
        ${avgLine}
        ${bars}
      </div>
      ${average !== null ? `<div class="avg-caption">- - - 7-year average: ${average.toFixed(0)} mm</div>` : ""}
    `;
  }

  function renderTable(totals, deviations) {
    const rows = Object.keys(totals).map(y => `
      <tr>
        <td>${y}</td>
        <td>${totals[y] !== null ? totals[y].toFixed(1) + " mm" : "N/A"}</td>
        <td>${deviations[y] !== undefined ? (deviations[y] >= 0 ? "+" : "") + deviations[y].toFixed(1) + " mm" : "—"}</td>
      </tr>
    `).join("");
    return `
      <table>
        <thead><tr><th>Year</th><th>Monsoon Total</th><th>vs. Average</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  function renderResult(data) {
    const warnBlock = data.warnings && data.warnings.length > 0
      ? `<div class="warn-box">${data.warnings.join("<br>")}</div>`
      : "";

    resultsEl.innerHTML = `
      <div class="card">
        <div class="result-label">Grid Cell Resolved</div>
        <div class="result-value" style="font-weight:400;font-size:13px;">
          lat_idx=${data.grid_cell.lat_idx}, lon_idx=${data.grid_cell.lon_idx} · monsoon window ${data.monsoon_window}
        </div>
        ${renderChart(data.monsoon_totals_mm, data.seven_year_average_mm)}
        ${renderTable(data.monsoon_totals_mm, data.deviation_from_average_mm)}
        ${warnBlock}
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
    checkBtn.textContent = "Loading…";
    resultsEl.innerHTML = `<div class="card"><div class="empty-note">Loading…</div></div>`;

    try {
      const res = await fetch(`${API_BASE}/api/rainfall-history?lat=${lat}&lon=${lon}`);
      const data = await res.json();
      if (!res.ok) {
        resultsEl.innerHTML = `<div class="card"><div class="error-box">${data.error || "Request failed."}</div></div>`;
      } else {
        renderResult(data);
      }
    } catch (e) {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">Could not reach the server. Is backend/app.py running on port 5002?</div></div>`;
    } finally {
      checkBtn.disabled = false;
      checkBtn.textContent = "Get Rainfall History";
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
**Full path:** `project-rainfall-history/README.md`

```markdown
# project-rainfall-history

Standalone service for Feature 7 (Historical Rainfall Chart). No ML model,
no external API — reads IMD 0.25-degree gridded daily rainfall binaries
directly and computes monsoon-season (June-October) totals for 2018-2024.

## Setup

1. `cp .env.example .env` and adjust `DATA_LAKE_PATH` if needed.
2. `pip install -r requirements.txt`
3. `python backend/app.py`
4. Open `http://localhost:5002`

## IMPORTANT — verify the binary format before trusting any numbers

This project reads `.grd` files with a hand-written binary parser (see the
note at the top of the full-source document for why `imdlib` isn't used
here). Before relying on any output:

1. Run `python scripts/cross_validate_rainfall.py`.
2. Check the printed `missing_days` counts — they should be at or near 0.
   A high count on every location is the signature of a byte-order
   mismatch: open `backend/config.py` and flip `GRID_DTYPE` from `'>f4'`
   to `'<f4'` (or back), then re-run.
3. Eyeball the totals against IMD's own published district rainfall
   normals for West Bengal — they should land roughly in the 800-2500mm
   range for most districts.

Once these check out, `reports/rainfall_crossvalidation.csv` is your
saved evidence that the reader is correct for your actual files.

## API contract

`GET /api/rainfall-history?lat={lat}&lon={lon}`

```json
{
  "lat": 25.0,
  "lon": 88.1333,
  "grid_cell": {"lat_idx": 74, "lon_idx": 87},
  "monsoon_window": "6/1 - 10/31",
  "monsoon_totals_mm": {"2018": 1054.3, "2019": 1180.2, "2020": 1301.5, "2021": 1245.0, "2022": 1190.8, "2023": 1402.1, "2024": 1389.4},
  "seven_year_average_mm": 1251.9,
  "deviation_from_average_mm": {"2018": -197.6, "2019": -71.7, "2020": 49.6, "2021": -6.9, "2022": -61.1, "2023": 150.2, "2024": 137.5},
  "warnings": []
}
```

`GET /api/health` → `{"status": "ok", "service": "project-rainfall-history", "years_loaded": [2018, ..., 2024]}`

## Status

- [ ] `cross_validate_rainfall.py` runs with `missing_days` near 0 across all test locations
- [ ] Totals fall in a plausible range when eyeballed against IMD published normals
- [ ] Frontend chart renders correctly for at least 2 different coordinates
- [ ] **READY** once all three above are checked
```

---

## Next

Run this, confirm the rainfall reader produces sane numbers against `cross_validate_rainfall.py`, then send **`generate md-3`** for `project-map-viewer`.
