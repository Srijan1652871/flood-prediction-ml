# FloodWatch India — Technical Workflow & Architecture Analysis

This report maps the user-facing features (from the Presentation Guide) directly to the backend architecture, datasets, Python training scripts, and Machine Learning models that power them. 

---

## 3. Machine Learning Flood Risk Inference

**User Input:** The user clicks "Check Flood Risk" after pinning a location. They can select between "Current Risk" and "Future Mode" (1-3 years ahead).

**Technical Flow:**
1. The React frontend sends a GET request to `GET /api/flood-risk?lat={lat}&lon={lon}&mode={mode}&years_ahead={years}`.
2. The Flask backend (`backend/routes/risk.py`) receives the coordinates and mode.
3. The system checks which state the coordinates fall into using `backend/utils/district_lookup.py` (which parses `India_District.shp`).

**Model Execution (West Bengal Locations):**
If the location is in West Bengal, the system uses a trained Machine Learning model to generate a specific flood probability.
* **Model Type:** Random Forest Classifier (Binary: Flood / No Flood)
* **Model Name:** West Bengal District Temporal Classifier (`model_wb_districts_v2.pkl`)
* **Training Script:** `scripts/train_wb_model.py`
* **Training Dataset:** 
  * `data/risk_algorithm/wb_flood_labels_2018_2024.csv` (Ground truth labels)
  * `data/risk_algorithm/rainfall/annual/` (IMD 0.25° Gridded Rainfall Data)
* **Features Used (11):** `district_enc`, `year`, `month`, `elevation`, `dfsi_score`, `rain_lag_t1`, `rain_lag_t3`, `rain_lag_t7`, `rain_sum_3d`, `rain_sum_7d`, `rain_sum_14d`.
* **Explainability:** Generates `SHAP` values to quantify each feature's contribution.

**Model Execution (Non-WB Locations):**
For locations outside West Bengal, the system falls back to a generalized Pan-India XGBoost regression model (`model_regression_v1.pkl`), which also utilizes `SHAP` for explainability.

**Future Mode (Scope 2):**
If `mode=future` is selected, instead of using current rainfall, the system calculates a projection using the `wb_rainfall_baselines.json` which contains linear trend slopes derived from historical IMD data to forecast the rainfall `N` years into the future.

---

## 4. Contributing Factor Breakdown (Explainable AI)

**User Input:** Automatically triggered during the Risk Inference API call.

**Technical Flow:**
This is an Explainable AI (XAI) breakdown generated in `backend/risk_algorithm.py`. It integrates both the ML model's SHAP values and static heuristic components to create a user-friendly 100-point scale:

* **Terrain Proneness (Max 30/40 points):** 
  * *Data:* Uses the local offline Digital Elevation Model (`east_india_dem.tif`) for elevation. Uses offline fallback for clay percentage. 
* **Hydrological Load (Max 35/40 points):** 
  * *Data:* Analyzes antecedent rainfall (up to 14 days of lag) sourced purely from the offline IMD datasets. If in Future mode, it uses projected baselines.
* **Atmospheric Trigger (Max 15/20 points):** 
  * *Data:* Uses `OpenWeatherMap API` for current surface pressure as an active cyclone/depression indicator.
* **Satellite Flood Extent (Max 20 points, WB only):**
  * *Data:* Queries offline GeoTIFF satellite data (`WB_flood_2025.tif`) downloaded from Copernicus GFM. Checks if the pinned coordinate overlaps with known historical flood water pixels.

---

## 5. Long-Term Vulnerability (DFSI)

**User Input:** Handled automatically in the `GET /api/flood-proneness` or `/api/flood-risk` endpoints.

**Technical Flow:**
This is a static data lookup mechanism, not a live predictive model.
* **Script:** `backend/utils/district_lookup.py`
* **Dataset:** `data/proneness_algorithm/DFSI.csv`
* **Logic:** The backend cross-references the pinned `lat/lon` against the `India_District.shp` shapefile using `geopandas` to find the district name. It then looks up that district's pre-calculated District Flood Susceptibility Index (DFSI) from the CSV.
* **Thresholds:** A score $\ge$ 17.0 is classified as "HIGHLY PRONE", $\ge$ 14.0 is "MODERATELY PRONE", and $<$ 14.0 is "LOW PRONE".

---

## 7. Historical Rainfall Chart

**User Input:** User scrolls to the chart; data is fetched via `GET /api/rainfall-history?lat={lat}&lon={lon}`.

**Technical Flow:**
* **Script:** `backend/utils/rainfall_lookup.py`
* **Dataset:** The system queries local `.grd` files from the India Meteorological Department (IMD) stored in `data/risk_algorithm/rainfall/annual/`.
* **Logic:** The `imdlib` library is used to read the multi-dimensional `xarray` dataset. It interpolates the exact `lat/lon` within the 0.25° grid and sums the daily rainfall for the monsoon months (June-October) for each year from 2018 to 2024.

---

## 8. Satellite Image Water Segmentation

**User Input:** User drags and drops an image file into the UI. React sends a `POST /api/image-process` request containing the `multipart/form-data` image file.

**Technical Flow:**
* **Script:** `backend/routes/image_process.py`
* **Model/Algorithm:** This feature does *not* use a trained Neural Network (like U-Net or Mask R-CNN). Instead, it uses a highly efficient, deterministic **Computer Vision heuristic** powered by `OpenCV (cv2)`.
* **Logic:**
  1. The image is converted from BGR color space to HSV (Hue, Saturation, Value).
  2. A specific color threshold (mask) is applied to isolate pixels that fall into the optical spectrum of muddy/turbid flood water.
  3. `cv2.findContours` is used to draw polygons around the detected water masses.
  4. The ratio of water pixels to total image pixels is calculated to determine the "Flood Extent %".

---

## 9. Temporal & Layer Controls

**User Input:** User selects "2024" and "September" from the UI dropdowns.

**Technical Flow:**
* **Dataset:** `data/map_data/wb_monthly/{year}/`
* **Logic:** The React frontend makes a request to `GET /api/wb-geojson/2024/9`. The backend simply serves the static, pre-compiled GeoJSON file for that specific month, which Leaflet renders as an overlay on the map. This avoids running heavy database queries or on-the-fly spatial joins.

---

### Unused Prototype Models
During the development phase, two other ML models were trained but are currently superseded by the specialized `wb_model` and the Explainable Rule-Based engine for production inference:
1. **India Binary Flood Classifier** (`model_classifier_india_v1.pkl`): A Random Forest trained on 8,000 generic data points. Abandoned due to poor validation metrics (Accuracy: 0.50).
2. **Flood Probability Regressor** (`model_regression_v1.pkl`): An XGBoost model trained on 894,000 rows predicting flood probability based on 20 socio-political and environmental factors. Achieved high accuracy ($R^2$ = 0.84), but the live production system favors the transparent, API-driven heuristic model (`compute_risk_score`) to avoid "black box" predictions for disaster management scenarios.
