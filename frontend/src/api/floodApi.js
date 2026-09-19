// frontend/src/api/floodApi.js
// ============================================================
// Centralised API calls to Flask backend.
// Mirrors the logic from the original js/api.js exactly.
// ============================================================

const API_BASE = '/api';   // Vite proxy forwards /api → Flask :5000

// ── Health check ─────────────────────────────────────────────
export async function checkServerHealth() {
  const resp = await fetch(`${API_BASE}/health`, {
    signal: AbortSignal.timeout(4000),
  });
  if (!resp.ok) throw new Error('Server offline');
  return resp.json();
}

// ── Flood risk ────────────────────────────────────────────────
export async function fetchFloodRisk(lat, lon, mode = 'current', yearsAhead = 1) {
  const resp = await fetch(
    `${API_BASE}/flood-risk?lat=${lat}&lon=${lon}&mode=${mode}&years_ahead=${yearsAhead}`,
    { signal: AbortSignal.timeout(20000) }
  );
  if (!resp.ok) throw new Error(`Risk API error: ${resp.status}`);
  return resp.json();
}

// ── Flood proneness ───────────────────────────────────────────
export async function fetchFloodProneness(lat, lon) {
  const resp = await fetch(
    `${API_BASE}/flood-proneness?lat=${lat}&lon=${lon}`,
    { signal: AbortSignal.timeout(20000) }
  );
  if (!resp.ok) throw new Error(`Proneness API error: ${resp.status}`);
  return resp.json();
}

// ── Rainfall history ──────────────────────────────────────────
export async function fetchRainfallHistory(lat, lon) {
  const resp = await fetch(
    `${API_BASE}/rainfall-history?lat=${lat}&lon=${lon}`,
    { signal: AbortSignal.timeout(30000) }
  );
  if (!resp.ok) throw new Error(`Rainfall API error: ${resp.status}`);
  return resp.json();
}

// ── WB GeoJSON ────────────────────────────────────────────────
export async function fetchWBGeoJSON(year, month) {
  const resp = await fetch(
    `${API_BASE}/wb-geojson/${year}/${month}`,
    { signal: AbortSignal.timeout(10000) }
  );
  if (!resp.ok) throw new Error(`GeoJSON not found: ${year}-${month}`);
  return resp.json();
}

// ── Image processing ──────────────────────────────────────────
export async function processFloodImage(file, lat, lon) {
  const formData = new FormData();
  formData.append('image', file);
  formData.append('lat', lat || 0);
  formData.append('lon', lon || 0);

  const resp = await fetch(`${API_BASE}/image-process`, {
    method: 'POST',
    body: formData,
    signal: AbortSignal.timeout(30000),
  });
  if (!resp.ok) throw new Error(`Image API error: ${resp.status}`);
  return resp.json();
}
