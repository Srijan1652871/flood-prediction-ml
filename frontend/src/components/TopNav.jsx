// frontend/src/components/TopNav.jsx
import styles from './TopNav.module.css';

export default function TopNav({ serverOnline }) {
  const statusClass =
    serverOnline === null ? styles.checking :
    serverOnline           ? styles.online   : styles.offline;

  const statusLabel =
    serverOnline === null ? 'Checking...' :
    serverOnline           ? 'Server Online' : 'Server Offline — run: python backend/app.py';

  return (
    <nav className={styles.nav}>
      <div className={styles.brand}>
        <span className={styles.brandIcon}>🌊</span>
        <span className={styles.brandName}>FloodWatch India</span>
      </div>

      <div className={styles.meta}>
        IoT &amp; Image Processing Based Flood Prediction System
      </div>

      <div className={`${styles.statusPill} ${statusClass}`} title={statusLabel}>
        <span className={styles.dot} />
        <span className={styles.statusText}>
          {serverOnline === null ? 'Connecting' : serverOnline ? 'LIVE' : 'OFFLINE'}
        </span>
      </div>
    </nav>
  );
}
