// frontend/src/components/LayerControls.jsx
// Bug 5 fix: derive active state from parent prop instead of maintaining
// a duplicate local state that could desync from the actual map layer state.
import styles from './LayerControls.module.css';

const LAYERS = [
  { key: 'districts', label: '🗺', title: 'WB Districts' },
  { key: 'history',   label: '📜', title: 'Flood History' },
];

export default function LayerControls({ layerState, onToggle }) {
  return (
    <div className={styles.group}>
      {LAYERS.map(({ key, label, title }) => (
        <button
          key={key}
          className={`${styles.btn} ${layerState[key] ? styles.active : ''}`}
          onClick={() => onToggle(key)}
          title={title}
        >
          <span className={styles.icon}>{label}</span>
          <span className={styles.label}>{title}</span>
        </button>
      ))}
    </div>
  );
}
