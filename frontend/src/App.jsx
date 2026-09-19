import { useState, useEffect } from 'react';
import { useServerStatus } from './hooks/useServerStatus';
import { fetchFloodRisk, fetchFloodProneness } from './api/floodApi';

import TopNav from './components/TopNav';
import MapSection from './components/MapSection';
import ResultsPanel from './components/ResultsPanel';
import './App.css';

export default function App() {
  const serverOnline = useServerStatus();
  
  const [panelState, setPanelState] = useState('default'); // default | loading | results | error
  const [errorMsg,   setErrorMsg]   = useState('');
  
  const [pinnedLat,  setPinnedLat]  = useState(null);
  const [pinnedLon,  setPinnedLon]  = useState(null);
  
  const [riskData,   setRiskData]   = useState(null);
  const [pronData,   setPronData]   = useState(null);

  const [mode, setMode] = useState('current'); // 'current' or 'future'
  const [yearsAhead, setYearsAhead] = useState(1);

  function handlePinPlaced(lat, lon) {
    setPinnedLat(lat);
    setPinnedLon(lon);
    // If they were looking at an old result, revert to default when they click a new place
    if (panelState === 'results' || panelState === 'error') {
      setPanelState('default');
    }
  }

  async function handleCheckRisk() {
    if (pinnedLat == null || pinnedLon == null) return;
    
    setPanelState('loading');
    setErrorMsg('');

    try {
      const [risk, pron] = await Promise.all([
        fetchFloodRisk(pinnedLat, pinnedLon, mode, yearsAhead),
        fetchFloodProneness(pinnedLat, pinnedLon)
      ]);

      setRiskData(risk);
      setPronData(pron);
      setPanelState('results');
    } catch (err) {
      setErrorMsg(err.message || 'Could not connect to server.');
      setPanelState('error');
    }
  }

  useEffect(() => {
    if (panelState === 'results' && pinnedLat != null) {
      handleCheckRisk();
    }
  }, [mode, yearsAhead]);

  return (
    <div className="app-root">
      <TopNav serverOnline={serverOnline} />
      
      <div className="app-body">
        <MapSection 
          onPinPlaced={handlePinPlaced}
          onCheckRisk={handleCheckRisk}
          isLoading={panelState === 'loading'}
        />
        
        <ResultsPanel 
          state={panelState}
          error={errorMsg}
          riskData={riskData}
          pronData={pronData}
          lat={pinnedLat}
          lon={pinnedLon}
          mode={mode}
          setMode={setMode}
          yearsAhead={yearsAhead}
          setYearsAhead={setYearsAhead}
          onCheckRisk={handleCheckRisk}
        />
      </div>
    </div>
  );
}
