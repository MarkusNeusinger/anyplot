// anyplot.ai
// line-confidence: Line Plot with Confidence Interval
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Small fixed-seed LCG — the browser has no seeded Math.random.
let seed = 42;
function nextRandom() {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
}

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Columns: set these to your data's column names
const MONTH = "Month";  // role: x
const REVENUE = "Revenue ($K)";  // role: y
const LOWER = "Lower bound ($K)";  // role: y_lower
const UPPER = "Upper bound ($K)";  // role: y_upper

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 24 }, (_, i) => {
  const trend = 420 + i * 6.5;
  const seasonal = 25 * Math.sin((i / 12) * 2 * Math.PI);
  const noise = (nextRandom() - 0.5) * 12;
  const value = trend + seasonal + noise;
  // Forecast uncertainty widens further into the horizon.
  const margin = 15 + i * 3.2;
  return {
    [MONTH]: new Date(Date.UTC(2025, i, 1)).toISOString().slice(0, 10),
    [REVENUE]: Math.round(value),
    [LOWER]: Math.round(value - margin),
    [UPPER]: Math.round(value + margin),
  };
});

// Plot: reads only data and the constants above
const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const labels = data.map((d) => {
  const day = new Date(d[MONTH]);
  return `${monthNames[day.getUTCMonth()]} ${day.getUTCFullYear()}`;
});

const BAND = "95% Prediction Interval";

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: LOWER,
        data: data.map((d) => d[LOWER]),
        borderColor: "transparent",
        backgroundColor: "transparent",
        pointRadius: 0,
        fill: false,
        tension: 0.3,
      },
      {
        label: BAND,
        data: data.map((d) => d[UPPER]),
        borderColor: "transparent",
        backgroundColor: hexToRgba(t.palette[0], 0.25),
        pointRadius: 0,
        fill: "-1",
        tension: 0.3,
      },
      {
        label: "Predicted Revenue",
        data: data.map((d) => d[REVENUE]),
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 3.5,
        pointRadius: 3.5,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        pointHoverRadius: 3.5,
        fill: false,
        tension: 0.3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "index", intersect: false },
    plugins: {
      tooltip: {
        filter: (item) => item.datasetIndex === 2,
        callbacks: {
          label: (item) => {
            const row = data[item.dataIndex];
            return [
              `${item.dataset.label}: $${row[REVENUE]}K`,
              `${BAND}: $${row[LOWER]}K to $${row[UPPER]}K`,
            ];
          },
        },
      },
      title: {
        display: true,
        text: "line-confidence · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item) => item.datasetIndex !== 0,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 12 },
        grid: { color: t.grid },
        title: { display: true, text: MONTH, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: REVENUE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
