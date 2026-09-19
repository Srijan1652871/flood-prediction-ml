# FloodWatch India — Implementation Guide: Fixing the 5 Flagged Issues

**Ground rule for every step below:** nothing here removes, renames, or breaks any of the 9 existing features. Every change is additive (new fields, new scripts, new fallback paths) or a swap that happens *behind* an existing API contract, so the frontend keeps working even mid-migration. Where a model or score is being replaced, the old artifact is kept on disk and versioned rather than deleted, so you can roll back instantly if the new one underperforms.

---

## Suggested order of implementation

Do these in this order — each one is either a prerequisite for the next, or the lowest-risk/highest-payoff first:

1. Problem 1 (explainability) — pure code change, zero risk, immediate credibility win
2. Problem 5 (elevation only) — pure code change, removes a live API dependency
3. Problem 4 (CV validation) — read-only validation script, can't break anything
4. Problem 2 (WB model quality) — touches the trained model, needs careful versioning
5. Problem 3 (pan-India model) — depends on #1's SHAP pattern being proven first

---

## Problem 1 — Make "Contributing Factors" actually explain the score

**Files touched:** `backend/risk_algorithm.py`, `backend/routes/risk.py`

**What NOT to change:** the response schema's top-level keys (`terrain_score`, `hydrological_score`, `atmospheric_trigger_score` or whatever your current field names are) stay identical, so the frontend's three progress bars keep rendering with zero frontend changes.

### Steps

1. **Add a SHAP dependency.** `pip install shap`. Confirm it works with `RandomForestClassifier` (it does natively via `shap.TreeExplainer`).
2. **Create a new function** `get_shap_breakdown(model, feature_row)` in `backend/risk_algorithm.py`:
   - Load `model_wb_districts_v1.pkl` (already loaded for inference — reuse the same object, don't reload per-request).
   - Run `explainer = shap.TreeExplainer(model)` once at app startup (not per-request — this is the expensive part).
   - Per request: `shap_values = explainer.shap_values(feature_row)` on the same 11-feature row already being fed to `model.predict()`.
3. **Bucket the 11 features into your existing 3 categories** — this mapping is the actual content change:
   - Terrain: `elevation`, `dfsi_score`
   - Hydrological: `rain_lag_t1`, `rain_lag_t3`, `rain_lag_t7`, `rain_sum_3d`, `rain_sum_7d`, `rain_sum_14d`
   - Atmospheric/context: `district_enc`, `year`, `month`
   - Sum the absolute SHAP values within each bucket, normalize the three sums to 0–100 (or 0–40/40/20 if you want to keep your existing point-weight split), and return that instead of the heuristic engine's output — **only for WB requests**, since only WB has a trained model.
4. **Leave the heuristic engine (`compute_risk_score`) completely untouched** for non-WB requests — it's still your only option there until Problem 3 is done.
5. **Copy fix for non-WB:** in the frontend, change the panel's static label from "Contributing Factors" to something that reads honestly when the heuristic is powering it (e.g. a small "Estimated" tag next to the WB "Model-derived" tag). This is a one-line copy/prop change, not a redesign.
6. **Test:** for a handful of known WB districts, sanity-check that the three SHAP-derived bars roughly track what the old heuristic used to show (they should broadly agree, since both are proxying the same physical signals) — this catches bucketing mistakes before shipping.

---

## Problem 2 — Improve the WB model (70.91% acc / F1 0.36)

**Files touched:** `scripts/train_wb_model.py` (new version), a new label-generation script, `backend/routes/risk.py` (model version pointer only)

**What NOT to change:** endpoint URL, request params (`lat`, `lon`), and response shape stay identical. The old model file `model_wb_districts_v1.pkl` is never deleted — the new one is saved as `model_wb_districts_v2.pkl` and only pointed to after validation passes.

### Step A — Generate richer labels from Sentinel-1

1. Write `scripts/generate_labels_from_sentinel.py`:
   - For each `WB_flood_{year}.tif` (2018–2024; hold out 2025 as your test set per its intended role), load the raster with `rasterio`.
   - Load `west_bengal_districts.shp` (already used for point-in-polygon elsewhere in the codebase).
   - For each district polygon, use `rasterio.mask.mask()` to clip the raster to that polygon and compute `flooded_pixel_count / total_pixel_count` → a continuous "% flooded" value per district per year.
2. **Merge, don't replace:** join this new continuous column onto your existing `wb_flood_labels_2018_2024.csv` by `district` + `year` (keep the original binary `flood` column intact as a secondary check/fallback — this preserves the existing dataset rather than overwriting it). Save as `wb_flood_labels_2018_2024_enriched.csv`.
3. This gives you a regression target (continuous extent %) in addition to the binary classification target — you can train either a regressor, or keep the classifier but use the continuous value to build better-calibrated binary labels (e.g. flag "flood" only above a defensible pixel-extent threshold rather than a manually-judged yes/no).

### Step B — Fix train/serve feature skew

4. In the training script, replace whatever rainfall values were used for `rain_lag_*` / `rain_sum_*` with values pulled from `data/risk_algorithm/rainfall/annual/` (the IMD `.grd` files) for the *exact* dates in your training set — this ensures the features the model learned from match what the live OpenWeatherMap-fed pipeline computes at inference time.

### Step C — Fix class imbalance and retrain

5. In `train_wb_model.py`: add `class_weight='balanced'` to the `RandomForestClassifier` constructor. Keep every other hyperparameter as a documented baseline so you can compare cleanly.
6. Retrain, producing `model_wb_districts_v2.pkl`.
7. **Evaluate properly:** compute and log precision, recall, and confusion matrix on the held-out 2025 data (using the Sentinel-1-derived 2025 labels as ground truth) — not just accuracy/F1. Pick a decision threshold that favors recall (since missing a real flood is worse than a false alarm for a warning system) and document the exact threshold and the precision/recall trade-off it implies.
8. **Validation gate before switching:** only update `risk.py`'s model-loading path from v1 → v2 if v2's recall on the 2025 holdout beats v1's. If it doesn't, keep serving v1 and treat this as a data/feature iteration to revisit — the app never regresses.

---

## Problem 3 — Extend real ML coverage beyond West Bengal

**Files touched:** `backend/routes/risk.py` (add a branch, don't replace the heuristic), `backend/risk_algorithm.py`

**What NOT to change:** the heuristic engine (`compute_risk_score`) stays in the codebase and stays the fallback — this is additive coverage, not a replacement, so if the revived model misbehaves on some edge-case location, the heuristic is still there as a safety net.

### Steps

1. **Locate and load `model_regression_v1.pkl`** (the shelved XGBoost model, R²=0.84, 894k rows). Confirm its expected input feature schema against what you can currently populate for a non-WB coordinate.
2. **Validate before trusting it:** run it against `flood_risk_dataset_india.csv` (the 10,000-row, real-lat/lon, class-balanced set) as an independent test set it wasn't trained on. Compute accuracy/R² here specifically — this is your evidence that it generalizes across India and not just on its own Kaggle-synthetic training distribution.
3. **Add SHAP support for it too**, using `shap.TreeExplainer` on the XGBoost model — same pattern as Problem 1, so the "Contributing Factors" panel becomes real for non-WB locations as well once this ships.
4. **Wire it in as an added data point, not a hard swap:** in `risk.py`'s non-WB branch, call both the heuristic and the revived regressor, and either (a) show the regressor's score as the primary number with the heuristic's breakdown as secondary context, or (b) surface both with a "model" vs "estimate" badge — whichever you choose, the heuristic's output is still computed and available, so nothing currently relying on it silently disappears.
5. **Update stakeholder-facing copy** (the presentation guide, any UI legend) to accurately state: West Bengal = temporal Random Forest classifier; rest of India = XGBoost regressor trained on synthetic data, validated against real India-grounded records. This turns the "FloodWatch India" claim from aspirational into something you can defend in a viva or to a stakeholder without it being technically misleading.

---

## Problem 4 — Validate and tune the water segmentation

**Files touched:** new script `scripts/validate_segmentation.py`, `backend/routes/image_process.py` (returns an added confidence field, existing fields untouched)

**What NOT to change:** the actual `/api/image-process` upload flow, response format, and blue-contour overlay all stay exactly as they are — this problem is purely about proving/tuning the existing heuristic, not swapping it out (you correctly don't have enough labeled imagery to train a real segmentation network, and that's fine).

### Steps

1. Identify which of your uploaded/test images correspond to the same region and rough date as your `WB_flood_{year}.tif` Sentinel-1 tiles (2018–2025). If you don't have matching drone/satellite photos for those exact windows, you can still validate directionally by running your HSV pipeline on any image and checking whether high-water-content areas roughly align with where Sentinel-1 says water was, for the same bounding box.
2. Write `validate_segmentation.py`: run the existing `image_process.py` HSV+contour logic, reproject its output mask to match the Sentinel-1 raster's grid, and compute Intersection-over-Union (IoU) or simple pixel accuracy against the corresponding `.tif`.
3. **Grid-search the HSV threshold bounds** (hue/saturation/value ranges currently hardcoded in `image_process.py`) against this IoU metric instead of leaving them as eyeballed constants — a simple loop over a handful of threshold combinations, picking whichever maximizes IoU, is enough; no ML training required.
4. Once you have a real IoU number, **add it to the API response as a new, additive field** (e.g. `segmentation_confidence`) — the frontend can display it as a small "validated against satellite data: X% accuracy" note without changing anything about how the existing blue-overlay feature works.
5. Document known failure modes you observe during validation (shadows, vegetation, turbidity) so the eventual report/viva can honestly caveat this feature rather than presenting it as fully solved.

---

## Problem 5 — Reduce external API dependency risk

**Files touched:** `backend/risk_algorithm.py` (elevation + rainfall lookups), a new local cache module

**What NOT to change:** the OpenWeatherMap and Open-Meteo/SoilGrids calls stay in the code as the *primary* path — you're adding fallbacks underneath them, not removing the live-data feature. The score computation logic and its point weights (40/40/20) stay the same.

### Steps

1. **Elevation (fully solvable now):**
   - Add a new function `get_elevation_local(lat, lon)` using `rasterio` against the 35 SRTM GeoTIFF tiles: `with rasterio.open(tile_path) as src: row, col = src.index(lon, lat); elev = src.read(1)[row, col]`.
   - Write a small tile-selection helper that picks the correct tile from `lat`/`lon` (tiles are named by their corner coordinates).
   - Replace the `Open-Elevation` API call with this local lookup as the primary path. Keep the old API call as a last-resort fallback only for coordinates that fall outside your 35-tile coverage (e.g. requests from outside East India, if you ever get any) — so nothing outside your usual service area suddenly breaks.
2. **Rainfall (partial fallback):**
   - Wrap the existing `OpenWeatherMap` rainfall call in a try/except. On failure or timeout, fall back to reading the same-day or most-recent-available value from the daily IMD `.grd` files (Aug 15–Oct 31, 2025) for that lat/lon grid cell.
   - Log every fallback event so you can see how often it triggers in practice.
   - Add a background cross-validation job (can be a manual script run periodically) comparing live API values against IMD values for the same day, logging the delta — this gives you an ongoing sanity check on API data quality, not just an outage fallback.
3. **Soil moisture/clay (no offline replacement available):**
   - This is the one genuine gap. Implement **graceful degradation**, not a fake substitute: if `SoilGrids`/`Open-Meteo` calls fail, either (a) fall back to that district's historical average soil moisture if you have one from earlier successful calls (cache it), or (b) if no cached value exists, drop the Hydrological Load sub-component's soil-moisture term and reweight Terrain/Atmospheric proportionally so the overall score still returns instead of erroring out.
   - Clearly flag in the API response when a score was computed in degraded mode (e.g. `"degraded": true, "reason": "soil_moisture_unavailable"`) so the frontend can show a small disclaimer rather than presenting a degraded score as equally confident.
4. **Test failure scenarios deliberately:** temporarily block outbound calls to each API (or point to an invalid endpoint) one at a time and confirm the app still returns a usable, clearly-labeled response instead of a 500 error — this is the actual deliverable for "disaster tool shouldn't go down when a weather API does."

---

## Final checklist before considering this done

- [ ] All 9 original features still work exactly as before for a user who never sees any of these changes
- [ ] `model_wb_districts_v1.pkl` still exists on disk; v2 only serves if it beats v1 on recall
- [ ] Non-WB "Contributing Factors" panel is either SHAP-backed (post-Problem 3) or honestly relabeled (post-Problem 1)
- [ ] Segmentation feature has a real, documented accuracy number instead of none
- [ ] At least elevation, ideally rainfall, no longer hard-fails the whole risk score on an API outage
- [ ] Presentation/stakeholder materials describe WB vs rest-of-India coverage accurately
