// frontend/src/components/FactorBars.jsx
import { useEffect, useState } from 'react';
import styles from './FactorBars.module.css';

const FACTORS = [
  { key: 'terrain', label: 'Terrain Proneness',    max: 40, barClass: 'amber',  icon: '⛰️' },
  { key: 'hydro',   label: 'Hydrological Load',    max: 40, barClass: 'blue',   icon: '💧' },
  { key: 'atm',     label: 'Atmospheric Trigger',  max: 20, barClass: 'purple', icon: '🌧️' },
];

export default function FactorBars({ 
  terrainScore, 
  hydroScore, 
  atmScore, 
  satelliteScore,
  satelliteDataAvailable,
  satelliteInfo,
  isModelDerived 
}) {
  const [animated, setAnimated] = useState(false);
  const scores = { terrain: terrainScore, hydro: hydroScore, atm: atmScore, sat: satelliteScore };

  const factors = [
    { key: 'terrain', label: 'Terrain Proneness',    max: satelliteDataAvailable ? 30 : 40, barClass: 'amber',  icon: '⛰️' },
    { key: 'hydro',   label: 'Hydrological Load',    max: satelliteDataAvailable ? 35 : 40, barClass: 'blue',   icon: '💧' },
    { key: 'atm',     label: 'Atmospheric Trigger',  max: satelliteDataAvailable ? 15 : 20, barClass: 'purple', icon: '🌧️' },
  ];

  if (satelliteDataAvailable) {
    factors.push({ 
      key: 'sat', 
      label: 'Satellite Flood Extent', 
      max: 20, 
      barClass: 'teal', 
      icon: '🛰️',
      subtext: `${satelliteInfo?.flood_extent_pct}% of area flooded (${satelliteInfo?.source})`
    });
  }

  useEffect(() => {
    setAnimated(false);
    const timer = setTimeout(() => setAnimated(true), 80);
    return () => clearTimeout(timer);
  }, [terrainScore, hydroScore, atmScore, satelliteScore]);

  return (
    <div className={styles.block}>
      <div className={styles.title}>
        Contributing Factors
        <span className={`${styles.badge} ${isModelDerived ? styles.badgeModel : styles.badgeEst}`}>
          {isModelDerived ? 'Model-derived' : 'Estimated'}
        </span>
      </div>

      {factors.map(({ key, label, max, barClass, icon, subtext }) => {
        const val = Math.round(scores[key] || 0);
        const pct = Math.min((val / max) * 100, 100);
        return (
          <div key={key} className={styles.row}>
            <div className={styles.labelRow}>
              <span className={styles.labelText}>
                <span className={styles.factorIcon}>{icon}</span>
                {label}
              </span>
              <span className={styles.val}>{val}/{max}</span>
            </div>
            <div className={styles.track}>
              <div
                className={`${styles.fill} ${styles[barClass]}`}
                style={{ width: animated ? `${pct}%` : '0%' }}
              />
            </div>
            {subtext && <div style={{ fontSize: '10px', color: 'var(--ink3)', marginTop: '2px' }}>{subtext}</div>}
          </div>
        );
      })}
    </div>
  );
}
