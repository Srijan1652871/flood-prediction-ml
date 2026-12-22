# Flood Prediction Dataset Catalog

This catalog covers datasets associated with the six active projects: DFSI proneness, image segmentation, map viewer, Pan-India risk model, rainfall history, and West Bengal risk model. Repeated yearly or daily files are documented as one dataset series.

## 1. India district boundaries

- **Path:** `data-lake/boundaries/India_District.shp` and companion `.dbf`, `.shx`, `.prj`, `.cpg` files.
- **Format:** ESRI Shapefile polygon layer.
- **What it is:** National district boundaries used for point-in-polygon location lookup.
- **Contains:** District geometries and attributes including `DISTRICT` and `ST_NM` for district and state names.
- **Role:** Runtime lookup in the DFSI proneness and Pan-India risk projects; also supports preprocessing in related workflows.

## 2. West Bengal district boundaries

- **Path:** `data-lake/boundaries/west_bengal_districts.shp` and companion files.
- **Format:** ESRI Shapefile polygon layer.
- **What it is:** West Bengal district boundary layer.
- **Contains:** District polygons and a district-name attribute used to resolve coordinates and join flood history.
- **Role:** Runtime lookup and training-label generation in the WB risk model; build-time input for the map viewer.

## 3. Indian state boundaries

- **Path:** `data-lake/boundaries/Indian_states.shp` and companion files.
- **Format:** ESRI Shapefile polygon layer.
- **What it is:** State-level administrative boundaries for India.
- **Contains:** State polygons and state-name attributes.
- **Role:** Supporting geographic reference; not a primary runtime input in the six active APIs.

## 4. IMD subdivisions

- **Path:** `data-lake/boundaries/IMD_SubDivisons.shp` and companion files.
- **Format:** ESRI Shapefile polygon layer.
- **What it is:** India Meteorological Department rainfall subdivision boundaries.
- **Contains:** Subdivision polygons and administrative/meteorological names.
- **Role:** Reference or preprocessing data; not directly read by the current live project APIs.

## 5. GADM India boundaries

- **Path:** `data-lake/boundaries/gadm41_IND_2.shp` and companion files.
- **Format:** GADM administrative-level shapefile.
- **What it is:** Alternative India administrative boundary source at district-like level.
- **Contains:** Administrative polygons and GADM naming/code attributes.
- **Role:** Reference/alternative boundary source; not the controlling boundary layer for the active services.

## 6. DFSI district scores

- **Path:** `data-lake/proneness/DFSI.csv`.
- **Format:** CSV.
- **What it is:** District Flood Severity Index table used to represent long-term flood proneness.
- **Columns:** `Unnamed: 0`, `State_Name`, `DFSI`.
- **Contains:** District name in `Unnamed: 0`, state name, and numeric DFSI score.
- **Role:** Runtime lookup for DFSI labels; also used as a feature or proxy input in the ML risk projects.

## 7. District flood impact table

- **Path:** `data-lake/proneness/District_FloodImpact.csv`.
- **Format:** CSV.
- **What it is:** District-level historical flood impact summary.
- **Columns:** `Dist_Name`, `Human_fatality`, `Human_injured`, `Population`, `Mean_Flood_Duration`.
- **Contains:** Reported human impacts, population, and average flood duration by district.
- **Role:** Runtime supporting output in the DFSI proneness project.

## 8. India Flood Inventory v3

- **Path:** `data-lake/proneness/India_Flood_Inventory_v3.csv`.
- **Format:** CSV.
- **What it is:** National historical flood-event inventory, version 3.
- **Columns:** `Unnamed: 0`, `UEI`, `Start Date`, `End Date`, `Duration(Days)`, `Main Cause`, `Location`, `Districts`, `State`, `Latitude`, `Longitude`, `Severity`, `Area Affected`, `Human fatality`, `Human injured`, `Human Displaced`, `Animal Fatality`, `Description of Casualties/injured`, `Extent of damage `, `Event Source`, `Event Souce ID`, `District_LGD_Codes`, `State_Codes`.
- **Contains:** Event dates, duration, cause, location, severity, affected area, human/animal impacts, source information, and administrative codes.
- **Role:** Runtime historical-event counting and map-history preprocessing; especially important for West Bengal historical flood counts.

## 9. Original India Flood Inventory table

- **Path:** `data-lake/proneness/IndianFloodInventory(IFI).csv`.
- **Format:** CSV.
- **What it is:** Earlier or alternate IFI export with similar event records.
- **Columns:** `UEI`, `Start Date`, `End Date`, `Duration(Days)`, `Main Cause`, `Location`, `Districts`, `State`, `Latitude`, `Longitude`, `Severity`, `Area Affected`, `Human fatality`, `Human injured`, `Human Displaced`, `Animal Fatality`, `Description of Casualties/injured`, `Extent of damage `, `Event Source`, `Event Souce ID`.
- **Contains:** Historical flood events without the extra `Unnamed: 0`, district-code, and state-code fields found in v3.
- **Role:** Alternate/reference inventory; the active map-history pipeline uses the v3 table.

## 10. District flooded-area table

- **Path:** `data-lake/proneness/District_FloodedArea.csv`.
- **Format:** CSV.
- **What it is:** District-level flooded-area percentage data.
- **Columns:** `Dist_Name`, `Percent_Flooded_Area`, `Parmanent_Water`, `Corrected_Percent_Flooded_Area`.
- **Contains:** Reported and corrected flooded-area percentages plus permanent-water information.
- **Role:** Supporting proneness data; not currently the main DFSI runtime source.

## 11. Dams and reservoirs

- **Path:** `data-lake/proneness/dams and reservoirs (1).csv`.
- **Format:** CSV.
- **What it is:** Dam and reservoir inventory used to identify infrastructure near a queried location.
- **Columns:** `Reservior name`, `dam name`, `river`, `main basin`, `sub basin`, `near city`, `administration city`, `COUNTRY`, `secondary country`, `YEAR`, `dam height`, `dam length`, `AREA(sqkm)`, `AREA(polygonal)`, `CAPITAL EXPENDITURE`, `DEPTH(m)`, `AVG DISPLACEMENT OF WATER`, `CATCHMENT area in sqkm`, `MAIN_USAGE`, `MULTI_DAMS,C,10`, `TIMELINE(status)`, `status`, `longitude`, `latitude`.
- **Contains:** Dam identity, hydrology, physical dimensions, usage, status, and coordinates.
- **Role:** Runtime DFSI proneness enrichment; nearby dams are searched within a configured radius.

## 12. DFO flood records

- **Path:** `data-lake/proneness/dfo_flood_records.csv`.
- **Format:** CSV.
- **What it is:** Disaster event records associated with the Dartmouth Flood Observatory source.
- **Columns:** `ï¹Ÿ`, `Glide ï¹Ÿ`, `Start Date`, `End Date`, `Country`, `Additional Countries`, `Source`, `Main Cause`, `Fatalities`, `Displaced`, `Severity`.
- **Contains:** Event identifiers, dates, countries, source/cause, fatalities, displacement, and severity.
- **Role:** Reference or additional historical records; not the primary current runtime inventory.

## 13. IMD annual rainfall grids

- **Path:** `data-lake/rainfall/annual/2018.grd` through `2024.grd`.
- **Format:** Raw binary `.grd` grids.
- **What it is:** IMD daily rainfall values on a 0.25-degree India grid, stored one full year per file.
- **Contains:** A daily raster grid for each calendar day; leap years contain 366 daily slices.
- **Grid use:** The projects interpret the files using configured latitude/longitude origin, 0.25-degree resolution, dimensions, numeric dtype, and missing-value sentinel.
- **Role:** Runtime rainfall history for 2018-2024 and rainfall features for Pan-India and WB risk scoring.

## 14. IMD daily 2025 rainfall grids

- **Path:** `data-lake/rainfall/daily_2025/rain_ind0.25_25_MM_DD.grd`.
- **Format:** Raw binary `.grd` daily grids.
- **What it is:** Individual 0.25-degree daily rainfall grids for available dates in August, September, and October 2025.
- **Contains:** One national rainfall grid per date; coverage is partial rather than a complete year.
- **Role:** Runtime 2025 rainfall lookup and current-date feature construction; missing dates produce warnings or unavailable values.

## 15. West Bengal flood-extent masks

- **Path:** `data-lake/flood_extent/WB_flood_2018.tif` through `WB_flood_2025.tif`.
- **Format:** GeoTIFF raster masks.
- **What it is:** Yearly West Bengal flood-extent reference masks.
- **Contains:** Raster cells representing flood/no-flood extent, typically interpreted by the projects as binary mask values.
- **Role:** Validation input for image segmentation and satellite/flood-status lookup; not a neural-network training set.

## 16. East India DEM

- **Path:** `data-lake/terrain/merged/east_india_dem.tif`.
- **Format:** GeoTIFF digital elevation model.
- **What it is:** Elevation raster covering the eastern India area used by the WB project and part of the Pan-India proxy workflow.
- **Contains:** Elevation values in metres, spatial bounds, CRS, and a nodata value.
- **Role:** Runtime point sampling for elevation features; points outside coverage may use an external elevation fallback in the Pan-India project.

## 17. Pluvial flood soil/susceptibility workbook

- **Path:** `data-lake/soil_erosivity/Pluvial_Flood_Dataset.xlsx`.
- **Format:** Excel workbook.
- **What it is:** Terrain/soil susceptibility data associated with pluvial flood conditions.
- **Contains:** A susceptibility category field such as `SUSCEP`; the current code derives a stable clay-percentage proxy when district-level clay columns are not available.
- **Role:** Soft dependency for terrain scoring in the Pan-India and WB risk projects.

## 18. R-factor distribution workbook

- **Path:** `data-lake/soil_erosivity/R-factor Distribution.xlsx`.
- **Format:** Excel workbook.
- **What it is:** District or location-level rainfall erosivity factor data.
- **Contains:** A district-name field and an R-factor field, matched by the WB project using names such as `District` and `R_Factor`.
- **Role:** Runtime terrain/erosion component in the WB heuristic risk score.

## 19. Soil erosivity rasters

- **Paths:** `data-lake/soil_erosivity/FI_India.tif`, `MFI_India.tif`, and `R-Factor_India.tif`.
- **Format:** GeoTIFF rasters.
- **What they are:** India-wide erosivity and rainfall-factor raster products.
- **Contains:** Spatial raster values representing erosivity-related indices.
- **Role:** Reference or preprocessing data in the current six-project set; the WB runtime path uses the R-factor workbook rather than directly sampling these rasters.

## 20. Monthly West Bengal flood GeoJSON layers

- **Path:** `data-lake/wb_monthly_geojson/YYYY/wb_flood_YYYY_MM.geojson`.
- **Format:** GeoJSON FeatureCollections.
- **What they are:** Precompiled monthly West Bengal district layers for June-October, mainly 2018-2024, with limited 2025 files.
- **Feature properties:** `district`, `state`, `year`, `month`, `month_name`, `flood`, `event_type`, and `notes`; each feature also contains polygon or multipolygon geometry.
- **Role:** Direct runtime map layers in the map viewer; the 2025 series is incomplete.

## 21. Pan-India XGBoost training data

- **Path:** `data-lake/ml-training/train.csv`.
- **Format:** CSV.
- **What it is:** Competition-style tabular training data for the Pan-India XGBoost regressor.
- **Columns:** `id`, `MonsoonIntensity`, `TopographyDrainage`, `RiverManagement`, `Deforestation`, `Urbanization`, `ClimateChange`, `DamsQuality`, `Siltation`, `AgriculturalPractices`, `Encroachments`, `IneffectiveDisasterPreparedness`, `DrainageSystems`, `CoastalVulnerability`, `Landslides`, `Watersheds`, `DeterioratingInfrastructure`, `PopulationScore`, `WetlandLoss`, `InadequatePlanning`, `PoliticalFactors`, `FloodProbability`.
- **Contains:** An identifier, 20 numeric flood-risk factor scores, and the target `FloodProbability`.
- **Role:** Model training; the live API later supplies proxy values for only a subset of these features.

## 22. Pan-India Kaggle holdout features

- **Path:** `data-lake/ml-training/kaggle-holdout/test.csv`.
- **Format:** CSV.
- **What it is:** Unlabelled holdout feature set paired with the Pan-India training schema.
- **Columns:** `id`, `MonsoonIntensity`, `TopographyDrainage`, `RiverManagement`, `Deforestation`, `Urbanization`, `ClimateChange`, `DamsQuality`, `Siltation`, `AgriculturalPractices`, `Encroachments`, `IneffectiveDisasterPreparedness`, `DrainageSystems`, `CoastalVulnerability`, `Landslides`, `Watersheds`, `DeterioratingInfrastructure`, `PopulationScore`, `WetlandLoss`, `InadequatePlanning`, `PoliticalFactors`.
- **Contains:** Feature rows without the target probability column.
- **Role:** Validation/holdout reference; not a live API input.

## 23. Pan-India sample submission

- **Path:** `data-lake/ml-training/kaggle-holdout/sample_submission.csv`.
- **Format:** CSV.
- **What it is:** Submission template for the holdout dataset.
- **Columns:** `id`, `FloodProbability`.
- **Contains:** Row identifiers and the expected prediction column.
- **Role:** Competition-format reference; not used by the runtime service.

## 24. India flood-risk tabular dataset

- **Path:** `data-lake/ml-training/flood_risk_dataset_india.csv`.
- **Format:** CSV.
- **What it is:** Alternate India flood-risk dataset with physically named variables.
- **Columns:** `Latitude`, `Longitude`, `Rainfall (mm)`, `Temperature (Â°C)`, `Humidity (%)`, `River Discharge (mÂ³/s)`, `Water Level (m)`, `Elevation (m)`, `Land Cover`, `Soil Type`, `Population Density`, `Infrastructure`, `Historical Floods`, `Flood Occurred`.
- **Contains:** Location, weather, hydrology, terrain, land/soil, population, infrastructure, historical flood count, and a binary flood outcome.
- **Role:** Alternate/reference ML dataset; not the active Pan-India training source.

## 25. Enriched West Bengal flood labels

- **Path:** `data-lake/ml-training/wb_flood_labels_2018_2024_enriched.csv`.
- **Format:** CSV.
- **What it is:** West Bengal district-month labels generated from flood masks and rainfall/geometry preprocessing.
- **Columns:** `year`, `month`, `month_name`, `district`, `flood`, `event_type`, `notes`, `flood_extent_pct`.
- **Contains:** One labelled district-month record with flood flag, event description, notes, and flood extent percentage.
- **Role:** Training data for the WB RandomForest and historical model paths.

## 26. INDOFLOODS event table

- **Paths:** `data-lake/indofloods/floodevents_indofloods.csv` and the duplicate under `data-lake/ml-training/indofloods/`.
- **Format:** CSV.
- **What it is:** Gauge-based historical flood-event records from the INDOFLOODS dataset.
- **Columns:** `EventID`, `Start Date`, `End Date`, `Peak Flood Level (m)`, `Peak FL Date`, `Num Peak FL`, `Peak Discharge Q (cumec)`, `Peak Discharge Date`, `Flood Volume (cumec)`, `Event Duration (days)`, `Time to Peak (days)`, `Recession Time (day)`, `Flood Type`.
- **Contains:** Event dates, peak level/discharge, volume, duration, timing, and flood severity type.
- **Role:** Validation or alternative training source; not used by the active six-project runtime paths.

## 27. INDOFLOODS precipitation variables

- **Paths:** `data-lake/indofloods/precipitation_variables_indofloods.csv` and the duplicate under `data-lake/ml-training/indofloods/`.
- **Format:** CSV.
- **What it is:** Cumulative rainfall variables associated with INDOFLOODS events.
- **Columns:** `EventID`, `T1d`, `T2d`, `T3d`, `T4d`, `T5d`, `T6d`, `T7d`, `T8d`, `T9d`, `T10d`.
- **Contains:** Event identifier and cumulative precipitation windows from 1 to 10 days.
- **Role:** Alternative/validation data; not used by the active request paths.

## 28. INDOFLOODS catchment characteristics

- **Path:** `data-lake/catchments/catchment_characteristics_indofloods.csv`.
- **Format:** CSV.
- **What it is:** Gauge catchment physiography, climate, socioeconomic, land-cover, soil, and lithology table.
- **Columns:** `GaugeID`; stream-order, flow-length, drainage, relief, shape, texture, density, bifurcation, and stream-length fields; temperature fields; precipitation fields; `KoppenGeiger Climate Type`; GDP, HDI, night-light, road-density, urban-percentage, and population fields; `Land cover`; `Soil type`; `lithology type`.
- **Contains:** Detailed catchment descriptors and environmental/context variables for each gauge.
- **Role:** Alternative research/validation data; not used by the active six-project services.

## 29. INDOFLOODS station metadata

- **Path:** `data-lake/catchments/metadata_indofloods.csv`.
- **Format:** CSV.
- **What it is:** Gauge station and data-quality metadata.
- **Columns:** `GaugeID`, `Warning Level`, `Danger Level`, `Station`, `Latitude`, `Longitude`, `River Name/ Tributory/ SubTributory`, `Basin`, `State`, `Start_date`, `End_date`, `Level_Entries`, `Streamflow_Entries`, `Privacy`, `Source Catchment Area`, `Catchment Area`, `Area variation (%)`, `Reliability`.
- **Contains:** Station identity/location, river and basin, coverage dates, record counts, catchment areas, and reliability fields.
- **Role:** Alternative research/validation data; not used by the active six-project services.

## 30. GLOF global flood database

- **Path:** `data-lake/glofo_global/kuntla_flooddatabase.csv`.
- **Format:** CSV.
- **What it is:** Global gauge and flood-frequency database with climate, basin, land-cover, soil, lithology, and dam attributes.
- **Columns:** `gsim_code`, `latitude`, `longitude`, `year`, `Annual peak discharge`, `Unit peak discharge`, `country`, `countryname`, `continentcode`; climate and precipitation fields; `Curve Number AMCI`, `Curve Number AMCII`, `Curve Number AMCIII`; basin morphology and drainage fields; stream-order/count/length fields; ratio fields; `Number of Dams`, `Climate Type`, `Landcover Type`, `Soil Type`, `Lithology Type`.
- **Contains:** Annual gauge observations and broad environmental/catchment predictors across countries.
- **Role:** Reference/alternative dataset; not used by the active six-project services.

## 31. Generated image-segmentation validation report

- **Path:** Generated under the image-segmentation project reports directory, rather than as a source dataset in `data-lake`.
- **Format:** CSV output generated by validation code.
- **What it is:** Summary of synthetic-mask consistency checks for selected flood rasters.
- **Columns:** `year`, `true_water_pct`, `predicted_extent_pct`, `iou`.
- **Contains:** Year, source-mask water percentage, HSV-pipeline extent percentage, and IoU.
- **Role:** Validation output only; it does not represent real-world labelled imagery.

## 32. Dataset interpretation notes

- **Runtime sources:** India and West Bengal boundaries, DFSI, district impact, dams, annual/daily rainfall grids, DEM, R-factor workbook, flood masks, and monthly GeoJSON layers.
- **Training sources:** `ml-training/train.csv` for the Pan-India XGBoost model and `wb_flood_labels_2018_2024_enriched.csv` for the WB model paths.
- **Validation/reference sources:** Kaggle holdout files, alternate flood-risk CSV, DFO records, original IFI export, INDOFLOODS, GLOFO, and soil/erosivity rasters not sampled by the live path.
- **Important coverage limits:** 2025 rainfall files are partial, 2025 monthly map layers are incomplete, the Pan-India model uses proxy features for most native features, and the WB labels simplify annual/remote-sensing information into district-month records.
