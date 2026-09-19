// frontend/src/components/WBModelCard.jsx
import styles from './WBModelCard.module.css';

export default function WBModelCard({ prediction, district }) {
  if (!prediction) return null;

  const pct     = (prediction.flood_probability * 100).toFixed(0);
  const flooded = prediction.flood_predicted;
  const color   = flooded ? '#f25c5c' : '#3dd68c';
  const icon    = flooded ? '⚠️' : '✅';

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <span className={styles.badge}>Model 3</span>
        <span className={styles.title}>WB District Temporal Prediction</span>
      </div>

      <div className={styles.result}>
        <span className={styles.icon}>{icon}</span>
        <span className={styles.status} style={{ color }}>
          {flooded ? 'Flood Predicted' : 'No Flood Predicted'}
        </span>
      </div>

      <div className={styles.meta}>
        Probability: <strong>{pct}%</strong> · {district} · Month {prediction.month}
      </div>
    </div>
  );
}
