// anyplot.ai
// raincloud-basic: Basic Raincloud Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// --- Deterministic PRNG (LCG) + Box-Muller normal sampling ------------------
let seed = 42;
function lcg() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function randNormal(mean, sd) {
  const u1 = Math.max(lcg(), 1e-9);
  const u2 = lcg();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * sd;
}
function quantile(sorted, q) {
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  const rest = pos - base;
  return sorted[base + 1] !== undefined
    ? sorted[base] + rest * (sorted[base + 1] - sorted[base])
    : sorted[base];
}
function stdDev(values) {
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance =
    values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length;
  return Math.sqrt(variance);
}
function kde(values, evalPoints, bandwidth) {
  const norm = 1 / (values.length * bandwidth * Math.sqrt(2 * Math.PI));
  return evalPoints.map((x) => {
    let sum = 0;
    for (const v of values) {
      const z = (x - v) / bandwidth;
      sum += Math.exp(-0.5 * z * z);
    }
    return sum * norm;
  });
}

// Columns: set these to your data's column names
const CONDITION = "Distraction Condition"; // role: category
const REACTION = "Reaction Time (ms)"; // role: value

// Data: replace this block with your own records, one object per row
const conditionSpecs = [
  { label: "No Distraction", mean: 380, sd: 40, n: 130 },
  { label: "Phone Call", mean: 460, sd: 55, n: 120 },
  { label: "Texting", mean: 590, sd: 90, n: 110 },
  { label: "Passenger Talk", mean: 415, sd: 45, n: 125 },
];
const data = conditionSpecs.flatMap((spec) =>
  Array.from({ length: spec.n }, () => ({
    [CONDITION]: spec.label,
    [REACTION]: Math.max(180, randNormal(spec.mean, spec.sd)),
  }))
);

// Plot: reads only data and the constants above
const conditions = [...new Set(data.map((d) => d[CONDITION]))];
const categories = conditions.map((label) => {
  const values = data.filter((d) => d[CONDITION] === label).map((d) => d[REACTION]);
  const sorted = [...values].sort((a, b) => a - b);
  const q1 = quantile(sorted, 0.25);
  const median = quantile(sorted, 0.5);
  const q3 = quantile(sorted, 0.75);
  const iqr = q3 - q1;
  const lowerFence = q1 - 1.5 * iqr;
  const upperFence = q3 + 1.5 * iqr;
  const inRange = sorted.filter((v) => v >= lowerFence && v <= upperFence);
  const bandwidth = 1.06 * stdDev(values) * Math.pow(values.length, -0.2);
  const evalMin = sorted[0] - 2 * bandwidth;
  const evalMax = sorted[sorted.length - 1] + 2 * bandwidth;
  const evalPoints = Array.from(
    { length: 60 },
    (_, i) => evalMin + (i / 59) * (evalMax - evalMin)
  );
  const densities = kde(values, evalPoints, bandwidth);
  const maxDensity = Math.max(...densities);

  return {
    label,
    values,
    q1,
    median,
    q3,
    whiskerMin: inRange[0],
    whiskerMax: inRange[inRange.length - 1],
    evalPoints,
    densities,
    maxDensity,
  };
});

// Axis limits cover every cloud down to where its density has tapered off
const xMin = Math.floor(Math.min(...categories.map((c) => c.evalPoints[0])) / 20) * 20;
const xMax =
  Math.ceil(Math.max(...categories.map((c) => c.evalPoints[c.evalPoints.length - 1])) / 20) * 20;

// --- Datasets: every layer is a Chart.js dataset on linear axes ---------------
// Row i sits on baseline b = n - 1 - i (first category on top); the cloud rises
// above b, the box straddles it, the rain falls below it.
const CLOUD_HEIGHT = 0.4;
const BOX_HALF = 0.1;
const RAIN_TOP = 0.17;
const RAIN_DEPTH = 0.23;
const base = (i) => categories.length - 1 - i;

const cloudSets = categories.map((cat, i) => {
  const b = base(i);
  const pts = cat.evalPoints.map((v, j) => ({
    x: v,
    y: b + (cat.densities[j] / cat.maxDensity) * CLOUD_HEIGHT,
  }));
  return {
    type: "line",
    label: `${cat.label} density`,
    data: [{ x: cat.evalPoints[0], y: b }, ...pts, { x: cat.evalPoints[cat.evalPoints.length - 1], y: b }],
    borderColor: t.palette[i],
    backgroundColor: t.palette[i] + "59",
    borderWidth: 1.5,
    pointRadius: 0,
    pointHoverRadius: 0,
    fill: { target: { value: b } },
  };
});

const rainSets = categories.map((cat, i) => ({
  type: "scatter",
  label: `${cat.label} observations`,
  data: cat.values.map((v) => ({ x: v, y: base(i) - RAIN_TOP - lcg() * RAIN_DEPTH })),
  backgroundColor: t.palette[i] + "99",
  borderWidth: 0,
  pointRadius: 4,
}));

const boxSets = categories.map((cat, i) => {
  const b = base(i);
  return {
    type: "line",
    label: `${cat.label} IQR`,
    data: [
      { x: cat.q1, y: b - BOX_HALF },
      { x: cat.q3, y: b - BOX_HALF },
      { x: cat.q3, y: b + BOX_HALF },
      { x: cat.q1, y: b + BOX_HALF },
      { x: cat.q1, y: b - BOX_HALF },
    ],
    borderColor: t.ink,
    backgroundColor: t.palette[i],
    borderWidth: 2,
    pointRadius: 0,
    pointHoverRadius: 0,
    fill: "shape",
  };
});

const whiskerSet = {
  type: "line",
  label: "Whiskers (1.5 IQR)",
  data: categories.flatMap((cat, i) => {
    const b = base(i);
    const cap = BOX_HALF * 0.6;
    return [
      { x: cat.whiskerMin, y: b - cap },
      { x: cat.whiskerMin, y: b + cap },
      { x: cat.whiskerMin, y: b },
      { x: cat.q1, y: b },
      { x: null, y: null },
      { x: cat.q3, y: b },
      { x: cat.whiskerMax, y: b },
      { x: cat.whiskerMax, y: b - cap },
      { x: cat.whiskerMax, y: b + cap },
      { x: null, y: null },
    ];
  }),
  borderColor: t.ink,
  borderWidth: 2,
  pointRadius: 0,
  pointHoverRadius: 0,
  spanGaps: false,
};

const medianSet = {
  type: "line",
  label: "Median",
  data: categories.flatMap((cat, i) => [
    { x: cat.median, y: base(i) - BOX_HALF },
    { x: cat.median, y: base(i) + BOX_HALF },
    { x: null, y: null },
  ]),
  borderColor: t.pageBg,
  borderWidth: 3,
  pointRadius: 0,
  pointHoverRadius: 0,
  spanGaps: false,
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart: the first dataset is drawn on top, so the median leads ----------
new Chart(canvas, {
  type: "scatter",
  data: { datasets: [medianSet, whiskerSet, ...boxSets, ...rainSets, ...cloudSets] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "raincloud-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 26 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        title: { display: true, text: REACTION, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        min: -0.5,
        max: categories.length - 0.5,
        title: { display: true, text: CONDITION, color: t.ink, font: { size: 16 } },
        afterBuildTicks(axis) {
          axis.ticks = categories.map((_, v) => ({ value: v }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => categories[categories.length - 1 - v].label,
        },
        grid: { display: false },
      },
    },
  },
});
