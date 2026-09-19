// frontend/js/results.js
// ============================================================
// Handles "Check Flood Risk" button click.
// Calls /api/flood-risk and /api/flood-proneness in parallel.
// Renders results panel with score, bars, proneness.
// ============================================================

// ── Show/hide panel states ────────────────────────────────────
function showLoading() {
  document.getElementById("panel-default").classList.add("hidden");
  document.getElementById("panel-loading").classList.remove("hidden");
  document.getElementById("panel-results").classList.add("hidden");
  document.getElementById("panel-error").classList.add("hidden");
}

function showResults() {
  document.getElementById("panel-loading").classList.add("hidden");
  document.getElementById("panel-results").classList.remove("hidden");
}

function showError(msg) {
  document.getElementById("panel-loading").classList.add("hidden");
  document.getElementById("panel-error").classList.remove("hidden");
  document.getElementById("error-msg").textContent = msg;
}

// ── Animate a progress bar ─────────────────────────────────────
function animateBar(barId, value, maxVal, label) {
  const bar    = document.getElementById(barId);
  const pct    = Math.min((value / maxVal) * 100, 100);
  // Small delay so CSS transition fires
  setTimeout(() => { bar.style.width = pct + "%"; }, 50);
}

// ── Score to colour ────────────────────────────────────────────
function scoreColor(score) {
  if (score >= 60) return "#f25c5c";
  if (score >= 35) return "#f5a623";
  return "#3dd68c";
}

// ── Proneness to colour ────────────────────────────────────────
function pronessColor(label) {
  if (label === "HIGHLY PRONE")     return "#f25c5c";
  if (label === "MODERATELY PRONE") return "#f5a623";
  return "#3dd68c";
}

// ── Render raw data section ────────────────────────────────────
function renderRawData(risk, pron) {
  const container = document.getElementById("raw-data-content");
  const fields = [
    ["Elevation",      `${risk.elevation_m}m`],
    ["Clay content",   `${risk.clay_pct}%`],
    ["Soil moisture",  `${(risk.soil_moisture * 100).toFixed(0)}% saturated`],
    ["Current rain",   `${risk.current_rain_mm}mm`],
    ["24h forecast",   `${risk.forecast_rain_24h_mm}mm`],
    ["Pressure",       `${risk.pressure_hpa}hPa`],
    ["R-factor",       `${risk.rfactor}`],
    ["DFSI score",     `${pron.dfsi_score}`],
    ["Hist. events",   `${pron.historical_flood_events_in_state} in state`],
    ["Fatalities",     `${pron.total_fatalities} historical`],
    ["Data source",    risk.data_source],
  ];
  container.innerHTML = fields
    .map(([k, v]) => `<div><span style="color:#4a5468;min-width:130px;display:inline-block">${k}:</span> ${v}</div>`)
    .join("");
}

// ── Main check function (called by "Check Flood Risk" button) ──
async function runRiskCheck() {
  if (currentLat === null || currentLon === null) return;

  const btn = document.getElementById("check-btn");
  btn.disabled  = true;
  btn.textContent = "Checking...";

  showLoading();

  try {
    // Call both APIs simultaneously
    const [risk, pron] = await Promise.all([
      fetchFloodRisk(currentLat, currentLon),
      fetchFloodProneness(currentLat, currentLon),
    ]);

    // ── Location ──────────────────────────────────────────────
    document.getElementById("result-district").textContent =
      `${risk.district || "—"}, ${risk.state || "—"}`;
    document.getElementById("result-coords").textContent =
      `${currentLat.toFixed(4)}°N, ${currentLon.toFixed(4)}°E`;

    // ── Risk score ────────────────────────────────────────────
    const scoreEl = document.getElementById("risk-score");
    const labelEl = document.getElementById("risk-label");
    const alertEl = document.getElementById("alert-msg");

    scoreEl.textContent  = risk.risk_score;
    scoreEl.style.color  = scoreColor(risk.risk_score);
    labelEl.textContent  = risk.risk_label + " RISK";
    alertEl.textContent  = risk.alert_message || "";

    // ── Factor bars (animate after small delay) ───────────────
    // Reset first
    ["terrain-bar","hydro-bar","atm-bar"].forEach(id => {
      document.getElementById(id).style.width = "0%";
    });

    setTimeout(() => {
      animateBar("terrain-bar", risk.terrain_score, 40);
      animateBar("hydro-bar",   risk.hydro_score,   40);
      animateBar("atm-bar",     risk.atm_score,     20);
    }, 100);

    document.getElementById("terrain-val").textContent =
      `${Math.round(risk.terrain_score)}/40`;
    document.getElementById("hydro-val").textContent =
      `${Math.round(risk.hydro_score)}/40`;
    document.getElementById("atm-val").textContent =
      `${Math.round(risk.atm_score)}/20`;

    // ── Proneness ─────────────────────────────────────────────
    const proneEl  = document.getElementById("prone-label");
    const proneDetail = document.getElementById("prone-detail");
    proneEl.textContent    = pron.proneness_label;
    proneEl.style.color    = pronessColor(pron.proneness_label);
    proneDetail.textContent = pron.recommendation || "";

    // ── WB sub-model ──────────────────────────────────────────
    const wbBlock = document.getElementById("wb-block");
    const wbResult = document.getElementById("wb-result");
    if (risk.wb_district_prediction) {
      const wb  = risk.wb_district_prediction;
      const pct = (wb.flood_probability * 100).toFixed(0);
      wbResult.innerHTML =
        `District model: <strong style="color:${wb.flood_predicted ? '#f25c5c' : '#3dd68c'}">
          ${wb.flood_predicted ? "Flood predicted" : "No flood predicted"}
        </strong><br>
        <span style="font-size:11px;color:#4a5468">Probability: ${pct}% · ${risk.district} · Month ${wb.month}</span>`;
      wbBlock.classList.remove("hidden");
    } else {
      wbBlock.classList.add("hidden");
    }

    // ── Raw data ──────────────────────────────────────────────
    renderRawData(risk, pron);

    showResults();

    // ── Trigger rainfall chart ─────────────────────────────────
    loadRainfallChart(currentLat, currentLon);

  } catch (err) {
    showError(err.message || "Could not connect to server.");
    console.error("Risk check failed:", err);
  } finally {
    btn.disabled    = false;
    btn.textContent = "Check Flood Risk →";
  }
}
