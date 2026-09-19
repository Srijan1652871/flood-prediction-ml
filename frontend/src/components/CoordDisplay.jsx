// frontend/src/components/CoordDisplay.jsx
import styles from './CoordDisplay.module.css';

export default function CoordDisplay({ lat, lon, onCheck, isLoading }) {
  return (
    <div className={styles.wrap}>
      <div className={styles.coords}>
        <span className={styles.pin}>📍</span>
        <span className={styles.text}>
          {lat.toFixed(4)}°N, {lon.toFixed(4)}°E
        </span>
      </div>
      <button
        className={styles.btn}
        onClick={onCheck}
        disabled={isLoading}
      >
        {isLoading ? (
          <>
            <span className={styles.spinner} />
            Checking...
          </>
        ) : (
          'Check Flood Risk →'
        )}
      </button>
    </div>
  );
}
