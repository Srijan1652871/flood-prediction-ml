// frontend/src/components/RainfallChart.jsx
import { useEffect, useRef } from 'react';
import { Chart, registerables } from 'chart.js';
import { fetchRainfallHistory } from '../api/floodApi';
import styles from './RainfallChart.module.css';

Chart.register(...registerables);

export default function RainfallChart({ lat, lon }) {
  const canvasRef = useRef(null);
  const chartRef  = useRef(null);

  useEffect(() => {
    if (lat == null || lon == null) return;

    let cancelled = false;

    async function load() {
      try {
        const data   = await fetchRainfallHistory(lat, lon);
        if (cancelled) return;

        const years  = Object.keys(data.history).map(Number);
        const values = Object.values(data.history);
        const avg    = data.average_mm;
        const maxVal = Math.max(...values);

        const barColors = values.map(v =>
          v === maxVal ? 'rgba(242,92,92,0.8)' : 'rgba(74,143,255,0.6)'
        );
        const borderColors = values.map(v =>
          v === maxVal ? '#f25c5c' : '#4a8fff'
        );

        // Destroy previous chart
        if (chartRef.current) {
          chartRef.current.destroy();
          chartRef.current = null;
        }

        const ctx = canvasRef.current.getContext('2d');

        chartRef.current = new Chart(ctx, {
          type: 'bar',
          data: {
            labels:   years,
            datasets: [{
              label:           'Monsoon Rainfall (mm)',
              data:            values,
              backgroundColor: barColors,
              borderColor:     borderColors,
              borderWidth:     1,
              borderRadius:    4,
            }],
          },
          options: {
            responsive:          true,
            maintainAspectRatio: false,
            plugins: {
              legend: { display: false },
              tooltip: {
                backgroundColor: '#1c2233',
                titleFont: { family: 'Inter' },
                bodyFont:  { family: 'JetBrains Mono', size: 12 },
                cornerRadius: 8,
                padding: 10,
                callbacks: {
                  label: ctx => ` ${ctx.parsed.y.toFixed(0)} mm`,
                  afterLabel: ctx => {
                    const diff = ctx.parsed.y - avg;
                    const sign = diff >= 0 ? '+' : '';
                    return `${sign}${diff.toFixed(0)}mm vs avg`;
                  },
                },
              },
            },
            scales: {
              x: {
                ticks: { color: '#4a5468', font: { size: 11, family: 'Inter' } },
                grid:  { display: false },
              },
              y: {
                ticks: { color: '#4a5468', font: { size: 10, family: 'JetBrains Mono' } },
                grid:  { color: 'rgba(255,255,255,0.04)' },
                title: {
                  display: true,
                  text:    'mm',
                  color:   '#4a5468',
                  font:    { size: 10, family: 'JetBrains Mono' },
                },
              },
            },
            animation: {
              duration: 800,
              easing: 'easeOutQuart',
            },
          },
          plugins: [{
            id: 'avgLine',
            afterDraw(chart) {
              const { ctx, chartArea, scales } = chart;
              if (!scales.y) return;
              const y = scales.y.getPixelForValue(avg);
              ctx.save();
              ctx.setLineDash([6, 4]);
              ctx.strokeStyle = '#f5a623';
              ctx.lineWidth   = 1;
              ctx.beginPath();
              ctx.moveTo(chartArea.left, y);
              ctx.lineTo(chartArea.right, y);
              ctx.stroke();
              ctx.setLineDash([]);
              ctx.fillStyle  = '#f5a623';
              ctx.font       = '10px JetBrains Mono';
              ctx.textAlign  = 'right';
              ctx.fillText(`avg ${avg.toFixed(0)}mm`, chartArea.right - 4, y - 4);
              ctx.restore();
            },
          }],
        });
      } catch (err) {
        console.warn('Rainfall chart failed:', err.message);
      }
    }

    load();

    return () => {
      cancelled = true;
      if (chartRef.current) {
        chartRef.current.destroy();
        chartRef.current = null;
      }
    };
  }, [lat, lon]);

  return (
    <div className={styles.block}>
      <div className={styles.title}>Annual Monsoon Rainfall 2018–2024 (mm)</div>
      <div className={styles.chartWrap}>
        <canvas ref={canvasRef} />
      </div>
    </div>
  );
}
