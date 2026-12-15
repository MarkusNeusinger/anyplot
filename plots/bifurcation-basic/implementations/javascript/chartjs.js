// anyplot.ai
// bifurcation-basic: Bifurcation Diagram for Dynamical Systems
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
const rgba = (hex, a) => { const [r,g,b] = [1,3,5].map(o=>parseInt(hex.slice(o,o+2),16)); return `rgba(${r},${g},${b},${a})`; };

// Constants: period-doubling points of the logistic map (r where the period doubles, and the new period)
const BIFURC = [
  { r: 3.0, period: 2, dy: 14 },
  { r: 3.449, period: 4, dy: 14 },
  { r: 3.544, period: 8, dy: 34 },
];

// Columns: set these to your data's column names
const PARAMETER = "Growth Rate Parameter (r)";  // role: parameter
const STATE = "Population Value (x)";  // role: state

// Data: logistic map x(n+1) = r * x(n) * (1 - x(n)); replace this block with your own records, one object per row
const R_MIN = 2.5, R_MAX = 4.0;
const N_R = 1000;
const N_SKIP = 200;
const N_PLOT = 100;

const data = [];
for (let i = 0; i <= N_R; i++) {
  const r = R_MIN + (R_MAX - R_MIN) * i / N_R;
  let x = 0.5;
  for (let j = 0; j < N_SKIP; j++) x = r * x * (1 - x);
  for (let j = 0; j < N_PLOT; j++) {
    x = r * x * (1 - x);
    data.push({ [PARAMETER]: r, [STATE]: x });
  }
}

// Plot: reads only data and the constants above
let rLo = Infinity, rHi = -Infinity, xLo = Infinity, xHi = -Infinity;
for (const d of data) {
  const r = d[PARAMETER], x = d[STATE];
  if (r != null && r < rLo) rLo = r;
  if (r != null && r > rHi) rHi = r;
  if (x != null && x < xLo) xLo = x;
  if (x != null && x > xHi) xHi = x;
}
const marks = BIFURC.filter(({ r }) => r >= rLo && r <= rHi);

// Dashed vertical marker lines at the bifurcation points via Chart.js line datasets
const refColor = rgba(t.ink, 0.28);
const refDatasets = marks.map(({ r }) => ({
  type: "line",
  data: [{ x: r, y: Math.min(0, xLo) }, { x: r, y: xHi }],
  borderColor: refColor,
  borderWidth: 1.5,
  borderDash: [7, 5],
  pointRadius: 0,
  fill: false,
  tension: 0,
}));

// Plugin for the text labels only (the marker lines are the datasets above)
const labelPlugin = {
  id: "bifurcLabels",
  afterDraw({ ctx, chartArea: { top }, scales }) {
    ctx.save();
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px system-ui, sans-serif";
    ctx.textAlign = "center";
    marks.forEach(({ r, period, dy }) => ctx.fillText(`r≈${r.toFixed(r === Math.round(r) ? 1 : 3)} (period-${period})`, scales.x.getPixelForValue(r), top + dy));
    ctx.restore();
  },
};

// --- Mount ---
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Per-theme alpha: slightly higher in light for better chaos-region visibility
const dotAlpha = window.ANYPLOT_THEME === "light" ? 0.13 : 0.10;

// --- Chart ---
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...refDatasets,
      {
        label: "Logistic map",
        data: data.map((d) => ({ x: d[PARAMETER], y: d[STATE] })),
        backgroundColor: rgba(t.palette[0], dotAlpha),
        borderColor: "transparent",
        borderWidth: 0,
        pointRadius: 0.8,
        pointHoverRadius: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "bifurcation-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500", family: "system-ui, sans-serif" },
        padding: { top: 12, bottom: 18 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: rLo,
        max: rHi,
        border: { display: false },
        title: {
          display: true,
          text: PARAMETER,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        beginAtZero: true,
        max: xHi * 1.15, // headroom above the marker lines for the period labels
        border: { display: false },
        title: {
          display: true,
          text: STATE,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
  plugins: [labelPlugin],
});
