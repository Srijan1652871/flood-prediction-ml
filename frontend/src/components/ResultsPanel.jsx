// frontend/src/components/ResultsPanel.jsx
import styles from './ResultsPanel.module.css';
import RiskScoreCard from './RiskScoreCard';
import FactorBars from './FactorBars';
import PronenessCard from './PronenessCard';
import WBModelCard from './WBModelCard';
import RawDataAccordion from './RawDataAccordion';
import RainfallChart from './RainfallChart';
import ImageUpload from './ImageUpload';

export default function ResultsPanel({ 
  state, error, riskData, pronData, lat, lon,
  mode, setMode, yearsAhead, setYearsAhead, onCheckRisk
}) {
  if (state === 'default') {
    return (
      <div className={styles.panel}>
        <div className={styles.centerBox}>
          <div className={styles.icon}>🗺️</div>
          <div className={styles.title}>Pin a location</div>
          <div className={styles.sub}>
            Click anywhere on the map, then click "Check Flood Risk" to see the real-time risk assessment.
          </div>
        </div>
      </div>
    );
  }

  if (state === 'loading') {
    return (
      <div className={styles.panel}>
        <div className={styles.centerBox}>
          <span className={styles.spinner} />
          <div className={styles.loadingText}>Fetching risk data...</div>
        </div>
      </div>
    );
  }

  if (state === 'error') {
    return (
      <div className={styles.panel}>
        <div className={styles.centerBox}>
          <div className={styles.icon}>⚠️</div>
          <div className={styles.errorMsg}>{error}</div>
          <div className={styles.errorHint}>Is the Flask server running? → python backend/app.py</div>
        </div>
      </div>
    );
  }

  // state === 'results' — safe-guard all values in case API omits optional fields
  const safeRisk = riskData || {};
  const safePron = pronData || {};
  return (
    <div className={styles.panelScroll}>
      <div className={styles.resultsInner}>
        
        {/* Location header */}
        <div className={styles.locationHeader}>
          <div className={styles.district}>
            {safeRisk.district || '—'}, {safeRisk.state || '—'}
          </div>
          <div className={styles.coords}>
            {lat?.toFixed(4)}°N, {lon?.toFixed(4)}°E
          </div>
        </div>

        <RiskScoreCard 
          riskScore={Number(safeRisk.risk_score) || 0}
          riskLabel={safeRisk.risk_label}
          alertMessage={safeRisk.alert_message}
          mode={mode}
          setMode={setMode}
          yearsAhead={yearsAhead}
          setYearsAhead={setYearsAhead}
          onCheckRisk={onCheckRisk}
        />

        <FactorBars 
          terrainScore={Number(safeRisk.terrain_score) || 0}
          hydroScore={Number(safeRisk.hydro_score) || 0}
          atmScore={Number(safeRisk.atm_score) || 0}
          satelliteScore={Number(safeRisk.satellite_score) || 0}
          satelliteDataAvailable={!!safeRisk.satellite_data_available}
          satelliteInfo={safeRisk.satellite_info}
          isModelDerived={!!safeRisk.is_model_derived}
        />

        <PronenessCard 
          pronenessLabel={safePron.proneness_label || '—'}
          recommendation={safePron.recommendation}
          dfsiScore={safePron.dfsi_score}
        />

        {safeRisk.wb_district_prediction && (
          <WBModelCard 
            prediction={safeRisk.wb_district_prediction}
            district={safeRisk.district}
          />
        )}

        <RawDataAccordion 
          riskData={safeRisk}
          pronData={safePron}
        />

        <RainfallChart lat={lat} lon={lon} />

        <ImageUpload lat={lat} lon={lon} />

      </div>
    </div>
  );
}
