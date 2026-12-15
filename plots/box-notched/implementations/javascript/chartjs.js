// anyplot.ai
// box-notched: Notched Box Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ARM = "Treatment Arm"; // role: category
const SCORE = "Symptom Improvement Score"; // role: value

// Data: symptom improvement scores across a clinical trial's dose arms; replace with your own records, one object per row
const data = (() => {
  const rows = [];
  // Fixed-seed LCG + Box-Muller (the browser has no seeded Math.random)
  let seed = 20260818 >>> 0;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const arms = [
    { name: "Placebo", n: 45, mean: 50, sd: 8, extra: [94.6, 97.2] },
    { name: "Low Dose", n: 50, mean: 54, sd: 8, extra: [] },
    { name: "High Dose", n: 42, mean: 68, sd: 9, extra: [29.8] },
    { name: "Combination", n: 48, mean: 71, sd: 9, extra: [] },
  ];
  arms.forEach((a) => {
    for (let k = 0; k < a.n; k++) {
      rows.push({ [ARM]: a.name, [SCORE]: Math.round((a.mean + randNormal() * a.sd) * 10) / 10 });
    }
    // A few genuine outliers so the "beyond whiskers" rule has something to show.
    a.extra.forEach((v) => rows.push({ [ARM]: a.name, [SCORE]: v }));
  });
  return rows;
})();

// Plot: reads only data and the constants above
function quantile(sorted, q) {
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  if (lo === hi) return sorted[lo];
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

const names = [...new Set(data.map((d) => d[ARM]))];
const groups = names.map((name) => {
  const sorted = data
    .filter((d) => d[ARM] === name && d[SCORE] != null)
    .map((d) => d[SCORE])
    .sort((a, b) => a - b);
  const n = sorted.length;
  const q1 = quantile(sorted, 0.25);
  const median = quantile(sorted, 0.5);
  const q3 = quantile(sorted, 0.75);
  const iqr = q3 - q1;
  const loBound = q1 - 1.5 * iqr;
  const hiBound = q3 + 1.5 * iqr;
  const inRange = sorted.filter((v) => v >= loBound && v <= hiBound);
  const whiskerLo = inRange.length ? inRange[0] : q1;
  const whiskerHi = inRange.length ? inRange[inRange.length - 1] : q3;
  const outliers = sorted.filter((v) => v < whiskerLo || v > whiskerHi);
  const notchHalf = (1.57 * iqr) / Math.sqrt(n);
  return {
    name,
    stats: {
      n,
      q1,
      median,
      q3,
      whiskerLo,
      whiskerHi,
      outliers,
      notchTop: Math.min(median + notchHalf, q3),
      notchBottom: Math.max(median - notchHalf, q1),
    },
  };
});

const allValues = groups.flatMap((g) => [g.stats.whiskerLo, g.stats.whiskerHi, ...g.stats.outliers]);
const dataMin = Math.min(...allValues);
const dataMax = Math.max(...allValues);
const dataPad = (dataMax - dataMin) * 0.1;
const axisMin = Math.floor((dataMin - dataPad) / 5) * 5;
const axisMax = Math.ceil((dataMax + dataPad) / 5) * 5;

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Datasets ------------------------------------------------------------------
// Chart.js has no box-plot type, so each box is a closed line dataset on a
// linear x axis (category i sits at x = i): `fill: "shape"` fills the notched
// outline, whiskers are a line broken by null gaps, outliers are scatter points.
const HALF = 0.28; // box half-width in category units
const INNER = HALF * 0.45; // half-width of the notch at the median
const CAP = HALF * 0.6;

const boxSets = groups.flatMap((g, i) => {
  const s = g.stats;
  const color = t.palette[i % t.palette.length];
  const outline = [
    [-HALF, s.q3],
    [HALF, s.q3],
    [HALF, s.notchTop],
    [INNER, s.median],
    [HALF, s.notchBottom],
    [HALF, s.q1],
    [-HALF, s.q1],
    [-HALF, s.notchBottom],
    [-INNER, s.median],
    [-HALF, s.notchTop],
    [-HALF, s.q3],
  ].map(([dx, y]) => ({ x: i + dx, y }));
  const whiskers = [
    [0, s.q3, 0, s.whiskerHi],
    [-CAP, s.whiskerHi, CAP, s.whiskerHi],
    [0, s.q1, 0, s.whiskerLo],
    [-CAP, s.whiskerLo, CAP, s.whiskerLo],
  ].flatMap(([x0, y0, x1, y1]) => [{ x: i + x0, y: y0 }, { x: i + x1, y: y1 }, { x: i, y: null }]);
  return [
    {
      type: "line",
      label: g.name,
      data: outline,
      borderColor: color,
      backgroundColor: color + "59",
      borderWidth: 2.5,
      fill: "shape",
      pointRadius: 0,
      pointHitRadius: 0,
      tension: 0,
      order: 3,
    },
    {
      type: "line",
      label: g.name + " whiskers",
      data: whiskers,
      borderColor: color,
      borderWidth: 2.5,
      pointRadius: 0,
      spanGaps: false,
      order: 3,
    },
    {
      type: "scatter",
      label: g.name + " outliers",
      data: s.outliers.map((v) => ({ x: i, y: v })),
      backgroundColor: color,
      borderColor: t.pageBg,
      borderWidth: 1.5,
      pointRadius: 6,
      order: 1,
    },
  ];
});

const medianSet = {
  type: "line",
  label: "Median",
  data: groups.flatMap((g, i) => [
    { x: i - INNER, y: g.stats.median },
    { x: i + INNER, y: g.stats.median },
    { x: i, y: null },
  ]),
  borderColor: t.ink,
  borderWidth: 3,
  pointRadius: 0,
  spanGaps: false,
  order: 2,
};

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...boxSets, medianSet] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 20, bottom: 0, left: 0 } },
    plugins: {
      title: {
        display: true,
        text: "box-notched · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.6,
        max: groups.length - 0.4,
        afterBuildTicks: (scale) => {
          scale.ticks = groups.map((_, i) => ({ value: i }));
        },
        ticks: { color: t.inkSoft, font: { size: 16 }, callback: (v) => groups[v]?.name ?? "" },
        grid: { display: false },
        title: { display: true, text: ARM, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: axisMin,
        max: axisMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: SCORE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
