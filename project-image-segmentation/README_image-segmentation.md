# project-image-segmentation

Standalone implementation of Feature 8: flood-water segmentation from an
uploaded drone, satellite, or other raster image.

## Feature explanation

This service detects pixels that look like flood water in a user-supplied
image, outlines the detected regions, estimates what percentage of the image
is water, and assigns a simple extent-based risk rating.

The user receives:

- the estimated flood-water extent as a percentage of all image pixels;
- the number of detected water pixels and total pixels;
- the number of connected water regions/contours;
- a rating of `HIGH`, `MODERATE`, `LOW`, or `MINIMAL`; and
- a PNG overlay with detected water-region contours drawn on the original
  image.

This is image-based segmentation, not a geospatial flood map. The live API
does not require latitude/longitude, does not use district boundaries, and
does not query another project. The output is an image interpretation based
on color thresholds; it is not a calibrated probability, a hydraulic model,
a live warning, or a machine-learning confidence score.

## Model and training status

There is **no trained or loaded machine-learning model** in this
sub-project. No neural network, classifier, learned weights file, training
script, or model inference call is used to produce the live output.

The effective segmentation model is a deterministic OpenCV HSV ruleset in
`backend/image_processor.py`:

1. It defines three fixed HSV ranges for clear/cyan-blue water,
   turbid/muddy water, and dark/shadowed water.
2. It creates one binary mask for each range with `cv2.inRange`.
3. It combines the masks with bitwise OR.
4. It removes small isolated detections with morphological opening and fills
   small gaps with morphological closing, both using a 5x5 elliptical kernel.
5. It extracts external contours from the cleaned mask.
6. It counts non-zero mask pixels and converts that count to an image-area
   percentage.

Because the ruleset is not fitted from examples, there is no training dataset
for the live segmentation algorithm. The HSV limits and risk thresholds are
hand-configured constants, not learned parameters.

## Data-lake datasets and their roles

### Live inference input

The live service does **not** read a training dataset or a data-lake raster.
The user-uploaded file is the only image input for `/api/image-process`. It
is read from the multipart request in memory and decoded by OpenCV. The
configured maximum request size is 10 MB.

### Validation datasets

The optional `scripts/validate_segmentation.py` script reads these shared
data-lake rasters:

- `data-lake/flood_extent/WB_flood_2022.tif`
- `data-lake/flood_extent/WB_flood_2023.tif`
- `data-lake/flood_extent/WB_flood_2024.tif`

These are Sentinel-1 binary flood-extent rasters for West Bengal. They are
used only for an internal validation experiment:

1. A 400 x 400 centre window is cropped from each available raster.
2. The binary water mask is colorized into a synthetic BGR image with a
   land-like color for non-water pixels and a turbid-water color for water
   pixels.
3. Random pixel noise is added.
4. The normal HSV processing function is run on that synthetic image.
5. Intersection over Union (IoU) is calculated against the original binary
   mask and written to `reports/segmentation_iou_results.csv`.

This does not train the algorithm and does not establish real-world accuracy
on photographs. It measures self-consistency after the known mask has been
converted into colors selected to match the configured HSV thresholds. Real
labeled image/mask pairs would be required for a genuine accuracy evaluation.

## Full technical workflow

### 1. Service startup

1. Run `python backend/app.py` from this sub-project.
2. Flask creates the app and serves the static page from `frontend/index.html`.
3. The upload scratch directory is created if needed.
4. The default server listens on `0.0.0.0:5006`; host, port, debug mode,
   data-lake path, and thresholds are configured through `backend/config.py`
   and environment variables.
5. Flask sets `MAX_CONTENT_LENGTH` to 10 MB for incoming requests.

### 2. User input in the frontend

1. The user opens `http://localhost:5006`.
2. The page calls `GET /api/health` and shows whether the backend is online.
3. The user selects an image through the file picker or drops an image onto
   the upload area. The accepted browser extensions are `.jpg`, `.jpeg`,
   `.png`, `.tif`, and `.tiff`.
4. JavaScript creates a `FormData` object and appends the file under the field
   name `image`.
5. The browser sends `POST /api/image-process` as a multipart request and
   displays a processing state while waiting.

### 3. Request validation and image decoding

1. Flask checks that the request contains an `image` file field.
2. It rejects a missing field or an empty filename with HTTP 400.
3. It reads the uploaded bytes and passes them to
   `process_flood_image(image_bytes)`.
4. NumPy wraps the bytes as a `uint8` array.
5. `cv2.imdecode(..., cv2.IMREAD_COLOR)` decodes the bytes into a BGR image.
6. Unsupported or corrupt data produces a `ValueError` and an HTTP 400 error;
   unexpected processing failures produce an HTTP 500 response.

### 4. HSV segmentation logic

1. The BGR image is converted to OpenCV HSV with `cv2.cvtColor`.
2. Three binary masks are generated using the configured inclusive ranges:

   | Target | Lower HSV | Upper HSV |
   | --- | --- | --- |
   | Clear/cyan-blue water | `(95, 60, 60)` | `(125, 255, 255)` |
   | Turbid/muddy water | `(75, 30, 40)` | `(90, 200, 200)` |
   | Dark/shadowed water | `(0, 0, 0)` | `(179, 60, 50)` |

3. The three masks are combined with two `cv2.bitwise_or` operations.
4. A 5x5 elliptical structuring element is created.
5. Morphological opening removes isolated noise.
6. Morphological closing joins nearby detections and fills small holes.
7. `cv2.findContours` with `RETR_EXTERNAL` and `CHAIN_APPROX_SIMPLE` finds
   the external boundaries of the cleaned water regions.

### 5. Measurements and overlay generation

1. A copy of the decoded BGR image is created for the result overlay.
2. All detected contours are drawn in cyan with a thickness of two pixels.
3. `total_pixels` is calculated as image height multiplied by image width.
4. `water_pixels` is the number of non-zero pixels in the cleaned mask.
5. `flood_extent_pct` is calculated as
   `water_pixels / total_pixels * 100`, rounded to one decimal place.
6. The overlay is PNG-encoded and then base64-encoded for transport in JSON.

### 6. Risk-rating rules

The rating is based only on the detected image area, not on a trained model
or a separate geographic risk model:

| Flood extent percentage | Rating |
| --- | --- |
| `>= 30.0` | `HIGH` |
| `>= 15.0` and `< 30.0` | `MODERATE` |
| `>= 5.0` and `< 15.0` | `LOW` |
| `< 5.0` | `MINIMAL` |

### 7. Response and displayed output

The API returns a JSON object with `flood_extent_pct`, `risk_rating`,
`water_pixels`, `total_pixels`, `contour_count`, and
`overlay_image_base64`. The frontend formats the percentage and rating,
displays the pixel counts and region count, and embeds the base64 value as a
PNG image using a `data:image/png;base64,...` URL.

## API

### `POST /api/image-process`

Send a multipart form with the uploaded image in a field named `image`.

Example response shape:

```json
{
  "flood_extent_pct": 34.2,
  "risk_rating": "HIGH",
  "overlay_image_base64": "iVBORw0KG...",
  "water_pixels": 145203,
  "total_pixels": 424260,
  "contour_count": 7
}
```

### `GET /api/health`

Returns:

```json
{
  "status": "ok",
  "service": "project-image-segmentation"
}
```

## Setup and run

1. Copy `.env.example` to `.env` and adjust `DATA_LAKE_PATH` only if the
   shared data-lake is not at its default relative location.
2. Install dependencies with `pip install -r requirements.txt`.
3. Start the service with `python backend/app.py`.
4. Open `http://localhost:5006`.

The project uses Flask, OpenCV, NumPy, Rasterio, pandas, and python-dotenv.
Rasterio is needed by the optional validation script; live uploads are
processed by OpenCV.

## Important limitations

- The segmentation is color-threshold based and can be affected by lighting,
  shadows, haze, vegetation, rooftops, soil, sensor differences, compression,
  and unusual water colors.
- The result does not preserve geospatial metadata or return a georeferenced
  flood polygon. It returns pixel statistics and a visual overlay.
- The reported risk rating describes detected image coverage, not the
  probability of flooding or expected damage.
- The optional IoU report uses synthetic colorized imagery derived from the
  data-lake masks. It must not be presented as real-world model accuracy.
- No ML model or training data is currently part of this implementation.