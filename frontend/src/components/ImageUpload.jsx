// frontend/src/components/ImageUpload.jsx
import { useState, useRef } from 'react';
import { processFloodImage } from '../api/floodApi';
import styles from './ImageUpload.module.css';

export default function ImageUpload({ lat, lon }) {
  const [state,      setState]    = useState('idle');   // idle | loading | done | error
  const [result,     setResult]   = useState(null);
  const [errMsg,     setErrMsg]   = useState('');
  const [isDragging, setDragging] = useState(false);    // Bug 2 fix: React state instead of classList
  const inputRef = useRef(null);
  const dragCounter = useRef(0);                        // Bug 2 fix: counter to handle child drag events

  function onDragOver(e) {
    e.preventDefault();
    e.stopPropagation();
  }

  function onDragEnter(e) {
    e.preventDefault();
    dragCounter.current += 1;
    setDragging(true);
  }

  function onDragLeave(e) {
    dragCounter.current -= 1;
    if (dragCounter.current === 0) setDragging(false);
  }

  function onDrop(e) {
    e.preventDefault();
    e.stopPropagation();
    dragCounter.current = 0;
    setDragging(false);
    const files = e.dataTransfer.files;
    if (files.length > 0) handleFile(files[0]);
  }

  function onFileSelect(e) {
    const file = e.target.files[0];
    if (file) handleFile(file);
    // Reset input so same file can be re-selected
    e.target.value = '';
  }

  async function handleFile(file) {
    const ALLOWED = ['image/jpeg', 'image/png', 'image/tiff'];
    const MAX_MB  = 10;

    if (!ALLOWED.includes(file.type) && !file.name.match(/\.(tif|tiff)$/i)) {
      setErrMsg('Only JPG, PNG, or TIF files are supported.');
      setState('error');
      return;
    }

    if (file.size > MAX_MB * 1024 * 1024) {
      setErrMsg(`File too large (${(file.size / 1024 / 1024).toFixed(1)}MB). Max ${MAX_MB}MB.`);
      setState('error');
      return;
    }

    setState('loading');
    setErrMsg('');

    try {
      const res = await processFloodImage(file, lat, lon);
      if (res.error) {
        setErrMsg(res.error);
        setState('error');
        return;
      }
      setResult(res);
      setState('done');
    } catch (err) {
      setErrMsg(err.message || 'Upload failed. Is Flask running?');
      setState('error');
    }
  }

  const riskColor =
    result?.risk_from_image === 'HIGH'     ? '#f25c5c' :
    result?.risk_from_image === 'MODERATE' ? '#f5a623' :
    result?.risk_from_image === 'LOW'      ? '#4a8fff' : '#3dd68c';

  return (
    <div className={styles.block}>
      <div className={styles.header}>
        <span className={styles.headerIcon}>🛰</span>
        <span className={styles.headerTitle}>Satellite / Drone Image Analysis</span>
      </div>

      <div
        className={`${styles.dropZone} ${isDragging ? styles.dragOver : ''}`}
        onDragOver={onDragOver}
        onDragEnter={onDragEnter}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
      >
        <div className={styles.dropIcon}>📡</div>
        <div className={styles.dropText}>
          Drop satellite or drone image here
          <span className={styles.dropSub}>JPG · PNG · TIF · max 10MB</span>
        </div>
        <input
          type="file"
          ref={inputRef}
          className={styles.fileInput}
          accept=".jpg,.jpeg,.png,.tif,.tiff"
          onChange={onFileSelect}
        />
      </div>

      {state === 'loading' && (
        <div className={styles.loading}>
          <span className={styles.spinner} />
          Processing image...
        </div>
      )}

      {state === 'error' && (
        <div className={styles.errorMsg}>⚠️ {errMsg}</div>
      )}

      {state === 'done' && result && (
        <div className={styles.result}>
          <div className={styles.pctRow}>
            <span className={styles.pct} style={{ color: riskColor }}>
              {result.flood_area_pct}%
            </span>
            <span className={styles.pctLabel}>flood extent detected</span>
          </div>
          <div className={styles.riskLine} style={{ color: riskColor }}>
            {result.risk_from_image} image risk · {result.water_pixels?.toLocaleString()} water pixels
          </div>
          {result.overlay_image && (
            <img
              src={result.overlay_image}
              alt="Flood detection overlay"
              className={styles.overlay}
            />
          )}
          <div className={styles.note}>Blue contours = detected flood/water pixels</div>
        </div>
      )}
    </div>
  );
}
