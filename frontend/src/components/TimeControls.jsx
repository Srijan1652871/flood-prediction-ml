// frontend/src/components/TimeControls.jsx
import { useState } from 'react';
import styles from './TimeControls.module.css';

const YEARS  = [2024, 2023, 2022, 2021, 2020, 2019, 2018];
const MONTHS = [
  { val: 9,  label: 'September' },
  { val: 10, label: 'October'   },
  { val: 8,  label: 'August'    },
  { val: 7,  label: 'July'      },
  { val: 6,  label: 'June'      },
];

export default function TimeControls({ onChange }) {
  const [year,  setYear]  = useState(2024);
  const [month, setMonth] = useState(9);

  function handleChange(newYear, newMonth) {
    onChange(newYear, newMonth);
  }

  return (
    <div className={styles.wrap}>
      <span className={styles.label}>WB Flood Map</span>

      <select
        className={styles.select}
        value={year}
        onChange={(e) => {
          const y = parseInt(e.target.value);
          setYear(y);
          handleChange(y, month);
        }}
      >
        {YEARS.map(y => (
          <option key={y} value={y}>{y}</option>
        ))}
      </select>

      <select
        className={styles.select}
        value={month}
        onChange={(e) => {
          const m = parseInt(e.target.value);
          setMonth(m);
          handleChange(year, m);
        }}
      >
        {MONTHS.map(({ val, label }) => (
          <option key={val} value={val}>{label}</option>
        ))}
      </select>
    </div>
  );
}
