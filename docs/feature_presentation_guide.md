# FloodWatch India — Feature Presentation Guide

This guide breaks down every feature of the FloodWatch India dashboard point-by-point. It is designed to serve as a presentation script or a clear explanation for stakeholders, detailing exactly how the system works from a user's perspective.

---

## 1. Real-Time Interactive Map
**What it is:** A dynamic map interface focused on West Bengal, providing an immediate visual overview of regional flood status.

* **User Input:** The user simply looks at the map or pans/zooms using their mouse. They can also hover their cursor over specific districts.
* **System Output:** The map displays color-coded district polygons. Red indicates a high risk or currently flooded area, while green indicates a safe zone. When hovering over a district, a tooltip pops up displaying the district's name, its current status, and any notable historical context (e.g., "Prone to riverine flooding").

## 2. Location Pinning & Search
**What it is:** The primary way a user selects a specific geographic point for machine learning risk analysis.

* **User Input:** The user can either click anywhere on the map to drop a pin manually, or they can use the search bar at the top left to type a location (e.g., "Kolkata").
* **System Output:** The system drops a red marker pin on the map. In the top right corner, a floating coordinate box appears, displaying the exact Latitude and Longitude of the selected point, along with a "Check Flood Risk" button.

## 3. Machine Learning Flood Risk Inference
**What it is:** The core predictive engine of the application. It takes the pinned location and runs it through trained ML models to generate a real-time risk assessment, supporting both current and future predictions.

* **User Input:** The user clicks the "Check Flood Risk" button in the coordinate box. In the results panel, they can toggle between **"Current Risk"** and **"Future Mode"** (1 to 3 years ahead).
* **System Output:** The backend fetches real-time atmospheric data, static terrain data, and historical rainfall baselines. The user sees a bold **Risk Score (out of 100)** with a color-coded circular gauge and a localized alert message.

## 4. Contributing Factor Breakdown
**What it is:** An explainable AI feature (powered by SHAP) that breaks down exactly *why* the model assigned the overall risk score, making the prediction transparent rather than a "black box."

* **User Input:** None required; this appears automatically in the Results Panel after checking the flood risk.
* **System Output:** Four animated progress bars appear (three if outside West Bengal):
  1. **Terrain Proneness:** Based on offline NASA SRTM elevation and soil clay content.
  2. **Hydrological Load:** Based on antecedent rainfall (up to 14-day lags) from IMD.
  3. **Atmospheric Trigger:** Based on live OpenWeatherMap surface pressure.
  4. **Satellite Flood Extent (WB only):** 20 points based on Copernicus GFM satellite imagery validating historical flooding at this location.

## 5. Long-Term Vulnerability (DFSI)
**What it is:** A static, historical risk context provided by the District Flood Susceptibility Index (DFSI). 

* **User Input:** None required; displays automatically in the Results Panel.
* **System Output:** A card showing whether the area is historically "Highly Prone," "Moderately Prone," or "Safe," along with strategic recommendations for city planners (e.g., "Prioritize drainage infrastructure").

## 6. Raw Data Transparency
**What it is:** An advanced feature for power users or data scientists who want to see the exact numbers being fed into the ML models.

* **User Input:** The user clicks the "View raw input values" accordion button in the Results Panel.
* **System Output:** The panel expands to reveal a clean table of the raw numeric features, such as Elevation (in meters), Soil Moisture (percentage), and the data sources used (mostly offline datasets for resilience).

## 7. Historical Rainfall Chart
**What it is:** A visual representation of monsoon rainfall trends over the last 7 years for the specific pinned location.

* **User Input:** The user scrolls down the Results Panel.
* **System Output:** A responsive bar chart displays the annual monsoon rainfall (in mm) from 2018 to 2024. It includes a dotted line representing the 7-year average. Hovering over a bar reveals a tooltip showing exactly how much above or below average that specific year was.

## 8. Satellite Image Water Segmentation (Computer Vision)
**What it is:** An advanced diagnostic tool that allows users to upload drone or satellite imagery to detect active flood extents using OpenCV algorithms.

* **User Input:** The user scrolls to the bottom of the Results Panel and drags-and-drops (or clicks to select) a `.jpg`, `.png`, or `.tif` aerial image.
* **System Output:** The system processes the image and outputs three things:
  1. The percentage of the image covered by water (e.g., "42% flood extent detected").
  2. A localized risk rating based purely on the image.
  3. A processed version of the uploaded image with bright blue contour lines overlaid exactly on top of the detected water pixels.
  4. An estimated IoU Validation confidence score.

## 9. Temporal & Layer Controls
**What it is:** Map controls that allow the user to view historical data and toggle visual overlays.

* **User Input:** At the bottom left of the map, the user can toggle the "WB Districts" or "Flood History" buttons. They can also change the Year and Month using the dropdown menus.
* **System Output:** The map dynamically updates. Toggling "Flood History" overlays hashed orange polygons showing historical flood zones. Changing the date fetches historical data, updating the district colors to reflect the flood status during that specific past month.

---

## Example User Workflow: "The Disaster Manager"

Imagine a disaster management official during monsoon season:

1. **Initial Assessment:** The official opens the dashboard. The map immediately shows the Malda district glowing red.
2. **Investigation:** The official uses the search bar to type "Malda", dropping a pin directly in the most vulnerable sector.
3. **Running the Model:** They click "Check Flood Risk". The system returns a critical score of **82/100 (HIGH RISK)**. 
4. **Analyzing the 'Why':** Looking at the Contributing Factors, the official sees that while Terrain Proneness is moderate, the **Hydrological Load is maxed out**, indicating saturated soil from previous days of heavy rain.
5. **Verifying with History:** They scroll down to the Rainfall Chart and note that this year's rainfall is already 200mm above the 7-year average. 
6. **On-the-Ground Confirmation:** A field drone sends back an aerial photo of a local riverbank. The official drags and drops this image into the Image Upload section. The system processes it instantly, highlighting the overflowing banks in blue and confirming a **35% flood extent**.
7. **Action:** Armed with ML predictions, historical context, and real-time computer vision confirmation, the official issues an immediate evacuation order for the affected block.
