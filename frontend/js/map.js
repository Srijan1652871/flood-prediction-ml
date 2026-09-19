// frontend/js/map.js
// ============================================================
// Leaflet map initialisation, layer controls, pin placement.
// ============================================================

// ── State ─────────────────────────────────────────────────────
let map, currentPin;
let districtLayer   = null;
let historyLayer    = null;
let catchmentLayer  = null;
let currentLat      = null;
let currentLon      = null;

const layerState = {
  districts:  true,
  history:    false,
  catchments: false,
};

// ── Initialise Leaflet map ────────────────────────────────────
function initMap() {
  map = L.map("map", {
    center:    [23.5, 87.5],   // centred on West Bengal
    zoom:      7,
    zoomControl: true,
  });

  // OpenStreetMap tiles (free, no key needed)
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap contributors",
    maxZoom: 18,
  }).addTo(map);

  // Click to pin
  map.on("click", (e) => {
    placePin(e.latlng.lat, e.latlng.lng);
  });

  // Load startup GeoJSON layer (Sep 2024 — best flood example)
  loadDistrictLayer(2024, 9);

  // Geocoder search
  initSearch();
}

// ── Place pin ─────────────────────────────────────────────────
function placePin(lat, lon) {
  currentLat = lat;
  currentLon = lon;

  if (currentPin) map.removeLayer(currentPin);

  currentPin = L.marker([lat, lon], {
    icon: L.divIcon({
      className: "custom-pin",
      html: `<div style="
        background:#f25c5c; width:14px; height:14px;
        border-radius:50%; border:2px solid white;
        box-shadow:0 2px 8px rgba(0,0,0,0.5);">
      </div>`,
      iconAnchor: [7, 7],
    }),
  }).addTo(map);

  // Update coordinate display
  const coordText = document.getElementById("coord-text");
  coordText.textContent = `📍 ${lat.toFixed(4)}°N, ${lon.toFixed(4)}°E`;

  // Show check button
  const checkBtn = document.getElementById("check-btn");
  const coordDiv = document.getElementById("coord-display");
  coordDiv.classList.remove("hidden");
  checkBtn.classList.remove("hidden");
  checkBtn.disabled = false;
}

// ── Load WB district GeoJSON layer ───────────────────────────
async function loadDistrictLayer(year, month) {
  if (districtLayer) {
    map.removeLayer(districtLayer);
    districtLayer = null;
  }

  try {
    const data = await fetchWBGeoJSON(year, month);

    districtLayer = L.geoJSON(data, {
      style: (feature) => ({
        fillColor:   feature.properties.flood === 1 ? "#f25c5c" : "#3dd68c",
        fillOpacity: 0.3,
        color:       "rgba(255,255,255,0.4)",
        weight:      1,
      }),
      onEachFeature: (feature, layer) => {
        const p = feature.properties;
        const status = p.flood === 1 ? "🔴 Flooded" : "🟢 Safe";
        const note   = p.notes ? `<br><small>${p.notes}</small>` : "";

        layer.bindTooltip(
          `<strong>${p.district}</strong><br>${status}${note}`,
          { sticky: true, className: "map-tooltip" }
        );

        layer.on("click", (e) => {
          // Clicking a district pins it
          L.DomEvent.stopPropagation(e);
          const bounds  = layer.getBounds();
          const center  = bounds.getCenter();
          placePin(center.lat, center.lng);
        });
      },
    });

    if (layerState.districts) districtLayer.addTo(map);

  } catch (err) {
    console.warn(`GeoJSON load failed (${year}-${month}):`, err.message);
  }
}

// ── Load IFI flood history polygon layer ─────────────────────
async function loadHistoryLayer() {
  // Served by Flask as a pre-converted GeoJSON file
  // Place the converted shapefile at frontend/data/flood_history.geojson
  // Convert with: python scripts/convert_ifi_to_geojson.py
  try {
    const resp = await fetch("data/flood_history.geojson");
    if (!resp.ok) return;
    const data = await resp.json();

    historyLayer = L.geoJSON(data, {
      style: {
        fillColor:   "#f5a623",
        fillOpacity: 0.15,
        color:       "#f5a623",
        weight:      1,
        dashArray:   "4 4",
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties;
        layer.bindTooltip(
          `Historic flood · ${p.state || "India"}<br>
           Cause: ${p.main_cause || "—"}`,
          { sticky: true }
        );
      },
    });

    if (layerState.history) historyLayer.addTo(map);

  } catch (err) {
    console.warn("History layer failed:", err.message);
  }
}

// ── Toggle layers ─────────────────────────────────────────────
function toggleLayer(name, btn) {
  layerState[name] = !layerState[name];
  btn.classList.toggle("active", layerState[name]);

  const layerMap = {
    districts:  districtLayer,
    history:    historyLayer,
    catchments: catchmentLayer,
  };

  const layer = layerMap[name];
  if (!layer) {
    // Load on first toggle
    if (name === "history")   loadHistoryLayer();
    return;
  }

  if (layerState[name]) {
    layer.addTo(map);
  } else {
    map.removeLayer(layer);
  }
}

// ── Year/month dropdown change ────────────────────────────────
function onTimeChange() {
  const year  = parseInt(document.getElementById("year-select").value);
  const month = parseInt(document.getElementById("month-select").value);
  loadDistrictLayer(year, month);
}

// ── Geocoder search ───────────────────────────────────────────
function initSearch() {
  const input    = document.getElementById("search-input");
  const dropdown = document.getElementById("search-results");
  let debounceTimer;

  input.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    const q = input.value.trim();
    if (q.length < 3) { dropdown.classList.add("hidden"); return; }

    debounceTimer = setTimeout(async () => {
      try {
        const url  = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q)}&format=json&limit=5&countrycodes=in`;
        const resp = await fetch(url, { headers: { "Accept-Language": "en" } });
        const data = await resp.json();

        dropdown.innerHTML = "";
        if (!data.length) { dropdown.classList.add("hidden"); return; }

        data.forEach(place => {
          const item = document.createElement("div");
          item.className   = "search-item";
          item.textContent = place.display_name;
          item.onclick = () => {
            const lat = parseFloat(place.lat);
            const lon = parseFloat(place.lon);
            map.flyTo([lat, lon], 10, { duration: 1.2 });
            placePin(lat, lon);
            input.value = place.display_name.split(",")[0];
            dropdown.classList.add("hidden");
          };
          dropdown.appendChild(item);
        });

        dropdown.classList.remove("hidden");
      } catch (err) {
        console.warn("Search failed:", err.message);
      }
    }, 400);
  });

  // Close dropdown on click outside
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-bar-wrapper")) {
      dropdown.classList.add("hidden");
    }
  });
}

// ── Init on DOM ready ─────────────────────────────────────────
document.addEventListener("DOMContentLoaded", initMap);
