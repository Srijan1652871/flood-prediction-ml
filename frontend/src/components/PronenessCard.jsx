// frontend/src/components/PronenessCard.jsx
import styles from './PronenessCard.module.css';

function pronenessColor(label) {
  if (label === 'HIGHLY PRONE')     return '#f25c5c';
  if (label === 'MODERATELY PRONE') return '#f5a623';
  return '#3dd68c';
}

function pronenessIcon(label) {
  if (label === 'HIGHLY PRONE')     return '🔴';
  if (label === 'MODERATELY PRONE') return '🟡';
  return '🟢';
}

export default function PronenessCard({ pronenessLabel, recommendation, dfsiScore }) {
  const color = pronenessColor(pronenessLabel);
  const icon  = pronenessIcon(pronenessLabel);

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <span className={styles.headerLabel}>Long-Term Vulnerability</span>
        {dfsiScore != null && (
          <span className={styles.dfsi}>DFSI: {dfsiScore}</span>
        )}
      </div>

      <div className={styles.valueRow}>
        <span className={styles.icon}>{icon}</span>
        <span className={styles.value} style={{ color }}>{pronenessLabel}</span>
      </div>

      {recommendation && (
        <div className={styles.detail}>{recommendation}</div>
      )}
    </div>
  );
}
