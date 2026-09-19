// frontend/js/upload.js
// ============================================================
// Drag-and-drop satellite/drone image upload.
// Sends to /api/image-process and displays flood overlay.
// ============================================================

// ── Drag-and-drop handlers ─────────────────────────────────────
function onDragOver(event) {
  event.preventDefault();
  event.stopPropagation();
  document.getElementById("upload-zone").classList.add("drag-over");
}

function onDragLeave(event) {
  document.getElementById("upload-zone").classList.remove("drag-over");
}

function onDrop(event) {
  event.preventDefault();
  event.stopPropagation();
  document.getElementById("upload-zone").classList.remove("drag-over");

  const files = event.dataTransfer.files;
  if (files.length > 0) processUploadedFile(files[0]);
}

function onFileSelect(event) {
  const file = event.target.files[0];
  if (file) processUploadedFile(file);
}

// ── Process uploaded file ──────────────────────────────────────
async function processUploadedFile(file) {
  const ALLOWED = ["image/jpeg", "image/png", "image/tiff"];
  const MAX_MB  = 10;

  // Validate type
  if (!ALLOWED.includes(file.type) && !file.name.match(/\.(tif|tiff)$/i)) {
    alert("Only JPG, PNG, or TIF files are supported.");
    return;
  }

  // Validate size
  if (file.size > MAX_MB * 1024 * 1024) {
    alert(`File too large (${(file.size/1024/1024).toFixed(1)}MB). Max ${MAX_MB}MB.`);
    return;
  }

  // Show loading state
  document.getElementById("upload-result").classList.add("hidden");
  document.getElementById("upload-loading").classList.remove("hidden");

  try {
    const result = await processFloodImage(file, currentLat, currentLon);

    if (result.error) {
      alert(`Image processing failed: ${result.error}`);
      return;
    }

    // ── Display result ────────────────────────────────────────
    const pctDisplay = document.getElementById("flood-pct-display");
    const overlayImg = document.getElementById("overlay-img");

    const pct   = result.flood_area_pct;
    const risk  = result.risk_from_image;
    const color = risk === "HIGH" ? "#f25c5c"
                : risk === "MODERATE" ? "#f5a623"
                : risk === "LOW" ? "#4a8fff"
                : "#3dd68c";

    pctDisplay.innerHTML =
      `<span style="color:${color};font-size:18px;font-weight:700">${pct}%</span>
       <span style="font-size:13px;color:#8b95aa;margin-left:8px">flood extent detected</span><br>
       <span style="font-size:11px;color:${color}">${risk} image risk · ${result.water_pixels.toLocaleString()} water pixels</span>`;

    // Show overlay image (base64 PNG from Flask)
    overlayImg.src = result.overlay_image;
    overlayImg.alt = "Flood detection overlay";

    document.getElementById("upload-result").classList.remove("hidden");

  } catch (err) {
    console.error("Upload failed:", err);
    alert(`Upload failed: ${err.message}. Is Flask running?`);
  } finally {
    document.getElementById("upload-loading").classList.add("hidden");
  }
}
