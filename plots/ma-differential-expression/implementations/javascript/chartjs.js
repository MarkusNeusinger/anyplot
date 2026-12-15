// anyplot.ai
// ma-differential-expression: MA Plot for Differential Expression
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-21
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const FOLD_THRESHOLD = 1; // 2-fold change reference lines (log2 scale)
const SIGNIFICANCE_CUTOFF = 1.5; // |M| above this counts as significant

// Columns: set these to your data's column names
const MEAN_EXPRESSION = "Mean average expression (log₂)"; // role: mean_expression
const LOG_FOLD_CHANGE = "Log₂ fold change"; // role: log_fold_change
const SIGNIFICANT = "Significant"; // role: significant

// Short helpers for the seeded generator (deterministic, no Math.random)
function lcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Box-Muller transform: uniform -> standard normal
function randn(rng) {
  const u = rng() + 1e-10;
  const v = rng();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}

// Data: replace this block with your own records, one object per row
const rng = lcg(42);
const rng2 = lcg(7919);
const record = (a, m) => ({ [MEAN_EXPRESSION]: a, [LOG_FOLD_CHANGE]: m, [SIGNIFICANT]: Math.abs(m) > SIGNIFICANCE_CUTOFF });

// 9500 background genes (noise increases at low expression) and 500 true
// differentially expressed genes at medium-high expression
const data = [
  ...Array.from({ length: 9500 }, () => {
    const a = 0.5 + Math.pow(rng(), 0.65) * 13.5;
    const sigma = 0.12 + 0.55 * Math.exp(-a / 4.5);
    const bias = -0.28 * Math.exp(-a / 2.8);
    return record(a, randn(rng) * sigma + bias);
  }),
  ...Array.from({ length: 500 }, () => {
    const a = 2.5 + rng2() * 10;
    const up = rng2() > 0.45;
    return record(a, (up ? 1 : -1) * (1.8 + rng2() * 2.5) + randn(rng2) * 0.35);
  }),
];

// Plot: reads only data and the constants above
const point = (d) => ({ x: d[MEAN_EXPRESSION], y: d[LOG_FOLD_CHANGE] });
const notSig = data.filter((d) => !d[SIGNIFICANT]).map(point);
const sigUp = data.filter((d) => d[SIGNIFICANT] && d[LOG_FOLD_CHANGE] > 0).map(point);
const sigDown = data.filter((d) => d[SIGNIFICANT] && d[LOG_FOLD_CHANGE] < 0).map(point);

// Axis extents from the data: x from 0 to the next whole unit, y symmetric around 0
const xs = data.map((d) => d[MEAN_EXPRESSION]).filter((v) => v != null);
const ys = data.map((d) => d[LOG_FOLD_CHANGE]).filter((v) => v != null);
const xMax = Math.ceil(Math.max(...xs));
const yLim = Math.ceil(Math.max(...ys.map(Math.abs)));
const xMinData = Math.min(...xs);

// LOESS smooth (tricube kernel, bandwidth = 2.5 A-units)
const smooth = Array.from({ length: 51 }, (_, i) => {
  const ax = xMinData + ((Math.max(...xs) - xMinData) / 50) * i;
  let ws = 0, wt = 0;
  data.forEach((d) => {
    const dist = Math.abs(d[MEAN_EXPRESSION] - ax) / 2.5;
    if (dist < 1) {
      const w = Math.pow(1 - dist * dist * dist, 3);
      ws += w * d[LOG_FOLD_CHANGE];
      wt += w;
    }
  });
  return wt > 2 ? { x: ax, y: ws / wt } : null;
}).filter(Boolean);

// Reference lines across the whole expression range
const refLine = (y) => [{ x: 0, y }, { x: xMax, y }];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const TITLE = "ma-differential-expression · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Not significant (" + notSig.length + ")",
        data: notSig,
        backgroundColor: t.inkSoft + "2E",
        borderWidth: 0,
        pointRadius: 1.5,
        pointHoverRadius: 2.5,
      },
      {
        label: "Up-regulated (" + sigUp.length + ")",
        data: sigUp,
        backgroundColor: t.palette[0] + "CC",
        borderWidth: 0,
        pointRadius: 3.5,
        pointHoverRadius: 5,
      },
      {
        label: "Down-regulated (" + sigDown.length + ")",
        data: sigDown,
        backgroundColor: t.palette[4] + "CC",
        borderWidth: 0,
        pointRadius: 3.5,
        pointHoverRadius: 5,
      },
      {
        label: "M = 0",
        type: "line",
        data: refLine(0),
        borderColor: t.ink + "99",
        borderWidth: 1.5,
        pointRadius: 0,
        fill: false,
      },
      {
        label: "±" + FOLD_THRESHOLD + " fold change",
        type: "line",
        data: refLine(FOLD_THRESHOLD),
        borderColor: t.inkSoft + "99",
        borderWidth: 1.5,
        borderDash: [8, 5],
        pointRadius: 0,
        fill: false,
      },
      {
        label: "",
        type: "line",
        data: refLine(-FOLD_THRESHOLD),
        borderColor: t.inkSoft + "99",
        borderWidth: 1.5,
        borderDash: [8, 5],
        pointRadius: 0,
        fill: false,
      },
      {
        label: "LOESS trend",
        type: "line",
        data: smooth,
        borderColor: t.palette[2],
        borderWidth: 4,
        pointRadius: 0,
        fill: false,
        tension: 0.3,
        spanGaps: false,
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
        text: TITLE,
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 10, bottom: 14 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item) => item.text !== "",
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: xMax,
        title: {
          display: true,
          text: "A: " + MEAN_EXPRESSION,
          color: t.ink,
          font: { size: 16 },
          padding: { top: 8 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "linear",
        min: -yLim,
        max: yLim,
        title: {
          display: true,
          text: "M: " + LOG_FOLD_CHANGE,
          color: t.ink,
          font: { size: 16 },
          padding: { bottom: 8 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
