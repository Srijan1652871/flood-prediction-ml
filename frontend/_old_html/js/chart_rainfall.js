// frontend/js/chart_rainfall.js
// ============================================================
// Renders the 7-year monsoon rainfall bar chart (2018–2024).
// Uses Chart.js loaded from CDN in index.html.
// ============================================================

let rainfallChart = null;   // chart instance (destroyed on reload)

async function loadRainfallChart(lat, lon) {
  try {
    const data   = await fetchRainfallHistory(lat, lon);
    const years  = Object.keys(data.history).map(Number);
    const values = Object.values(data.history);
    const avg    = data.average_mm;

    // Find max rainfall year (highlighted red)
    const maxVal = Math.max(...values);

    const barColors = values.map(v =>
      v === maxVal ? "rgba(242,92,92,0.8)" : "rgba(74,143,255,0.6)"
    );
    const borderColors = values.map(v =>
      v === maxVal ? "#f25c5c" : "#4a8fff"
    );

    // Destroy previous chart instance if exists
    if (rainfallChart) {
      rainfallChart.destroy();
      rainfallChart = null;
    }

    const ctx = document.getElementById("rain-chart").getContext("2d");

    rainfallChart = new Chart(ctx, {
      type: "bar",
      data: {
        labels:   years,
        datasets: [{
          label:           "Monsoon Rainfall (mm)",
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
            callbacks: {
              label: ctx => ` ${ctx.parsed.y.toFixed(0)} mm`,
              afterLabel: ctx => {
                const diff = ctx.parsed.y - avg;
                const sign = diff >= 0 ? "+" : "";
                return `${sign}${diff.toFixed(0)}mm vs avg`;
              },
            },
          },
        },
        scales: {
          x: {
            ticks: { color: "#4a5468", font: { size: 11 } },
            grid:  { display: false },
          },
          y: {
            ticks: { color: "#4a5468", font: { size: 10 } },
            grid:  { color: "rgba(255,255,255,0.04)" },
            title: {
              display: true,
              text:    "mm",
              color:   "#4a5468",
              font:    { size: 10 },
            },
          },
        },
      },
      plugins: [{
        // Draw average line manually
        id: "avgLine",
        afterDraw(chart) {
          const { ctx, chartArea, scales } = chart;
          if (!scales.y) return;

          const y = scales.y.getPixelForValue(avg);

          ctx.save();
          ctx.setLineDash([6, 4]);
          ctx.strokeStyle = "#f5a623";
          ctx.lineWidth   = 1;
          ctx.beginPath();
          ctx.moveTo(chartArea.left, y);
          ctx.lineTo(chartArea.right, y);
          ctx.stroke();

          ctx.setLineDash([]);
          ctx.fillStyle  = "#f5a623";
          ctx.font       = "10px monospace";
          ctx.textAlign  = "right";
          ctx.fillText(`avg ${avg.toFixed(0)}mm`, chartArea.right - 4, y - 4);
          ctx.restore();
        },
      }],
    });

  } catch (err) {
    console.warn("Rainfall chart failed:", err.message);
    // Fail silently — chart is supplementary, not critical
  }
}
