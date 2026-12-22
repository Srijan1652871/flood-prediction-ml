# md-6 — `project-image-segmentation/` — Full Source

Standalone project. Covers Feature 8 (Satellite/Drone Image Water Segmentation). No lat/lon, no shared lookups, no ML model — deterministic OpenCV only. Fully independent of every other project.

## The honest limitation of `validate_segmentation.py` — read before trusting the IoU number

There are no real, georeferenced drone/satellite photos with a matching ground-truth mask anywhere in the data-lake to test against. `validate_segmentation.py` works around this by **colorizing a real Sentinel-1 binary flood mask** into a synthetic BGR image, running the actual HSV pipeline on that synthetic image, and comparing the output back against the mask it was colorized from. This proves the HSV thresholds can recover a mask that's internally consistent with itself — it is **not** proof the thresholds work on a real, noisy photo (different lighting, shadows, sensor characteristics, JPEG artifacts). Add real labeled test images to `data/sample_test_images/` and extend this script for a genuine real-world number.

**Auto-generated file:** `reports/segmentation_iou_results.csv` — produced by `scripts/validate_segmentation.py`.

---

## File list

```
project-image-segmentation/
├── .env.example                       [hand-written]
├── requirements.txt                   [hand-written]
├── README.md                          [hand-written]
├── backend/
│   ├── __init__.py                    [hand-written — empty]
│   ├── config.py                      [hand-written]
│   ├── image_processor.py             [hand-written]
│   └── app.py                         [hand-written]
├── scripts/
│   ├── __init__.py                    [hand-written — empty]
│   └── validate_segmentation.py       [hand-written]
├── data/sample_test_images/           [empty — you add real test images here later]
├── uploads_tmp/                       [auto-created at runtime — empty scratch space, gitignore this]
├── reports/
│   └── segmentation_iou_results.csv   [🔧 AUTO-GENERATED — produced by validate_segmentation.py, not shown]
└── frontend/
    └── index.html                     [hand-written]
```

**Data this project reads (must exist in `data-lake/`):** `flood_extent/WB_flood_2022.tif`, `WB_flood_2023.tif`, `WB_flood_2024.tif` — used ONLY by `validate_segmentation.py`, not by live inference (live inference works on whatever image the user uploads).

---

### `.env.example`
**Full path:** `project-image-segmentation/.env.example`

```
DATA_LAKE_PATH=../data-lake
HOST=0.0.0.0
PORT=5006
FLASK_DEBUG=true
```

No API key needed.

---

### `requirements.txt`
**Full path:** `project-image-segmentation/requirements.txt`

```
Flask==3.0.3
opencv-python-headless==4.9.0.80
numpy==1.26.4
rasterio==1.3.10
pandas==2.2.2
python-dotenv==1.0.1
```

`opencv-python-headless` instead of `opencv-python` — no GUI dependencies needed on a server.

---

### `backend/__init__.py`
**Full path:** `project-image-segmentation/backend/__init__.py`

```python
# Intentionally empty -- makes `backend` importable as a package.
```

---

### `backend/config.py`
**Full path:** `project-image-segmentation/backend/config.py`

```python
"""
Configuration for project-image-segmentation.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_LAKE_PATH = Path(os.getenv("DATA_LAKE_PATH", "../data-lake")).resolve()
FLOOD_EXTENT_DIR = DATA_LAKE_PATH / "flood_extent"

UPLOADS_TMP_DIR = BASE_DIR / "uploads_tmp"
SAMPLE_IMAGES_DIR = BASE_DIR / "data" / "sample_test_images"
REPORTS_DIR = BASE_DIR / "reports"
IOU_RESULTS_CSV = REPORTS_DIR / "segmentation_iou_results.csv"

MAX_UPLOAD_SIZE_MB = 10

# HSV thresholds (OpenCV convention: H 0-179, S/V 0-255)
HSV_CLEAR_LOWER = (95, 60, 60)     # clear/cyan-blue water
HSV_CLEAR_UPPER = (125, 255, 255)
HSV_TURBID_LOWER = (75, 30, 40)    # turbid/muddy flood water
HSV_TURBID_UPPER = (90, 200, 200)
HSV_DARK_LOWER = (0, 0, 0)         # shadowed water
HSV_DARK_UPPER = (179, 60, 50)

OVERLAY_CONTOUR_COLOR_BGR = (255, 255, 0)  # cyan
OVERLAY_CONTOUR_THICKNESS = 2

RISK_HIGH_THRESHOLD_PCT = 30.0
RISK_MODERATE_THRESHOLD_PCT = 15.0
RISK_LOW_THRESHOLD_PCT = 5.0
# below RISK_LOW_THRESHOLD_PCT -> MINIMAL

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 5006))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
```

---

### `backend/image_processor.py`
**Full path:** `project-image-segmentation/backend/image_processor.py`

```python
"""
image_processor.py

Deterministic OpenCV HSV water segmentation -- no trained neural network.
Three color masks target different water appearances (clear, turbid,
shadowed), combined and morphologically cleaned, then contoured.
"""

import base64

import cv2
import numpy as np

from backend import config


def process_flood_image(image_bytes: bytes):
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image -- unsupported format or corrupt file.")

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    mask_clear = cv2.inRange(hsv, np.array(config.HSV_CLEAR_LOWER), np.array(config.HSV_CLEAR_UPPER))
    mask_turbid = cv2.inRange(hsv, np.array(config.HSV_TURBID_LOWER), np.array(config.HSV_TURBID_UPPER))
    mask_dark = cv2.inRange(hsv, np.array(config.HSV_DARK_LOWER), np.array(config.HSV_DARK_UPPER))

    combined = cv2.bitwise_or(cv2.bitwise_or(mask_clear, mask_turbid), mask_dark)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    cleaned = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    overlay = img.copy()
    cv2.drawContours(overlay, contours, -1, config.OVERLAY_CONTOUR_COLOR_BGR, config.OVERLAY_CONTOUR_THICKNESS)

    total_pixels = cleaned.shape[0] * cleaned.shape[1]
    water_pixels = int(np.count_nonzero(cleaned))
    flood_extent_pct = round((water_pixels / total_pixels) * 100, 1) if total_pixels > 0 else 0.0

    success, buffer = cv2.imencode(".png", overlay)
    if not success:
        raise ValueError("Failed to encode overlay image.")
    overlay_base64 = base64.b64encode(buffer).decode("utf-8")

    return {
        "flood_extent_pct": flood_extent_pct,
        "risk_rating": _risk_rating(flood_extent_pct),
        "overlay_image_base64": overlay_base64,
        "water_pixels": water_pixels,
        "total_pixels": total_pixels,
        "contour_count": len(contours),
    }


def _risk_rating(extent_pct: float) -> str:
    if extent_pct >= config.RISK_HIGH_THRESHOLD_PCT:
        return "HIGH"
    if extent_pct >= config.RISK_MODERATE_THRESHOLD_PCT:
        return "MODERATE"
    if extent_pct >= config.RISK_LOW_THRESHOLD_PCT:
        return "LOW"
    return "MINIMAL"
```

---

### `backend/app.py`
**Full path:** `project-image-segmentation/backend/app.py`

```python
"""
project-image-segmentation -- standalone Flask app.

Run:
    cd project-image-segmentation
    python backend/app.py
Then open:
    http://localhost:5006
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, send_from_directory

from backend import config
from backend.image_processor import process_flood_image

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_SIZE_MB * 1024 * 1024

config.UPLOADS_TMP_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("project-image-segmentation starting up")
print("=" * 60)


@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "service": "project-image-segmentation"})


@app.route("/api/image-process", methods=["POST"])
def image_process():
    if "image" not in request.files:
        return jsonify({"error": "No 'image' file field in the request."}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    try:
        image_bytes = file.read()
        result = process_flood_image(image_bytes)
        return jsonify(result)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Processing failed: {e}"}), 500


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
```

---

### `scripts/__init__.py`
**Full path:** `project-image-segmentation/scripts/__init__.py`

```python
# Intentionally empty -- makes `scripts` importable as a package.
```

---

### `scripts/validate_segmentation.py`
**Full path:** `project-image-segmentation/scripts/validate_segmentation.py`

```python
"""
validate_segmentation.py

IMPORTANT LIMITATION -- read the note at the top of this document before
trusting this IoU number. There's no real georeferenced drone/satellite
photo + ground-truth mask pair available, so this colorizes a real
Sentinel-1 binary flood mask into a synthetic BGR image, runs the actual
HSV pipeline on it, and compares the recovered mask back against the
mask it was colorized from. This proves internal consistency of the
thresholds, not real-world photo accuracy.

Run:
    cd project-image-segmentation
    python scripts/validate_segmentation.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window

from backend import config
from backend.image_processor import process_flood_image

TEST_YEARS = [2022, 2023, 2024]
WINDOW_SIZE = 400  # pixels, cropped from the center of each year's raster


def _colorize_mask(mask_2d: np.ndarray) -> np.ndarray:
    """Turns a binary water/no-water mask into a plausible-looking BGR
    image, so the real HSV pipeline has color information to work with
    rather than testing directly against the raw mask."""
    h, w = mask_2d.shape
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[mask_2d == 0] = (60, 140, 90)    # BGR -- greenish land tone
    img[mask_2d == 1] = (70, 110, 60)    # BGR -- turbid water tone (matches HSV_TURBID range)
    noise = np.random.randint(-15, 15, img.shape, dtype=np.int16)
    return np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def _iou(pred_mask_bool, true_mask_bool):
    intersection = np.logical_and(pred_mask_bool, true_mask_bool).sum()
    union = np.logical_or(pred_mask_bool, true_mask_bool).sum()
    return float(intersection) / float(union) if union > 0 else 1.0


def main():
    rows = []
    for year in TEST_YEARS:
        filepath = config.FLOOD_EXTENT_DIR / f"WB_flood_{year}.tif"
        if not filepath.exists():
            print(f"SKIPPED {year} -- {filepath} not found.")
            continue

        with rasterio.open(filepath) as ds:
            h, w = ds.height, ds.width
            row_start = max(0, h // 2 - WINDOW_SIZE // 2)
            col_start = max(0, w // 2 - WINDOW_SIZE // 2)
            window = Window(col_start, row_start, WINDOW_SIZE, WINDOW_SIZE)
            band = ds.read(1, window=window, boundless=True, fill_value=0)

        true_mask = (band == 1)
        synthetic_img = _colorize_mask(true_mask.astype(np.uint8))

        success, buffer = cv2.imencode(".png", synthetic_img)
        result = process_flood_image(buffer.tobytes())

        # Re-derive the pixel mask directly for IoU (process_flood_image only
        # returns summary stats + an overlay image, not the raw mask array).
        hsv = cv2.cvtColor(synthetic_img, cv2.COLOR_BGR2HSV)
        mask_clear = cv2.inRange(hsv, np.array(config.HSV_CLEAR_LOWER), np.array(config.HSV_CLEAR_UPPER))
        mask_turbid = cv2.inRange(hsv, np.array(config.HSV_TURBID_LOWER), np.array(config.HSV_TURBID_UPPER))
        mask_dark = cv2.inRange(hsv, np.array(config.HSV_DARK_LOWER), np.array(config.HSV_DARK_UPPER))
        combined = cv2.bitwise_or(cv2.bitwise_or(mask_clear, mask_turbid), mask_dark)
        pred_mask = combined > 0

        iou = _iou(pred_mask, true_mask)

        print(f"{year}: true water%={true_mask.mean()*100:.1f} "
              f"predicted extent%={result['flood_extent_pct']} IoU={iou:.3f}")
        rows.append({
            "year": year,
            "true_water_pct": round(true_mask.mean() * 100, 1),
            "predicted_extent_pct": result["flood_extent_pct"],
            "iou": round(iou, 3),
        })

    if rows:
        config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(config.IOU_RESULTS_CSV, index=False)
        print(f"\nWrote {config.IOU_RESULTS_CSV}")
        print("\nReminder: this IoU reflects algorithm self-consistency on synthetic")
        print("imagery, not real-world drone/satellite photo accuracy. See README.md.")
    else:
        print("\nNo test years found -- check FLOOD_EXTENT_DIR in config.py.")


if __name__ == "__main__":
    main()
```

---

### `frontend/index.html`
**Full path:** `project-image-segmentation/frontend/index.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Flood Image Segmentation</title>
<style>
  :root { --bg:#f5f7fa; --card-bg:#fff; --border:#dfe3ea; --text:#1c2430; --text-muted:#667085;
          --blue:#2563eb; --green:#1a9c5d; --amber:#c98a1a; --red:#c0392b; }
  * { box-sizing: border-box; }
  body { margin:0; font-family:-apple-system,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); padding:24px 16px 60px; }
  .wrap { max-width:640px; margin:0 auto; }
  h1 { font-size:22px; margin-bottom:4px; }
  .subtitle { color:var(--text-muted); font-size:14px; margin-bottom:20px; }
  .card { background:var(--card-bg); border:1px solid var(--border); border-radius:10px; padding:20px; margin-bottom:16px; }
  #dropZone {
    border: 2px dashed var(--border); border-radius:10px; padding:40px 20px; text-align:center;
    color:var(--text-muted); cursor:pointer; transition: border-color 0.15s, background 0.15s;
  }
  #dropZone.dragover { border-color:var(--blue); background:#eff4ff; }
  #dropZone .icon { font-size:32px; margin-bottom:8px; }
  #fileInput { display:none; }
  .result-label { font-size:12px; text-transform:uppercase; letter-spacing:0.04em; color:var(--text-muted); margin-bottom:4px; }
  .result-value { font-size:20px; font-weight:700; margin-bottom:14px; }
  .badge { display:inline-block; padding:4px 12px; border-radius:999px; font-size:13px; font-weight:700; color:white; }
  .badge-HIGH{background:var(--red);} .badge-MODERATE{background:var(--amber);}
  .badge-LOW{background:#2563eb;} .badge-MINIMAL{background:var(--green);}
  img.overlay { width:100%; border-radius:8px; margin-top:10px; border:1px solid var(--border); }
  .status-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--green); margin-right:6px; }
  .status-dot.down { background:var(--red); }
  #serverStatus { font-size:12px; color:var(--text-muted); margin-bottom:20px; }
  .error-box { background:#fdecea; border:1px solid #f3c1bb; color:var(--red); padding:12px 14px; border-radius:8px; font-size:14px; }
  .empty-note { color:var(--text-muted); font-size:13px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Flood Image Segmentation</h1>
  <div class="subtitle">Deterministic OpenCV HSV water detection — no lat/lon, no trained model.</div>
  <div id="serverStatus"><span class="status-dot" id="statusDot"></span><span id="statusText">Checking server…</span></div>

  <div class="card">
    <div id="dropZone">
      <div class="icon">📷</div>
      <div>Drag & drop a drone or satellite image here, or click to select</div>
      <div style="font-size:11px;margin-top:6px;">.jpg, .png, .tif — max 10MB</div>
    </div>
    <input type="file" id="fileInput" accept=".jpg,.jpeg,.png,.tif,.tiff">
  </div>

  <div id="results"></div>
</div>

<script>
  const API_BASE = "";
  const dropZone = document.getElementById("dropZone");
  const fileInput = document.getElementById("fileInput");
  const resultsEl = document.getElementById("results");
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");

  async function checkHealth() {
    try {
      const res = await fetch(`${API_BASE}/api/health`);
      if (!res.ok) throw new Error();
      statusDot.classList.remove("down");
      statusText.textContent = "Server online";
    } catch {
      statusDot.classList.add("down");
      statusText.textContent = "Server unreachable — is backend/app.py running?";
    }
  }

  dropZone.addEventListener("click", () => fileInput.click());
  dropZone.addEventListener("dragover", (e) => { e.preventDefault(); dropZone.classList.add("dragover"); });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) processImage(e.dataTransfer.files[0]);
  });
  fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) processImage(fileInput.files[0]);
  });

  async function processImage(file) {
    resultsEl.innerHTML = `<div class="card"><div class="empty-note">Processing…</div></div>`;

    const formData = new FormData();
    formData.append("image", file);

    try {
      const res = await fetch(`${API_BASE}/api/image-process`, { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        resultsEl.innerHTML = `<div class="card"><div class="error-box">${data.error || "Processing failed."}</div></div>`;
        return;
      }
      resultsEl.innerHTML = `
        <div class="card">
          <div class="result-label">Flood Extent Detected</div>
          <div class="result-value">${data.flood_extent_pct}% &nbsp; <span class="badge badge-${data.risk_rating}">${data.risk_rating}</span></div>
          <div class="result-label">Water Pixels / Total</div>
          <div class="result-value" style="font-size:14px;font-weight:400;">${data.water_pixels.toLocaleString()} / ${data.total_pixels.toLocaleString()} (${data.contour_count} region${data.contour_count === 1 ? "" : "s"} detected)</div>
          <div class="result-label">Annotated Overlay</div>
          <img class="overlay" src="data:image/png;base64,${data.overlay_image_base64}" alt="Segmentation overlay">
        </div>
      `;
    } catch (e) {
      resultsEl.innerHTML = `<div class="card"><div class="error-box">Could not reach the server. Is backend/app.py running on port 5006?</div></div>`;
    }
  }

  checkHealth();
</script>
</body>
</html>
```

---

### `README.md`
**Full path:** `project-image-segmentation/README.md`

```markdown
# project-image-segmentation

Standalone service for Feature 8. No lat/lon, no shared lookups, no ML
model, no dependency on any other project — the most self-contained of
the seven.

## Setup

1. `cp .env.example .env` (default `DATA_LAKE_PATH` is fine unless you moved it)
2. `pip install -r requirements.txt`
3. `python backend/app.py`, open `http://localhost:5006`
4. Optional: `python scripts/validate_segmentation.py` — **read the limitation note at the top of the full-source document before trusting its IoU number.** It validates algorithm self-consistency on synthetic imagery, not real-world photo accuracy.

## Tuning the HSV thresholds

If real uploaded images consistently under- or over-detect water, the
three ranges in `config.py` (`HSV_CLEAR_*`, `HSV_TURBID_*`, `HSV_DARK_*`)
are what to adjust. A quick way to find better values: open a real photo
in an image editor with an HSV color picker, sample a few water pixels
and a few non-water pixels, and narrow/widen the ranges accordingly.

## API contract

`POST /api/image-process` — multipart form, field name `image`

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

`GET /api/health` → `{"status": "ok", "service": "project-image-segmentation"}`

## Status

- [ ] Frontend upload + overlay render correctly for a real test image
- [ ] `validate_segmentation.py` runs and IoU is reasonable (with its limitation understood, not treated as a real-world accuracy claim)
- [ ] HSV thresholds spot-checked against at least one real photo, tuned if needed
- [ ] **READY** once all three above are checked
```

---

## Next

Both md-5 and md-6 are done. Only `project-future-projection` (md-7) is left — it depends on `project-wb-risk-model` being complete and running, since it wraps that model rather than introducing new modeling logic. Send **`generate md-7`** whenever you're ready.
