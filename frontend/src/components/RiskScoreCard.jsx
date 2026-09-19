// frontend/src/components/RiskScoreCard.jsx
import { useEffect, useState } from 'react';
import styles from './RiskScoreCard.module.css';

function scoreColor(score) {
  if (score >= 60) return '#f25c5c';
  if (score >= 35) return '#f5a623';
  return '#3dd68c';
}

function scoreLabel(score) {
  if (score >= 60) return 'HIGH';
  if (score >= 35) return 'MODERATE';
  return 'LOW';
}

export default function RiskScoreCard({ 
  riskScore, riskLabel, alertMessage,
  mode, setMode, yearsAhead, setYearsAhead, onCheckRisk 
}) {
  const [display, setDisplay] = useState(0);
  const color = scoreColor(riskScore);
  const label = riskLabel || scoreLabel(riskScore);

  // Animate count-up
  useEffect(() => {
    setDisplay(0);
    const target = riskScore;
    const duration = 800;
    const start = performance.now();

    function step(now) {
      const elapsed = now - start;
      const progress = Math.min(elapsed / duration, 1);
      // Ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(target * eased));
      if (progress < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }, [riskScore]);

  // Ring progress (score out of 100)
  const circumference = 2 * Math.PI * 54;
  const offset = circumference - (riskScore / 100) * circumference;

  return (
    <div className={styles.card}>
      <div className={styles.modeToggle}>
        <button 
          className={`${styles.modeBtn} ${mode === 'current' ? styles.active : ''}`}
          onClick={() => setMode('current')}
        >
          Current Risk
        </button>
        <button 
          className={`${styles.modeBtn} ${mode === 'future' ? styles.active : ''}`}
          onClick={() => setMode('future')}
        >
          Future Mode
        </button>
      </div>

      <div className={styles.ringWrap}>
        <svg className={styles.ring} viewBox="0 0 120 120">
          <circle
            className={styles.ringBg}
            cx="60" cy="60" r="54"
            fill="none"
            strokeWidth="6"
          />
          <circle
            className={styles.ringFill}
            cx="60" cy="60" r="54"
            fill="none"
            strokeWidth="6"
            stroke={color}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            transform="rotate(-90 60 60)"
          />
        </svg>
        <div className={styles.scoreInner}>
          <div className={styles.score} style={{ color }}>{display}</div>
          <div className={styles.outOf}>/100</div>
        </div>
      </div>

      <div className={styles.labelWrap}>
        <span className={styles.label} style={{ color }}>
          {label} RISK
        </span>
      </div>

      {mode === 'future' && (
        <div className={styles.yearsToggle}>
          {[1, 2, 3].map(y => (
            <button
              key={y}
              className={`${styles.yearBtn} ${yearsAhead === y ? styles.active : ''}`}
              onClick={() => setYearsAhead(y)}
            >
              +{y} Year{y > 1 ? 's' : ''}
            </button>
          ))}
        </div>
      )}

      {alertMessage && (
        <div className={styles.alert}>{alertMessage}</div>
      )}
    </div>
  );
}
