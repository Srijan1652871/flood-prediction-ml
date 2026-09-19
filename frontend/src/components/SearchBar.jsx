// frontend/src/components/SearchBar.jsx
import { useState, useRef, useCallback } from 'react';
import styles from './SearchBar.module.css';

export default function SearchBar({ onSelect }) {
  const [query,   setQuery]   = useState('');
  const [results, setResults] = useState([]);
  const [open,    setOpen]    = useState(false);
  const timerRef = useRef(null);

  const search = useCallback(async (q) => {
    if (q.length < 3) { setResults([]); setOpen(false); return; }
    try {
      const url  = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q)}&format=json&limit=5&countrycodes=in`;
      const resp = await fetch(url, { headers: { 'Accept-Language': 'en' } });
      const data = await resp.json();
      setResults(data);
      setOpen(data.length > 0);
    } catch {
      setResults([]);
    }
  }, []);

  function handleInput(e) {
    const val = e.target.value;
    setQuery(val);
    clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => search(val), 400);
  }

  function handleSelect(place) {
    const lat = parseFloat(place.lat);
    const lon = parseFloat(place.lon);
    setQuery(place.display_name.split(',')[0]);
    setOpen(false);
    setResults([]);
    onSelect(lat, lon);
  }

  function handleBlur() {
    setTimeout(() => setOpen(false), 150);
  }

  return (
    <div className={styles.wrapper}>
      <div className={styles.inputWrap}>
        <span className={styles.searchIcon}>🔍</span>
        <input
          type="text"
          className={styles.input}
          placeholder="Search city, district or place..."
          value={query}
          onChange={handleInput}
          onBlur={handleBlur}
          autoComplete="off"
          spellCheck="false"
        />
        {query && (
          <button className={styles.clearBtn} onClick={() => { setQuery(''); setOpen(false); }}>✕</button>
        )}
      </div>

      {open && results.length > 0 && (
        <div className={styles.dropdown}>
          {results.map((place) => (
            <div
              key={place.place_id}
              className={styles.item}
              onMouseDown={() => handleSelect(place)}
            >
              <span className={styles.itemIcon}>📍</span>
              <span className={styles.itemText}>{place.display_name}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
