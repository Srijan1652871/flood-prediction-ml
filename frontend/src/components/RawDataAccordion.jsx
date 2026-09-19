// frontend/src/components/RawDataAccordion.jsx
import { useState } from 'react';
import styles from './RawDataAccordion.module.css';

export default function RawDataAccordion({ riskData, pronData }) {
  const [open, setOpen] = useState(false);

  if (!riskData) return null;

  const fields = [
    ['Elevation',     `${riskData.elevation_m}m`],
    ['Clay content',  `${riskData.clay_pct}%`],
    ['Soil moisture', `${(riskData.soil_moisture * 100).toFixed(0)}% saturated`],
    ['Current rain',  `${riskData.current_rain_mm}mm`],
    ['24h forecast',  `${riskData.forecast_rain_24h_mm}mm`],
    ['Pressure',      `${riskData.pressure_hpa}hPa`],
    ['R-factor',      `${riskData.rfactor}`],
    ['DFSI score',    `${pronData?.dfsi_score ?? '—'}`],
    ['Hist. events',  `${pronData?.historical_flood_events_in_state ?? '—'} in state`],
    ['Fatalities',    `${pronData?.total_fatalities ?? '—'} historical`],
    ['Data source',   riskData.data_source],
  ];

  return (
    <div className={styles.accordion}>
      <button className={styles.summary} onClick={() => setOpen(!open)}>
        <span className={styles.summaryText}>View raw input values</span>
        <span className={`${styles.chevron} ${open ? styles.open : ''}`}>▾</span>
      </button>

      {open && (
        <div className={styles.content}>
          {fields.map(([key, val]) => (
            <div key={key} className={styles.row}>
              <span className={styles.key}>{key}</span>
              <span className={styles.val}>{val}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
