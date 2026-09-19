# Future Scopes — IoT & Image Processing Based Flood Prediction System
**Project 14 · Dr. Srirupa Das · AY 2025–26**

---

## Overview

This document captures the three major improvements identified for the next development phase of the flood prediction system. Each scope is grounded in the datasets already collected, the existing codebase (Phases 1–5), and the architectural decisions made during the project build. All three improvements are feasible without acquiring new paid data sources.

---

## Scope 1 — Make the Risk Score Primarily Dataset-Driven

### What the problem is right now

The current 0–100 risk score is approximately 70% dependent on live API calls:

- **OpenWeatherMap** — current rainfall, 24-hour forecast rainfall, atmospheric pressure
- **NASA POWER API** — soil moisture (GWETROOT parameter)
- **SoilGrids (ISRIC)** — soil clay percentage for drainage scoring
- **Open-Elevation API** — terrain height for locations outside East India

This means the system fails or degrades silently whenever any of these third-party APIs is unreachable, rate-limited, or returns stale data. It also means the core risk score — the headline feature of the system — is not reproducible from the project's own data assets.

### What the improvement is

Replace the majority of API calls with lookups against the datasets already collected, reducing API dependency to a single optional call (OpenWeatherMap for live atmospheric pressure only).

### Dataset-to-component mapping

| Score component | Current source | Replacement dataset |
|---|---|---|
| Elevation (terrain) | Open-Elevation API | **DS-27** — NASA SRTM v3, 35 GeoTIFF tiles, 30m resolution, East India. `rasterio` lookup: `<1ms`, no rate limits, 3× higher resolution than the API |
| Rainfall — current + lag | OWM API (24h only) | **DS-26** — IMD gridded .grd files (2018–2025), daily rainfall at 0.25° for all India. Provides T1d–T10d antecedent rainfall, replacing both the OWM rain call and the NASA soil moisture proxy |
| Soil moisture proxy | NASA POWER API | **DS-26** — multi-day antecedent rainfall (T7d, T14d) from IMD is a scientifically valid proxy for soil saturation, matching the approach in DS-10 (INDOFLOODS precipitation variables) |
| Clay % / drainage | SoilGrids API | **DS-06** — Pluvial flood dataset with TWI (Topographic Wetness Index) used to calibrate drainage thresholds. Static per-district values derived once, stored locally |
| R-factor (terrain) | Local Excel (already in place) | **DS-14** — R-Factor Distribution.xlsx, 631 districts. Already implemented; no change needed |
| Proneness label | DS-17/18/19 (already in place) | No change needed — already 100% dataset-driven |
| Atmospheric pressure | OWM API | **Remains as OWM** — no dataset in the collection contains real-time pressure. This becomes the only retained API call (20 pts out of 100) |

### What changes in the code

**`backend/utils/elevation_lookup.py`** — already uses SRTM for WB; extend coverage bounds and verify all 35 tiles are merged correctly for the full East India region.

**`backend/utils/rainfall_lookup.py`** — add a `get_lag_features()` method that returns T1d through T14d rainfall for any lat/lon from DS-26 .grd files. Replace the `fetch_soil_moisture()` NASA API call in `risk_algorithm.py` with the T7d IMD value.

**`backend/risk_algorithm.py`** — remove `fetch_soil_moisture()` and `fetch_clay_percent()` API calls. Replace with local lookups. Keep `fetch_owm_data()` for pressure only; remove the rainfall fields from its usage in hydro scoring.

**Score after this change:**

| Component | Max pts | Driven by |
|---|---|---|
| Terrain | 40 | DS-27 (elevation) + DS-14 (R-factor) + DS-06 (drainage) |
| Hydrology | 40 | DS-26 IMD rainfall (T1d/T7d/T14d) |
| Atmosphere | 20 | OWM API (pressure only) |
| **Total** | **100** | **~85% dataset, ~15% API** |

### Why this matters for the viva

Reduces the system's single point of failure from four external services to one. The risk score becomes reproducible and auditable from the project's own data assets — a significantly stronger engineering argument than "it works when the APIs are up."

---

## Scope 2 — 1-Year, 2-Year, and 3-Year Future Flood Risk Prediction

### What the problem is right now

The system has no future prediction capability. The existing year/month dropdown on the map only shows historical WB flood layers (2018–2024). All three trained ML models use `datetime.now()` — they are hardwired to the current date. There is no API endpoint or UI control that accepts a future year as input.

### What the improvement is

Add a "future mode" to the risk score engine that replaces live API inputs with historically-derived projections, producing a risk score for any user-selected future monsoon season (1, 2, or 3 years from now).

### The scientific basis

Future flood prediction on a 1–3 year horizon does not require a climate model. The correct scientific approach for this window is a **climatological baseline projection**: compute what a typical future monsoon month looks like for a given location using historical averages, then run those values through the existing risk scoring engine unchanged.

This is the same method used by IMD and NDMA for district-level monsoon preparedness planning. It is academically defensible and clearly distinguishable from a weather forecast — which is important to state correctly in the project report and viva.

### How it works

**Step 1 — Compute district monsoon baselines from DS-26**

For each of the 23 WB districts and each monsoon month (June–October), compute:
- Mean seasonal rainfall across 2018–2024 (7 data points)
- Linear trend slope (mm per year) across those 7 points

These are computed once, stored as a lookup table (`data/projections/wb_rainfall_baselines.json`), and never recomputed at runtime.

**Step 2 — Year-specific projection**

When a user selects "2 years from now":

```
projected_rainfall = baseline_mean + (years_ahead × trend_slope)
```

This gives year 1, 2, and 3 genuinely different numbers — not just the same historical average repeated. Seven data points is the minimum viable for a linear regression; the result should be presented with appropriate uncertainty language in the UI ("projected based on 2018–2024 trend").

**Step 3 — Feed projections into the existing scoring engine**

The terrain score is identical to the present-day score (elevation, soil, R-factor do not change on 1–3 year timescales).

The hydrology score uses the projected rainfall values instead of the live IMD/OWM values.

The atmosphere score is set to 0 in future mode — no dataset in the collection contains future pressure or storm data. This affects only 20 points out of 100 and should be labelled clearly in the UI ("atmospheric data not available for future projection").

The WB district Model 3 can be run in future mode by feeding the projected rainfall lag features (T1d–T14d computed from the baseline) as input instead of real IMD values. The model outputs a flood probability for the projected conditions.

**Step 4 — UI changes**

Replace the single "Check Flood Risk" button with a mode selector:

```
[ Live Risk ]   [ 1 Year ]   [ 2 Years ]   [ 3 Years ]
```

When any future mode is selected:
- The risk score is computed using projected values
- The score card shows a label: "Projected · Based on 2018–2024 monsoon patterns"
- The atmospheric bar is greyed out with a note: "Not applicable in projection mode"
- The 7-year rainfall chart (already implemented) doubles as the data source visualisation

**Backend change — one new API endpoint parameter**

```
GET /api/flood-risk?lat=22.57&lon=88.36&mode=future&years_ahead=2
```

The existing `compute_risk_score()` function gains a `mode` parameter. When `mode="future"`, it bypasses all live API calls and uses the baseline lookup instead.

### What this does NOT claim to do

The future scores for year 1, year 2, and year 3 are projections based on historical patterns — not forecasts based on atmospheric modelling. They answer the question: "If conditions in that future monsoon season follow historical trends for this location, what is the flood risk?" They do not account for El Niño/La Niña cycles, inter-annual variability, or climate change beyond what is already visible in the 7-year linear trend. This distinction must be communicated in the UI and the project report.

### Optional enhancement (if time permits)

IMD publishes a free historical cyclone track dataset (1891–present) covering Bay of Bengal depressions. Adding this would allow the atmospheric component to be partially filled in future mode using historical cyclone frequency per district per month — converting the atmosphere score from "always 0 in future mode" to "climatological cyclone risk score." This is not required for a functional implementation but would strengthen the atmospheric component significantly.

---

## Scope 3 — Satellite Image Integrated into the Risk Prediction Algorithm

### What the problem is right now

The satellite image processing and the risk score algorithm are two completely separate, non-communicating features:

- The risk score uses API data only — no satellite image is involved at any point
- The image upload uses OpenCV to detect water pixels — the result (flood percentage) is displayed as a separate panel but never fed into the risk score

This means the system's title ("IoT and Image Processing Based") is only partially true — the image processing component monitors but does not predict. The satellite data and the ML-based risk score live in separate silos.

### What the improvement is

Automatically look up the Copernicus GFM satellite pixel value at the user's pinned coordinates and incorporate that value as a fourth scored component in the risk algorithm — without requiring any manual image upload.

### Why this approach is better than the current upload feature

The 8 local Copernicus GFM GeoTIFF files (`WB_flood_2018.tif` through `WB_flood_2025.tif`) are binary rasters where every pixel is already 1 (flooded) or 0 (not flooded), pre-processed by ESA. This means flood detection for WB locations does not require OpenCV colour segmentation at all — the answer is already in the pixel value. A `rasterio` coordinate lookup takes under 1ms and is more accurate than HSV colour thresholding on a visual image.

### New file: `backend/utils/satellite_lookup.py`

```python
class SatelliteLookup:
    TIF_PATH_TEMPLATE = "data/image_processing/flood_extent/WB_flood_{year}.tif"
    LATEST_AVAILABLE_YEAR = 2025   # update as new Copernicus files are added

    def get(self, lat, lon, year=None):
        """
        Returns:
          flood_pixel_value   : 1 (flooded) or 0 (not flooded) at exact pin
          flood_extent_pct    : % of pixels within 5km radius that are flooded
          satellite_data_available : True only for WB locations with a TIF file
          source              : filename used
        """
```

The method:
1. Checks whether the coordinates fall within the WB coverage bounds (85–90°E, 21–28°N)
2. Caps the year at `LATEST_AVAILABLE_YEAR` if the requested year exceeds available data
3. Opens the appropriate TIF with `rasterio`
4. Reads the single pixel at the exact lat/lon
5. Reads a 5km radius window of surrounding pixels and computes the percentage that are flooded
6. Returns both values — the point value and the area percentage

### New score component: Satellite Flood Extent (20 pts)

```python
def compute_satellite_score(flood_extent_pct, flood_pixel_value, data_available):
    if not data_available:
        return 0.0   # no penalty for locations outside WB coverage

    base = 15.0 if flood_pixel_value == 1 else 0.0
    extent_score = min(flood_extent_pct / 50.0, 1.0) * 5.0
    return min(base + extent_score, 20.0)
```

### Adjusted score weights

When satellite data is available (WB locations), points are redistributed across four components. When it is not available (outside WB), the original three-component weights apply unchanged.

| Component | Original (no sat data) | With satellite data |
|---|---|---|
| Terrain | 40 pts | 30 pts |
| Hydrology | 40 pts | 35 pts |
| Atmosphere | 20 pts | 15 pts |
| Satellite Flood Extent | 0 pts | 20 pts |
| **Total** | **100 pts** | **100 pts** |

The total is always 100 regardless of location — the satellite component adds evidence where available without penalising locations outside coverage.

### Changes to existing files

**`backend/app.py`** — add one line to startup:
```python
from backend.utils.satellite_lookup import SatelliteLookup
app.config["SAT_LOOKUP"] = SatelliteLookup()
```

**`backend/risk_algorithm.py`** — `compute_risk_score()` gains a `sat_lookup=None` parameter. When provided, it calls `sat_lookup.get()`, computes the satellite score, and adjusts the other three weights proportionally.

**`backend/routes/risk.py`** — pass `sat_lookup` from `current_app.config` into `compute_risk_score()`.

**`frontend/js/results.js`** and **`frontend/index.html`** — add a fourth factor bar labelled "Satellite Flood Extent" that appears only when `risk.satellite_data_available` is true. Shows the score out of 20 and a note: "X% of surrounding area flooded (Copernicus GFM {year})".

### Year selection for the satellite component

**In live mode:** use `min(current_year, LATEST_AVAILABLE_YEAR)` — always the most recent available TIF. This prevents silent failures when the current calendar year exceeds the latest downloaded file.

**In future mode (Scope 2):** use the average `flood_extent_pct` across all 8 years at that location as the satellite input, consistent with the climatological baseline approach used for rainfall.

### What this achieves for the project

After this integration, when a user pins any West Bengal location:

```
User pins Howrah (22.58, 88.31)
        ↓
Terrain Score    : 28/30   (SRTM elevation + R-factor + drainage)
Hydrology Score  : 30/35   (IMD T7d rainfall + soil proxy)
Atmosphere Score : 12/15   (OWM pressure)
Satellite Score  : 18/20   (pixel=1 + 34% surrounding area flooded · WB_flood_2024.tif)
        ↓
Total: 88/100 — HIGH RISK
```

The project title "IoT and Image Processing Based Flood Prediction System" becomes fully accurate — the image processing component now directly drives 20% of the prediction score rather than existing as a disconnected display feature.

### Important distinction to state in the viva

The satellite TIF files are annual peak-flood composites, not live feeds. The satellite component contributes **historical spatial evidence** ("this area was confirmed flooded during the 2024 monsoon season by ESA Sentinel-1 SAR") rather than a real-time measurement. This is a strength, not a weakness — it grounds the prediction in verified satellite observation rather than relying solely on algorithm outputs. A live feed would require a Copernicus real-time subscription and is outside the scope of a student project.

---

## Implementation Priority

| Order | Scope | Reason |
|---|---|---|
| 1st | **Scope 3** — Satellite integration | Smallest code change (one new utility file, one new score component), highest academic impact (fixes the disconnected-modules problem, justifies the project title) |
| 2nd | **Scope 1** — Dataset-driven score | Removes fragile API dependencies; makes the system work offline; improves score accuracy with real IMD data over synthetic OWM rain values |
| 3rd | **Scope 2** — Future prediction | Builds on Scope 1 (needs IMD baselines already computed) and Scope 3 (satellite component needs year-selection logic already defined) |

---

## Datasets Required

All three scopes are implementable using datasets already in the collection. No new paid data sources are required.

| Dataset | Used by scope |
|---|---|
| DS-26 · IMD .grd files (2018–2025) | Scope 1 (rainfall replacement), Scope 2 (baseline computation) |
| DS-27 · NASA SRTM 35 tiles | Scope 1 (elevation replacement) |
| DS-14 · R-Factor Excel | Scope 1 (already in use; no change) |
| DS-06 · Pluvial TWI data | Scope 1 (drainage threshold calibration) |
| DS-24 · Copernicus GFM TIFs (2018–2025) | Scope 3 (satellite lookup) |
| DS-05 · WB flood labels (2018–2024) | Scope 2 (Model 3 future mode input) |
| DS-17/18/19 · DFSI + IFI impact data | All scopes (proneness — already in place) |

**Optional addition for Scope 2:** IMD historical cyclone track dataset (free, published by IMD) — would allow the atmospheric component to be partially filled in future mode using cyclone frequency rather than defaulting to zero.

---

*Document compiled from project architecture review and implementation planning sessions · Project 14 · AY 2025–26*
