# Dynamic Flood Susceptibility & Risk Intelligence System (DFSI Platform)
## Comprehensive Technical Documentation: The 7 Core Features

This document provides a single, unified reference manual for all **7 modular features** across the flood prediction workspace. Each feature operates as an independent micro-service with its own dedicated backend (Flask), frontend UI, computational engine, and data interfaces, while sharing common geospatial and environmental assets from the root [`data-lake/`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/data-lake).

---

## System Architecture & Port Allocation

```mermaid
flowchart TD
    subgraph DataLake ["Shared data-lake/"]
        D1["Boundaries\n(India & WB Shapefiles)"]
        D2["Terrain & Soil\n(DEM, Clay, R-Factor)"]
        D3["Rainfall Grids\n(IMD 0.25 deg 2018-2025)"]
        D4["Historical & Satellite\n(IFI v3, Sentinel-1 Masks)"]
        D5["ML Training\n(Kaggle S4E5, Enriched Labels)"]
    end

    subgraph Features ["The 7 Feature Micro-Services"]
        F1["Feature 1: DFSI Proneness\n(:5001)"]
        F2["Feature 2: Rainfall History\n(:5002)"]
        F3["Feature 3: Geospatial Map Viewer\n(:5003)"]
        F4["Feature 4: WB Risk Model\n(:5004)"]
        F5["Feature 5: Pan-India Risk Model\n(:5005)"]
        F6["Feature 6: Flood Image Segmentation\n(:5006)"]
        F7["Feature 7: Future Climate Projection\n(:5007)"]
    end

    D1 --> F1 & F3 & F4 & F5 & F7
    D2 --> F4 & F5 & F7
    D3 --> F2 & F4 & F5 & F7
    D4 --> F1 & F3 & F4 & F6
    D5 --> F4 & F5
    F4 -.->|"Trained Model & Baseline"| F7
```

### Quick Service Registry

| # | Directory | Default Port | Primary Function | Computational Paradigm |
|---|---|---|---|---|
| **1** | [`project-dfsi-proneness`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/project-dfsi-proneness) | `5001` | Long-term district flood severity, impact context, and nearby dam hazards | Deterministic spatial lookups & Haversine distance |
| **2** | [`project-rainfall-history`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/project-rainfall-history) | `5002` | 7-year monsoon rainfall totals (2018–2024), normals, and deviations | Binary gridded observation slicing & NumPy aggregation |
| **3** | [`project-map-viewer`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/project-map-viewer) | `5003` | Interactive geospatial Leaflet viewer for monthly and historical flood layers | GeoJSON precompilation & client-side rendering |
| **4** | [`project-wb-risk-model`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/project-wb-risk-model) | `5004` | West Bengal localized risk scoring, ML classifier, and historical probabilities | Hybrid: 4-factor heuristic + RandomForest + SHAP |
| **5** | [`project-panindia-risk-model`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/project-panindia-risk-model) | `5005` | National flood susceptibility scoring with auxiliary ML regression | Hybrid: 3-factor heuristic + XGBoost Regressor + SHAP |
| **6** | [`project-image-segmentation`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/project-image-segmentation) | `5006` | Flood water detection, surface area extent %, and visual boundary contouring | Computer Vision: Multi-band HSV thresholding & morphology |
| **7** | [`project-future-projection`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/project-future-projection) | `5007` | Near-future (1–3 years) flood risk projection under localized climate trends | Trend-scaled ML inference (Linear fit + Random Forest) |

---

## How to Run Any Feature

Each service is self-contained. To run any feature:

1. **Navigate to the target folder**:
   ```powershell
   cd project-dfsi-proneness       # Replace with target feature folder
   ```
2. **Ensure dependencies are installed**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Verify the environment configuration**:
   Ensure `.env` exists (copied from `.env.example`). The default `DATA_LAKE_PATH=../data-lake` resolves to the workspace data lake.
4. **Start the backend server**:
   ```powershell
   python backend/app.py
   ```
5. **Access the web interface**:
   Open `http://localhost:<PORT>` in any browser.

---

## Detailed Technical Profiles of the 7 Features

---

### Feature 1: District Flood Severity & Proneness (`project-dfsi-proneness`)

#### 1. What the Feature Does
`project-dfsi-proneness` is a long-term, spatial vulnerability indexing service covering all 641 districts of India. Given a geographic coordinate (`lat`, `lon`), it answers:
1. Which Indian district and state contain this point?
2. What is the district's long-term flood vulnerability based on the District Flood Severity Index (DFSI)?
3. What is the recorded historical impact in this district (fatalities, injuries, mean flood duration)?
4. What critical water infrastructure (dams and reservoirs) lies within a 50 km radius that could present structural or release hazards?

> [!NOTE]
> This service is **not** a real-time warning system or weather forecast. It computes long-term geographic baseline susceptibility using deterministic spatial joins and rules.

#### 2. Datasets Used
* **`boundaries/India_District.shp`** *(Dataset 1)*: National district polygon layer (reprojected to EPSG:4326) used for point-in-polygon resolution via `DISTRICT` and `ST_NM` fields.
* **`proneness/DFSI.csv`** *(Dataset 6)*: Precomputed district-level DFSI scores (`DFSI` column) derived from multi-criteria vulnerability analysis.
* **`proneness/District_FloodImpact.csv`** *(Dataset 7)*: Historical human impact data (`Dist_Name`, `Human_fatality`, `Human_injured`, `Mean_Flood_Duration`).
* **`proneness/India_Flood_Inventory_v3.csv`** *(Dataset 8)*: National historical flood inventory used for historical event frequency.
* **`proneness/dams and reservoirs (1).csv`** *(Dataset 11)*: Global reservoir inventory recording dam names, coordinates, primary usage, and structural condition.

#### 3. Inputs and Outputs
* **HTTP Endpoint:** `GET /api/flood-proneness?lat={lat}&lon={lon}`
* **Inputs:**
  * `lat` (float, required): Latitude between `-90.0` and `90.0`.
  * `lon` (float, required): Longitude between `-180.0` and `180.0`.
* **Output Schema (JSON):**
  ```json
  {
    "lat": 22.57,
    "lon": 88.36,
    "resolved": true,
    "district": "Kolkata",
    "state": "West Bengal",
    "dfsi_score": 15.96,
    "proneness_label": "MODERATELY PRONE",
    "recommendation": "Monitor seasonal risk closely. Maintain drainage infrastructure and review evacuation plans annually.",
    "historical_event_count": 333,
    "flood_impact": {
      "total_fatalities": 262.0,
      "total_injuries": 79.0,
      "mean_flood_duration_days": 3.0
    },
    "nearby_dams_count": 0,
    "nearby_dams": []
  }
  ```
* **Frontend UI:** Single-page dashboard displaying location coordinates, an illuminated proneness badge, actionable disaster recommendations, impact statistics cards, and an interactive table of nearby dams sorted by distance.

#### 4. Full Technical Flow
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Frontend as Web Client (:5001)
    participant Flask as Flask API (app.py)
    participant Lookup as DistrictLookup Engine
    participant Dams as Dam Locator (Haversine)

    User->>Frontend: Enters Lat/Lon & clicks "Check Proneness"
    Frontend->>Flask: GET /api/flood-proneness?lat=...&lon=...
    Flask->>Lookup: resolve_district(lat, lon)
    Lookup->>Lookup: Shapely Point(lon, lat) against India_District.shp
    alt Point Outside India
        Lookup-->>Flask: resolved: false
        Flask-->>Frontend: 200 OK (Unresolved Location)
    else District Resolved
        Lookup-->>Flask: district, state
        Flask->>Lookup: get_dfsi(district, state)
        Lookup-->>Flask: DFSI score -> Classify (>=17 High, >=14 Moderate, <14 Low)
        Flask->>Lookup: get_flood_impact(district)
        Lookup-->>Flask: Fatalities, injuries, duration from District_FloodImpact.csv
        Flask->>Lookup: get_event_count(district, state)
        Lookup-->>Flask: Historical count from India_Flood_Inventory_v3.csv
        Flask->>Dams: find_nearby_dams(lat, lon, radius=50km)
        Dams->>Dams: Great-circle Haversine formula against dam catalog
        Dams-->>Flask: List of dams sorted by distance
        Flask-->>Frontend: Complete JSON payload
        Frontend-->>User: Renders score badge, metrics, and dam table
    end
```

---

### Feature 2: Historical Monsoon Rainfall Slicer (`project-rainfall-history`)

#### 1. What the Feature Does
`project-rainfall-history` provides offline historical precipitation analytics for any point in India by reading raw gridded binary observations from the India Meteorological Department (IMD).
1. Identifies the nearest 0.25° x 0.25° grid cell.
2. Extracts daily rainfall across the core Southwest Monsoon window (**June 1 through October 31**) across 7 consecutive years (**2018–2024**).
3. Computes yearly cumulative monsoon totals, the 7-year baseline average, and annual positive/negative deviations.
4. Detects corrupted or missing days (`-999.0` sentinel).

#### 2. Datasets Used
* **`rainfall/annual/2018.grd` through `2024.grd`** *(Dataset 13)*:
  * **Binary format:** IEEE float32, little-endian (`<f4`).
  * **Grid geometry:** Origin at `(6.5°N, 66.5°E)`, resolution `0.25°`, grid dimensions `129` (lat) x `135` (lon) = `17,415` cells per day.
  * **Temporal depth:** 365 daily rasters per file (366 for leap years 2020 and 2024).

#### 3. Inputs and Outputs
* **HTTP Endpoint:** `GET /api/rainfall-history?lat={lat}&lon={lon}`
* **Inputs:** Numeric `lat` and `lon`.
* **Output Schema (JSON):**
  ```json
  {
    "lat": 22.57,
    "lon": 88.36,
    "grid_cell": { "lat_idx": 64, "lon_idx": 87 },
    "monsoon_window": "6/1 - 10/31",
    "monsoon_totals_mm": {
      "2018": 957.8,
      "2019": 893.4,
      "2020": 1425.9,
      "2021": 1214.0,
      "2022": 759.1,
      "2023": 1297.2,
      "2024": 1278.8
    },
    "seven_year_average_mm": 1118.0,
    "deviation_from_average_mm": {
      "2018": -160.2,
      "2019": -224.6,
      "2020": 307.9,
      "2021": 96.0,
      "2022": -358.9,
      "2023": 179.2,
      "2024": 160.8
    },
    "warnings": []
  }
  ```
* **Frontend UI:** Dynamic bar chart illustrating year-by-year monsoon volumes, a horizontal dashed baseline showing the 7-year normal, and an annual anomaly breakdown table.

#### 4. Full Technical Flow
```mermaid
flowchart TD
    Start["Service Startup"] --> LoadGrids["Preload 7 Annual .grd Files\n(NumPy float32 reshaped to [days, 129, 135] ~170MB RAM)"]
    LoadGrids --> ServerReady["Flask Server Listening on :5002"]
    
    UserReq["User Enters Coordinates (lat, lon)"] --> Validate["Flask Validates Bounds [-90,90], [-180,180]"]
    Validate --> GridCalc["Calculate Grid Indices:\nlat_idx = round((lat - 6.5) / 0.25)\nlon_idx = round((lon - 66.5) / 0.25)"]
    GridCalc --> Clamp["Clamp Indices to [0,128] and [0,134]"]
    
    Clamp --> LoopYears["Iterate Years 2018 to 2024"]
    LoopYears --> Slice["Extract Day Indices (June 1 to Oct 31)\nDay 152-304 (non-leap) or 153-305 (leap)"]
    Slice --> Filter["Filter out Missing Values (val <= -998.0)"]
    Filter --> Sum["Sum Valid Values -> monsoon_totals_mm[year]"]
    
    Sum --> Stats["Compute 7-Year Mean and Annual Deviations"]
    Stats --> JSON["Serialize Response JSON"]
    JSON --> Render["Frontend Renders Bar Chart & Deviation Table"]
```

---

### Feature 3: Interactive Geospatial Flood Map Viewer (`project-map-viewer`)

#### 1. What the Feature Does
`project-map-viewer` provides a dedicated GIS map dashboard focused on West Bengal:
1. Renders high-performance interactive vector layers via Leaflet.js.
2. Allows multi-temporal examination of monthly historical flood extents (June through October across 2018–2025).
3. Features an independent **Flood History** layer detailing the cumulative frequency of recorded flood disasters per district from the India Flood Inventory.
4. Integrates OpenStreetMap Nominatim place geocoding and interactive coordinate pinning.

#### 2. Datasets Used
* **`wb_monthly_geojson/{year}/wb_flood_{year}_{month}.geojson`** *(Dataset 20)*: Precompiled monthly GeoJSON FeatureCollections containing district boundaries and flood indicators (`flood: 1` vs `0`).
* **`boundaries/west_bengal_districts.shp`** *(Dataset 2)*: West Bengal district polygons.
* **`proneness/India_Flood_Inventory_v3.csv`** *(Dataset 8)*: Input for the build-time compiler script `scripts/convert_ifi_to_geojson.py`.
* **`data/flood_history.geojson`**: Canonical output generated by `convert_ifi_to_geojson.py`, joining district geometries with aggregate event counts.

#### 3. Inputs and Outputs
* **HTTP Endpoints:**
  * `GET /api/map-config`: Returns valid year/month ranges, month names, and default map bounding coordinates.
  * `GET /api/wb-geojson/<int:year>/<int:month>`: Serves the monthly flood status GeoJSON.
  * `GET /api/flood-history`: Serves the cumulative historical flood frequency GeoJSON.
* **Frontend UI:** Full-screen Leaflet map with OpenStreetMap basemap, dynamic time controls (year slider and month selector), layer toggle switches (Monthly Flood vs. Cumulative History), search bar with auto-zoom, and a pinned coordinate display.

#### 4. Full Technical Flow
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Browser as Leaflet Client (:5003)
    participant Flask as Flask API (app.py)
    participant GeoJSON as GeoJSON Storage

    Browser->>Flask: GET /api/map-config
    Flask-->>Browser: {years: [2018-2025], months: [6-10], center: [23.5, 87.5], zoom: 7}
    Browser->>Flask: GET /api/wb-geojson/2021/8
    Flask->>GeoJSON: Read wb_monthly_geojson/2021/wb_flood_2021_08.geojson
    GeoJSON-->>Flask: FeatureCollection
    Flask-->>Browser: 200 OK (GeoJSON)
    Browser->>Browser: Apply Style: Red (flood=1), Green (flood=0)

    User->>Browser: Toggles "Flood History" Layer
    Browser->>Flask: GET /api/flood-history
    Flask->>GeoJSON: Read data/flood_history.geojson
    GeoJSON-->>Flask: FeatureCollection
    Flask-->>Browser: 200 OK (GeoJSON)
    Browser->>Browser: Apply Choropleth: Orange Intensity proportional to event count

    User->>Browser: Types "Siliguri" in Search Bar
    Browser->>Browser: Query Nominatim Geocoding API
    Browser->>Browser: Pan & Zoom Map, Place Target Marker
```

---

### Feature 4: West Bengal District Flood Risk Engine (`project-wb-risk-model`)

#### 1. What the Feature Does
`project-wb-risk-model` is an advanced dual-engine flood risk intelligence service tailored specifically for the 20 districts of West Bengal:
1. **Explainable 0–100 Heuristic Risk Index:** A multi-criteria score composed of Terrain, Hydrological, Atmospheric, and optional Sentinel-1 Satellite flood detection.
2. **Machine Learning Classifier:** A trained `RandomForestClassifier` (300 estimators) predicting flood probability from an 11-feature environmental vector, fully explained using SHAP (Shapley Additive exPlanations) grouped into intuitive buckets.
3. **Chronological District Probability Engine:** A dedicated endpoint (`/api/flood-probability`) that dynamically trains a temporal model strictly on past years (e.g. 2018–2020 to predict 2021) to evaluate monthly flood risks without lookahead bias.

#### 2. Datasets Used
* **`boundaries/west_bengal_districts.shp`** *(Dataset 2)*: Polygon boundaries and centroids.
* **`terrain/merged/east_india_dem.tif`** *(Dataset 16)*: East India 30-meter DEM raster.
* **`proneness/DFSI.csv`** *(Dataset 6)*: Static district proneness priors.
* **`soil_erosivity/Pluvial_Flood_Dataset.xlsx`** *(Dataset 17)*: Soil clay susceptibility index.
* **`soil_erosivity/R-factor Distribution.xlsx`** *(Dataset 18)*: District rainfall erosivity (R-factor).
* **`rainfall/annual/*.grd` & `rainfall/daily_2025/*.grd`** *(Datasets 13 & 14)*: IMD daily rainfall rasters for lags (t-1, t-3, t-7) and cumulative sums (3d, 7d, 14d).
* **`flood_extent/WB_flood_{year}.tif`** *(Dataset 15)*: Sentinel-1 SAR flood masks (2018–2025).
* **`data/generated/wb_flood_labels_2018_2024_enriched.csv`** *(Dataset 25)*: ML training ground truth derived by overlaying Sentinel-1 masks with peak monsoon rainfall months.
* **OpenWeatherMap API**: Live atmospheric surface pressure (with automatic fallback).

#### 3. Inputs and Outputs
* **HTTP Endpoints:**
  * `GET /api/flood-risk?lat={lat}&lon={lon}&date={YYYY-MM-DD}`
  * `GET /api/flood-probability-options`
  * `GET /api/flood-probability?district={district}&year={year}`
* **Output Schema (Main Risk Endpoint):**
  ```json
  {
    "lat": 22.57, "lon": 88.36, "district": "Kolkata", "resolved": true,
    "scoring_date": "2024-08-15", "scoring_date_is_proxy": false,
    "risk_score": 62.4, "risk_label": "MODERATE",
    "contributing_factors": {
      "terrain": { "score": 24.1, "max": 30 },
      "hydrological": { "score": 21.3, "max": 35 },
      "atmospheric": { "score": 7.0, "max": 15 },
      "satellite": { "score": 10.0, "max": 20 }
    },
    "wb_model": {
      "flood_predicted": true,
      "flood_probability": 0.5833,
      "shap_contributions": {
        "hydrological_pct": 52.1,
        "terrain_pct": 28.4,
        "context_pct": 19.5
      }
    },
    "raw_inputs": { "elevation_m": 8.0, "dfsi_score": 15.96, "rain_sum_7d_mm": 128.4 }
  }
  ```

#### 4. Full Technical Flow
```mermaid
flowchart TD
    Req["GET /api/flood-risk (lat, lon, date)"] --> Poly["Point-in-Polygon Check\nwest_bengal_districts.shp"]
    Poly -->|Outside WB| PanIndiaRedirect["resolved: false\nPrompt to use Pan-India Model"]
    Poly -->|Inside WB| EnvSampling["Sample Environmental Features"]
    
    subgraph FeaturePipeline ["Parallel Feature Extraction"]
        EnvSampling --> DEM["Sample Elevation (east_india_dem.tif)"]
        EnvSampling --> DFSI["Lookup DFSI Score (DFSI.csv)"]
        EnvSampling --> Soil["Lookup Clay % & R-Factor"]
        EnvSampling --> Rain["Extract IMD Rainfall:\nLags (t1,t3,t7) & Sums (3d,7d,14d)"]
        EnvSampling --> Sat["Check Sentinel-1 Flood Mask at Point"]
        EnvSampling --> OWM["Query Surface Pressure (OWM API / Fallback)"]
    end
    
    FeaturePipeline --> Heuristic["Compute Heuristic Score (0-100)\nTerrain + Hydro + Atm + Satellite"]
    
    FeaturePipeline --> MLVector["Construct 11-Feature Vector:\n[district_enc, year, month, elevation, dfsi,\nrain_lag_t1, t3, t7, sum_3d, 7d, 14d]"]
    MLVector --> RFModel["RandomForestClassifier (300 Trees)"]
    RFModel --> RFInference["Compute Probability & Class (flood_predicted)"]
    RFModel --> SHAP["SHAP TreeExplainer\nGroup into Terrain, Hydro, Context %"]
    
    Heuristic & RFInference & SHAP --> Combine["Assemble Unified Response JSON"]
    Combine --> UI["Frontend Displays Risk Meter, Factor Bars, & SHAP Distribution"]
```

---

### Feature 5: National Pan-India Flood Susceptibility Regressor (`project-panindia-risk-model`)

#### 1. What the Feature Does
`project-panindia-risk-model` delivers flood susceptibility scoring across **all 641 districts of India**:
1. **National 3-Factor Heuristic Index (0–100):** Combines terrain vulnerability (inverse elevation and soil clay content), hydrological saturation (7-day rainfall), and atmospheric pressure depression.
2. **Auxiliary Pan-India ML Model:** An `XGBRegressor` (400 trees) trained on the 20-feature Kaggle Playground Series (S4E5) tabular dataset.
3. **Transparent Live Proxy Layer:** Because Kaggle features contain abstract indicators (e.g. `PoliticalFactors`, `WetlandLoss`), live coordinate inference constructs an honest proxy feature row:
   * `MonsoonIntensity` $\leftarrow$ recent rainfall (capped at 300 mm).
   * `TopographyDrainage` $\leftarrow$ inverse elevation (500 m cutoff).
   * `IneffectiveDisasterPreparedness` $\leftarrow$ district DFSI score.
   * *Remaining 17 features default to training-set means with `feature_approximation: true`.*
4. **SHAP Feature Attribution:** Computes exact Shapley values grouped into Environmental/Climate, Infrastructure/Water Management, and Human/Policy buckets.

#### 2. Datasets Used
* **`boundaries/India_District.shp`** *(Dataset 1)*: National district boundaries.
* **`proneness/DFSI.csv`** *(Dataset 6)*: National DFSI scores.
* **`terrain/merged/east_india_dem.tif`** *(Dataset 16)*: Primary DEM with automatic fallback to Open-Elevation API for points across Western, Southern, and Northern India.
* **`soil_erosivity/Pluvial_Flood_Dataset.xlsx`** *(Dataset 17)*: National susceptibility mappings.
* **`rainfall/annual/*.grd` & `daily_2025/*.grd`** *(Datasets 13 & 14)*: National daily IMD rainfall grids.
* **`ml-training/train.csv`** *(Dataset 21)*: Kaggle S4E5 training dataset (20 tabular features + `FloodProbability`).

#### 3. Inputs and Outputs
* **HTTP Endpoint:** `GET /api/flood-risk?lat={lat}&lon={lon}&date={YYYY-MM-DD}`
* **Output Schema (JSON):**
  ```json
  {
    "lat": 19.07, "lon": 72.87, "district": "Mumbai Suburban", "state": "Maharashtra",
    "resolved": true, "risk_score": 58.7, "risk_label": "MODERATE",
    "contributing_factors": {
      "terrain": { "score": 28.2, "max": 40 },
      "hydrological": { "score": 22.5, "max": 40 },
      "atmospheric": { "score": 8.0, "max": 20 }
    },
    "pan_india_model": {
      "flood_probability": 0.438,
      "feature_approximation": true,
      "proxy_features_used": ["MonsoonIntensity", "TopographyDrainage", "IneffectiveDisasterPreparedness"],
      "shap_contributions": {
        "environmental_climate_pct": 46.2,
        "infrastructure_management_pct": 31.5,
        "human_policy_pct": 22.3
      }
    },
    "warnings": []
  }
  ```

#### 4. Full Technical Flow
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Frontend (:5005)
    participant Flask as Flask API (app.py)
    participant Geo as Spatial Lookup
    participant XGB as XGBRegressor & SHAP

    User->>Client: Enters Coordinates (e.g. Mumbai, Kerala, Assam)
    Client->>Flask: GET /api/flood-risk?lat=...&lon=...
    Flask->>Geo: Resolve district via India_District.shp
    Geo-->>Flask: District, State
    
    par Environmental Feature Extraction
        Flask->>Flask: Elevation (east_india_dem.tif OR Open-Elevation API)
        Flask->>Flask: DFSI score (DFSI.csv)
        Flask->>Flask: IMD 7-day cumulative rainfall & lags
        Flask->>Flask: Atmospheric surface pressure (OWM API)
    end
    
    Flask->>Flask: Compute 3-Factor Heuristic Score (Terrain 40, Hydro 40, Atm 20)
    
    Flask->>XGB: Build Proxy Vector (3 dynamic proxies + 17 training means)
    XGB->>XGB: Run XGBRegressor.predict() -> FloodProbability
    XGB->>XGB: SHAP TreeExplainer -> Group absolute contributions into 3 buckets
    XGB-->>Flask: Probability, SHAP %, approximation metadata
    
    Flask-->>Client: Complete Risk JSON payload
    Client-->>User: Renders National Risk Badge, Heuristic Bars, & SHAP Breakdown
```

---

### Feature 6: Computer Vision Flood Water Image Segmentation (`project-image-segmentation`)

#### 1. What the Feature Does
`project-image-segmentation` is an independent computer vision service designed for disaster response, drone surveys, and satellite aerial inspection:
1. Accepts raster image uploads (drone orthomosaics, satellite images, handheld photographs).
2. Performs multi-band color space segmentation in OpenCV HSV space to detect water bodies under varying environmental conditions:
   * **Clear / Cyan-Blue Water** (open rivers, lakes, blue flood pools).
   * **Turbid / Muddy Water** (silt-laden monsoon runoff, brown overland surge).
   * **Dark / Shadowed Water** (urban canyon shadows, tree canopy overcast).
3. Applies morphological filters (opening and closing) to eliminate sensor noise and seal interior voids.
4. Calculates surface flood coverage as a percentage of total image pixels and classifies risk into `MINIMAL`, `LOW`, `MODERATE`, or `HIGH`.
5. Draws high-visibility cyan contour overlays over detected water regions and returns the annotated image as a base64-encoded PNG.

#### 2. Datasets Used
* **Live Ingestion:** User-uploaded image (`.jpg`, `.jpeg`, `.png`, `.tif`, `.tiff`) up to 10 MB.
* **`flood_extent/WB_flood_{year}.tif`** *(Dataset 15)*: Validation rasters (2022–2024) used by `scripts/validate_segmentation.py` for synthetic mask self-consistency checks.

#### 3. Inputs and Outputs
* **HTTP Endpoint:** `POST /api/image-process` (`multipart/form-data`)
* **Inputs:** Form field `image` containing image binary stream.
* **Output Schema (JSON):**
  ```json
  {
    "flood_extent_pct": 34.2,
    "risk_rating": "HIGH",
    "water_pixels": 145203,
    "total_pixels": 424260,
    "contour_count": 7,
    "overlay_image_base64": "iVBORw0KGgoAAAANSUhEUgAAA..."
  }
  ```
* **Frontend UI:** Drag-and-drop file upload zone, instant image preview, side-by-side or overlaid comparative viewer, quantitative pixel coverage statistics, and severity badge.

#### 4. Full Technical Flow
```mermaid
flowchart TD
    Upload["User Uploads Image (JPG/PNG/TIFF)"] --> ValidateReq["Check multipart field 'image' & Size <= 10MB"]
    ValidateReq --> Decode["OpenCV imdecode(bytes, IMREAD_COLOR) -> BGR Image"]
    Decode --> BGR2HSV["Color Space Conversion: cvtColor(BGR, COLOR_BGR2HSV)"]
    
    subgraph Thresholding ["Tri-Band HSV Range Segmentation"]
        BGR2HSV --> Clear["Mask 1: Clear Water\nH: [95,125], S: [60,255], V: [60,255]"]
        BGR2HSV --> Turbid["Mask 2: Turbid/Muddy Water\nH: [75,90], S: [30,200], V: [40,200]"]
        BGR2HSV --> Dark["Mask 3: Dark/Shadowed Water\nH: [0,179], S: [0,60], V: [0,50]"]
    end
    
    Clear & Turbid & Dark --> BitwiseOr["Bitwise OR: Combined Binary Mask"]
    BitwiseOr --> MorphOpen["Morphological Open (5x5 Elliptical Kernel)\nEliminate isolated pixel noise"]
    MorphOpen --> MorphClose["Morphological Close (5x5 Elliptical Kernel)\nSeal interior pinholes and connect fragments"]
    
    MorphClose --> Contours["cv2.findContours(RETR_EXTERNAL, CHAIN_APPROX_SIMPLE)"]
    MorphClose --> PixelCount["Count Non-Zero Water Pixels & Total Image Pixels"]
    PixelCount --> ExtentCalc["flood_extent_pct = (water_pixels / total_pixels) * 100"]
    
    ExtentCalc --> Rating["Classify Rating:\n>=30% HIGH | >=15% MODERATE | >=5% LOW | <5% MINIMAL"]
    
    Contours --> Draw["Draw Contours on Copy of Original Image (Cyan BGR: 255,255,0)"]
    Draw --> Encode["imencode('.png') -> base64 string"]
    
    Rating & Encode & ExtentCalc --> Response["Serialize Output JSON"]
    Response --> Display["Frontend Displays Overlay Image & Extent Metrics"]
```

---

### Feature 7: Long-Term Climate Trend Risk Projector (`project-future-projection`)

#### 1. What the Feature Does
`project-future-projection` models near-future flood risks (**1, 2, or 3 years ahead** from baseline 2024: 2025, 2026, 2027) under localized precipitation trends:
1. Calculates a historical 7-year linear trend slope ($\text{mm}/\text{year}$) from IMD gridded monsoon observations (2018–2024) for each West Bengal district.
2. Formulates a future rainfall trend multiplier:
   $$\text{Trend Ratio} = \frac{\text{Baseline Rainfall} + (\text{Slope} \times \text{Years Ahead})}{\text{Baseline Rainfall}}$$
   *(Clamped strictly between $0.5$ and $2.5$ to prevent divergence).*
3. Multiplies current dynamic rainfall features (7-day sum, 3-day lag, etc.) by this trend ratio to construct the **Projected Environmental State**, while keeping physical invariants (elevation, soil clay, R-factor, DFSI) identical.
4. Executes the trained West Bengal RandomForest model on both Current and Projected feature vectors.
5. Returns a direct side-by-side comparative risk diagnosis demonstrating how climate precipitation trajectories alter local vulnerability.

#### 2. Datasets Used
* **`boundaries/west_bengal_districts.shp`** *(Dataset 2)*: District boundary resolution.
* **`rainfall/annual/*.grd`** *(Dataset 13)*: 2018–2024 IMD grids used by `scripts/compute_baselines.py` to establish district rainfall trend baselines.
* **`data/wb_rainfall_baselines.json`**: Precalculated district regression tables (`slope_mm_per_year`, `intercept`, `r_squared`, `baseline_annual_rainfall_mm`).
* **`terrain/merged/east_india_dem.tif`** *(Dataset 16)*: DEM elevation.
* **`proneness/DFSI.csv`** *(Dataset 6)*: Static DFSI scores.
* **`soil_erosivity/Pluvial_Flood_Dataset.xlsx` & `R-factor Distribution.xlsx`** *(Datasets 17 & 18)*: Soil characteristics.
* **`models/model_wb_districts_v2.pkl` & `label_encoders_wb.pkl`**: Pre-trained Random Forest model and district encoders imported from `project-wb-risk-model`.

#### 3. Inputs and Outputs
* **HTTP Endpoint:** `GET /api/future-risk?lat={lat}&lon={lon}&years_ahead={1|2|3}`
* **Inputs:**
  * `lat`, `lon` (float, required): Point inside West Bengal.
  * `years_ahead` (int, required): `1`, `2`, or `3` years into the future.
* **Output Schema (JSON):**
  ```json
  {
    "lat": 25.0, "lon": 88.1333, "resolved": true, "district": "Malda",
    "years_ahead": 2, "baseline_year": 2024, "target_year": 2026,
    "trend": {
      "slope_mm_per_year": 18.4,
      "r_squared": 0.51,
      "trend_ratio_applied": 1.09,
      "trend_ratio_was_clamped": false
    },
    "current": {
      "risk_score": 68.2, "risk_label": "MODERATE",
      "rain_sum_7d": 142.3,
      "wb_model": { "flood_probability": 0.41, "flood_predicted": false }
    },
    "projected": {
      "risk_score": 74.5, "risk_label": "HIGH",
      "rain_sum_7d": 155.1,
      "wb_model": { "flood_probability": 0.52, "flood_predicted": true }
    },
    "note": "Only rainfall is trend-projected; physical terrain and soil properties remain constant.",
    "warnings": []
  }
  ```
* **Frontend UI:** Dual-card comparative interface presenting side-by-side gauges for Current vs. Projected Risk, climate trend trajectory metrics (slope in mm/yr, $R^2$), and SHAP-based feature importance deltas.

#### 4. Full Technical Flow
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Client (:5007)
    participant Flask as Flask Server (app.py)
    participant Base as Baselines Cache (JSON)
    participant Engine as Projection Engine
    participant RF as Shared RandomForest Model

    User->>Client: Enters Coordinates & Selects Years Ahead (1, 2, or 3)
    Client->>Flask: GET /api/future-risk?lat=...&lon=...&years_ahead=2
    Flask->>Engine: compute_future_projection(lat, lon, years_ahead=2)
    Engine->>Engine: Resolve district (west_bengal_districts.shp)
    Engine->>Base: Retrieve District Baseline (Malda: slope=+18.4, baseline=1200mm)
    Base-->>Engine: Slope, R², Baseline mm
    
    Engine->>Engine: Calculate Trend Ratio: (1200 + 18.4*2) / 1200 = 1.0307
    Engine->>Engine: Clamp Ratio to [0.5, 2.5] -> 1.0307
    
    par Extract Baseline Inputs
        Engine->>Engine: Static: Elevation, DFSI, Clay %, R-Factor
        Engine->>Engine: Dynamic: Live Pressure, Current IMD Rainfall Lags & Sums
    end
    
    Engine->>Engine: Current Vector = [Static features, Current rainfall features]
    Engine->>Engine: Projected Vector = [Static features, Current rainfall features * Trend Ratio]
    
    Engine->>RF: Predict Current Vector
    RF-->>Engine: Current Probability & Heuristic Score
    Engine->>RF: Predict Projected Vector
    RF-->>Engine: Projected Probability & Heuristic Score
    
    Engine-->>Flask: Side-by-side Comparative Diagnosis
    Flask-->>Client: Complete JSON Payload
    Client-->>User: Visualizes Risk Escalation / Reduction Comparison
```

---

## Data Lake Dependencies Across All 7 Features

The table below illustrates which files in [`data-lake/`](file:///c:/Users/sanja/Desktop/vscode/flood-prediction-workspace/data-lake) power each feature:

| Dataset / Asset Name | Path in `data-lake/` | F1: DFSI Proneness | F2: Rain History | F3: Map Viewer | F4: WB Risk | F5: Pan-India | F6: Segmentation | F7: Projection |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **India District Shapefile** | `boundaries/India_District.shp` | **Runtime** | | | | **Runtime** | | |
| **WB District Shapefile** | `boundaries/west_bengal_districts.shp` | | | **Build** | **Runtime** | | | **Runtime** |
| **DFSI Scores CSV** | `proneness/DFSI.csv` | **Runtime** | | | **Runtime** | **Runtime** | | **Runtime** |
| **District Impact CSV** | `proneness/District_FloodImpact.csv` | **Runtime** | | | | | | |
| **India Flood Inventory v3** | `proneness/India_Flood_Inventory_v3.csv` | **Runtime** | | **Build** | | | | |
| **Dams & Reservoirs Catalog** | `proneness/dams and reservoirs (1).csv` | **Runtime** | | | | | | |
| **Annual Rainfall Grids** | `rainfall/annual/{year}.grd` | | **Runtime** | | **Runtime** | **Runtime** | | **Build** |
| **Daily 2025 Rainfall Grids** | `rainfall/daily_2025/*.grd` | | | | **Runtime** | **Runtime** | | |
| **East India DEM Raster** | `terrain/merged/east_india_dem.tif` | | | | **Runtime** | **Runtime** | | **Runtime** |
| **Soil Clay Susceptibility** | `soil_erosivity/Pluvial_Flood_Dataset.xlsx`| | | | **Runtime** | **Runtime** | | **Runtime** |
| **Rainfall Erosivity (R-Factor)**| `soil_erosivity/R-factor Distribution.xlsx`| | | | **Runtime** | | | **Runtime** |
| **Sentinel-1 Flood Rasters** | `flood_extent/WB_flood_{year}.tif` | | | | **Train/Run** | | **Validate** | |
| **Precompiled Monthly GeoJSON** | `wb_monthly_geojson/{year}/*.geojson` | | | **Runtime** | | | | |
| **Kaggle S4E5 ML Dataset** | `ml-training/train.csv` | | | | | **Train** | | |
| **Enriched WB Labels** | `ml-training/wb_flood_labels_*.csv` | | | | **Train** | | | **Model** |

---

## Health Check and Verification Commands

You can verify that all 7 micro-services are operating and responsive by sending requests to their `/api/health` endpoints:

```powershell
# Feature 1: DFSI Proneness
curl http://localhost:5001/api/health

# Feature 2: Rainfall History
curl http://localhost:5002/api/health

# Feature 3: Map Viewer
curl http://localhost:5003/api/health

# Feature 4: West Bengal Risk Model
curl http://localhost:5004/api/health

# Feature 5: Pan-India Risk Model
curl http://localhost:5005/api/health

# Feature 6: Flood Image Segmentation
curl http://localhost:5006/api/health

# Feature 7: Future Climate Projection
curl http://localhost:5007/api/future-risk?lat=25.0&lon=88.13&years_ahead=1
```
