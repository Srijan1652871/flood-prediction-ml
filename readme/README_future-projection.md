# project-future-projection

Standalone service wrapping the `project-wb-risk-model`'s pre-trained model with a rainfall-trend scaling layer. It projects flood risks for a baseline year (2024) + 1, 2, or 3 years ahead. This represents genuinely future years based on localized climatic trends.

## Feature Overview

**What it is:** A future-looking flood risk predictor that estimates how flood probabilities might change in the near future (1-3 years) for any given location in West Bengal. 

**What it does:** Rather than attempting to magically predict future daily weather, this feature calculates a historical linear trend in monsoon rainfall (2018-2024) for the requested district. It then takes the *current* rainfall metrics for that location and scales them up or down by the projected trend ratio. Finally, it evaluates both the current and projected data through the same predictive model to show the user a direct side-by-side comparison of current vs. future risk.

## Full Technical Workflow

1. **User Input:** The user provides a `lat` (latitude), `lon` (longitude), and `years_ahead` (1, 2, or 3) via the web UI or API.
2. **Location Resolution:** 
   - The coordinates are mapped to a specific district using the **West Bengal district boundaries** (`data-lake/boundaries/west_bengal_districts.shp` - Dataset 2).
3. **Data Gathering:** 
   - **Trend Baseline:** The system retrieves the precomputed rainfall trend for that district (calculated via `scripts/compute_baselines.py` using **IMD annual rainfall grids** 2018-2024 - Dataset 13).
   - **Static & Environmental Features:** Extracts elevation from the **East India DEM** (`data-lake/terrain/merged/east_india_dem.tif` - Dataset 16), long-term proneness from **DFSI district scores** (`data-lake/proneness/DFSI.csv` - Dataset 6), clay percentage proxy from the **Pluvial flood workbook** using the `SUSCEP` column (`data-lake/soil_erosivity/Pluvial_Flood_Dataset.xlsx` - Dataset 17), and R-Factor from the **R-factor distribution workbook** (`data-lake/soil_erosivity/R-factor Distribution.xlsx` - Dataset 18).
   - **Dynamic Features:** Fetches live atmospheric pressure from OpenWeatherMap and current rainfall logs (lag and sums) from **IMD rainfall grids** (Datasets 13 & 14).
4. **Trend Application (The Logic):**
   - A trend ratio is calculated: `(Projected Annual Rainfall / Baseline Annual Rainfall)`. 
   - To prevent runaway values from short 7-point fits, the ratio is strictly clamped between `0.5` and `2.5`.
   - The *current* rainfall features (e.g., 7-day sum, 3-day lag) are multiplied by this ratio to create the *projected* rainfall features.
   - *Note:* Non-rainfall inputs (elevation, soil, atmospheric pressure) remain identical. The system does not attempt to project atmospheric pressure years in advance.
5. **Prediction & Output:**
   - Both sets of features (Current and Projected) are passed through the heuristic scoring system and the Machine Learning model.
   - The user receives a JSON payload containing side-by-side risk scores, labels (LOW, MODERATE, HIGH), and SHAP-explained model probabilities, revealing exactly how the changing climate trend affects their local risk.

## Model and Training Datasets

**Model Used:** 
This project does *not* train its own model. It utilizes a direct copy of the Random Forest Regressor (`model_wb_districts_v2.pkl`) trained by the `project-wb-risk-model` service. 

**Datasets Used for Training (from `data-lake/`):**
The underlying model was trained on historical data spanning 2018-2024, combining multiple datasets from the catalog:
- **Enriched West Bengal flood labels** (`data-lake/ml-training/wb_flood_labels_2018_2024_enriched.csv` - Dataset 25): The primary training dataset containing district-month labels with flood flags, derived originally from **West Bengal flood-extent masks** (Dataset 15).
- **IMD annual rainfall grids** (`data-lake/rainfall/annual/*.grd` - Dataset 13): Provided the historical rainfall sums and lags.
- **DFSI district scores** (`data-lake/proneness/DFSI.csv` - Dataset 6): Provided static flood-proneness priors.
- **East India DEM** (`data-lake/terrain/merged/east_india_dem.tif` - Dataset 16): Provided elevation baselines for training points.

*Disclaimer: Setting the `year` feature to 2026/2027/2028 does NOT make the tree-based model inherently reason about the future—the model cannot extrapolate on a raw integer feature beyond its training range (2018-2024). The projection is driven entirely by the mathematically scaled rainfall features.*

---

## Setup and run order

1. `cp .env.example .env`, set `DATA_LAKE_PATH` and `OWM_API_KEY`.
2. `pip install -r requirements.txt`
3. **Copy the trained model** (this project never trains its own):
   ```bash
   cp ../project-wb-risk-model/models/model_wb_districts_v2.pkl models/
   cp ../project-wb-risk-model/models/label_encoders_wb.pkl models/
   ```
4. `python scripts/compute_baselines.py` — fits and saves the per-district trend
5. `python backend/app.py`, open `http://localhost:5007`

## API contract

`GET /api/future-risk?lat={lat}&lon={lon}&years_ahead={1|2|3}`

```json
{
  "lat": 25.0, "lon": 88.1333, "resolved": true,
  "district": "Malda",
  "years_ahead": 2, "baseline_year": 2024, "target_year": 2026,
  "current_date_used": "2024-09-15", "current_date_is_proxy": true,
  "trend": {"slope_mm_per_year": 18.4, "r_squared": 0.51, "trend_ratio_applied": 1.09, "trend_ratio_was_clamped": false},
  "current": {"risk_score": 68.2, "risk_label": "MODERATE", "wb_model": {"flood_probability": 0.41, "...": "..."}, "rain_sum_7d": 142.3},
  "projected": {"risk_score": 74.5, "risk_label": "HIGH", "wb_model": {"flood_probability": 0.52, "...": "..."}, "rain_sum_7d": 155.1},
  "note": "Only rainfall is trend-projected...",
  "raw_inputs": {"...": "..."},
  "warnings": []
}
```

## Status

- [x] Model + encoders copied from project-wb-risk-model, `/api/health` confirms load
- [x] `compute_baselines.py` run, weak-fit districts (r² < 0.1) noted
- [x] Projected score for a known trending-wetter district shows a sensible increase
- [x] **READY**
