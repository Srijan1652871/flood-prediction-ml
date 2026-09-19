// frontend/src/components/MapSection.jsx
// ============================================================
// Manages the Leaflet map. Exposes onPinPlaced callback.
// All map logic is self-contained here using useEffect/useRef.
// ============================================================

import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { fetchWBGeoJSON } from '../api/floodApi';
import SearchBar from './SearchBar';
import LayerControls from './LayerControls';
import TimeControls from './TimeControls';
import CoordDisplay from './CoordDisplay';
import styles from './MapSection.module.css';

export default function MapSection({ onPinPlaced, onCheckRisk, isLoading }) {
  const mapRef        = useRef(null);
  const mapInstance   = useRef(null);
  const pinMarker     = useRef(null);
  const districtLayer = useRef(null);
  const historyLayer  = useRef(null);

  const [layerState, setLayerState] = useState({ districts: true, history: false });
  const layerStateRef = useRef({ districts: true, history: false }); // ref for async callbacks

  const [pinnedCoords, setPinnedCoords] = useState(null);

  // ── Init Leaflet map ──────────────────────────────────────
  useEffect(() => {
    if (mapInstance.current) return;

    const map = L.map(mapRef.current, {
      center:      [23.5, 87.5],
      zoom:        7,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map);

    map.on('click', (e) => {
      placePin(e.latlng.lat, e.latlng.lng, map);
    });

    mapInstance.current = map;
    loadDistrictLayer(2024, 9, map);

    return () => {
      map.remove();
      mapInstance.current = null;
    };
  }, []);

  // ── Place pin ─────────────────────────────────────────────
  function placePin(lat, lon, map = mapInstance.current) {
    if (!map) return;
    if (pinMarker.current) map.removeLayer(pinMarker.current);

    pinMarker.current = L.marker([lat, lon], {
      icon: L.divIcon({
        className: '',
        html: `<div style="
          width:16px;height:16px;border-radius:50%;
          background:#f25c5c;border:2px solid white;
          box-shadow:0 2px 12px rgba(242,92,92,0.6);
          animation:pinPop 0.3s ease;
        "></div>`,
        iconAnchor: [8, 8],
      }),
    }).addTo(map);

    setPinnedCoords({ lat, lon });
    onPinPlaced(lat, lon);
  }

  // ── Load WB district GeoJSON ──────────────────────────────
  async function loadDistrictLayer(year, month, map = mapInstance.current) {
    if (!map) return;
    if (districtLayer.current) {
      map.removeLayer(districtLayer.current);
      districtLayer.current = null;
    }

    try {
      const data = await fetchWBGeoJSON(year, month);
      const layer = L.geoJSON(data, {
        style: (feature) => ({
          fillColor:   feature.properties.flood === 1 ? '#f25c5c' : '#3dd68c',
          fillOpacity: 0.3,
          color:       'rgba(255,255,255,0.4)',
          weight:      1,
        }),
        onEachFeature: (feature, layer) => {
          const p      = feature.properties;
          const status = p.flood === 1 ? '🔴 Flooded' : '🟢 Safe';
          const note   = p.notes ? `<br><small>${p.notes}</small>` : '';
          layer.bindTooltip(
            `<strong>${p.district}</strong><br>${status}${note}`,
            { sticky: true }
          );
          layer.on('click', (e) => {
            L.DomEvent.stopPropagation(e);
            const center = layer.getBounds().getCenter();
            placePin(center.lat, center.lng, map);
          });
        },
      });

      districtLayer.current = layer;
      if (layerStateRef.current.districts) layer.addTo(map);
    } catch (err) {
      console.warn('GeoJSON load failed:', err.message);
    }
  }

  // ── Load flood history ────────────────────────────────────
  async function loadHistoryLayer(map = mapInstance.current) {
    if (!map || historyLayer.current) return;
    try {
      const resp = await fetch('/data/flood_history.geojson');
      if (!resp.ok) return;
      const data = await resp.json();
      historyLayer.current = L.geoJSON(data, {
        style: {
          fillColor: '#f5a623', fillOpacity: 0.15,
          color: '#f5a623', weight: 1, dashArray: '4 4',
        },
        onEachFeature: (feature, layer) => {
          const p = feature.properties;
          layer.bindTooltip(
            `Historic flood · ${p.state || 'India'}<br>Cause: ${p.main_cause || '—'}`,
            { sticky: true }
          );
        },
      });
      if (layerStateRef.current.history) historyLayer.current.addTo(map);
    } catch (err) {
      console.warn('History layer failed:', err.message);
    }
  }

  // ── Toggle layers ─────────────────────────────────────────
  function handleToggleLayer(name) {
    const map = mapInstance.current;
    if (!map) return;

    const newVal = !layerStateRef.current[name];
    layerStateRef.current[name] = newVal;
    setLayerState(prev => ({ ...prev, [name]: newVal })); // trigger re-render for button UI

    if (name === 'districts') {
      if (districtLayer.current) {
        newVal ? districtLayer.current.addTo(map) : map.removeLayer(districtLayer.current);
      }
    }
    if (name === 'history') {
      if (!historyLayer.current) { loadHistoryLayer(map); return; }
      newVal ? historyLayer.current.addTo(map) : map.removeLayer(historyLayer.current);
    }
  }

  // ── Year/month change ─────────────────────────────────────
  function handleTimeChange(year, month) {
    loadDistrictLayer(year, month);
  }

  // ── Fly to search result ──────────────────────────────────
  function handleSearchSelect(lat, lon) {
    const map = mapInstance.current;
    if (!map) return;
    map.flyTo([lat, lon], 10, { duration: 1.2 });
    placePin(lat, lon, map);
  }

  return (
    <div className={styles.section}>
      <div ref={mapRef} className={styles.map} />

      <SearchBar onSelect={handleSearchSelect} />

      <LayerControls
        layerState={layerState}
        onToggle={handleToggleLayer}
      />

      <TimeControls onChange={handleTimeChange} />

      {pinnedCoords && (
        <CoordDisplay
          lat={pinnedCoords.lat}
          lon={pinnedCoords.lon}
          onCheck={onCheckRisk}
          isLoading={isLoading}
        />
      )}
    </div>
  );
}
