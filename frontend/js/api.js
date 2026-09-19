// frontend/js/api.js
// ============================================================
// Centralised API calls to Flask backend.
// All other JS files import functions from here.
// ============================================================

const API_BASE = "http://localhost:5000";

// ── Health check ─────────────────────────────────────────────
async function checkServerHealth() {
  try {
    const resp = await fetch(`${API_BASE}/api/health`, { signal: AbortSignal.timeout(4000) });
    if (resp.ok) {
      document.getElementById("server-status").className = "server-dot online";
      document.getElementById("server-status").title = "Server online";
    } else {
      throw new Error("not ok");
    }
  } catch {
    document.getElementById("server-status").className = "server-dot offline";
    document.getElementById("server-status").title = "Server offline — run: python backend/app.py";
  }
}

// ── Flood risk ────────────────────────────────────────────────
async function fetchFloodRisk(lat, lon) {
  const resp = await fetch(
    `${API_BASE}/api/flood-risk?lat=${lat}&lon=${lon}`,
    { signal: AbortSignal.timeout(12000) }
  );
  if (!resp.ok) throw new Error(`Risk API error: ${resp.status}`);
  return resp.json();
}

// ── Flood proneness ───────────────────────────────────────────
async function fetchFloodProneness(lat, lon) {
  const resp = await fetch(
    `${API_BASE}/api/flood-proneness?lat=${lat}&lon=${lon}`,
    { signal: AbortSignal.timeout(12000) }
  );
  if (!resp.ok) throw new Error(`Proneness API error: ${resp.status}`);
  return resp.json();
}

// ── Rainfall history ──────────────────────────────────────────
async function fetchRainfallHistory(lat, lon) {
  const resp = await fetch(
    `${API_BASE}/api/rainfall-history?lat=${lat}&lon=${lon}`,
    { signal: AbortSignal.timeout(15000) }
  );
  if (!resp.ok) throw new Error(`Rainfall API error: ${resp.status}`);
  return resp.json();
}

// ── WB GeoJSON (lazy load) ────────────────────────────────────
async function fetchWBGeoJSON(year, month) {
  const resp = await fetch(
    `${API_BASE}/api/wb-geojson/${year}/${month}`,
    { signal: AbortSignal.timeout(8000) }
  );
  if (!resp.ok) throw new Error(`GeoJSON not found: ${year}-${month}`);
  return resp.json();
}

// ── Image processing ──────────────────────────────────────────
async function processFloodImage(file, lat, lon) {
  const formData = new FormData();
  formData.append("image", file);
  formData.append("lat", lat || 0);
  formData.append("lon", lon || 0);

  const resp = await fetch(`${API_BASE}/api/image-process`, {
    method: "POST",
    body: formData,
    signal: AbortSignal.timeout(30000),
  });
  if (!resp.ok) throw new Error(`Image API error: ${resp.status}`);
  return resp.json();
}

// ── Check server on load ──────────────────────────────────────
window.addEventListener("load", () => {
  checkServerHealth();
  setInterval(checkServerHealth, 30000);   // re-check every 30s
});
