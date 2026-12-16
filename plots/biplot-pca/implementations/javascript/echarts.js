// anyplot.ai
// biplot-pca: PCA Biplot with Scores and Loading Vectors
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-01
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const CIRCLE_LABEL = "Correlation circle (r = 1)"; // the circle of correlation 1 for the scaled loadings

// Columns: set these to your data's column names
const FEATURES = ["Temperature", "Pressure", "Vibration", "Humidity", "Throughput"]; // role: feature_
const LINE = "Production line"; // role: labels

// Data: replace this block with your own records, one object per row
// Five correlated process-quality measurements from three production lines,
// generated from two latent factors so PC1/PC2 recover most of the variance.
function makeLcg(seed) {
  let state = seed % 2147483647;
  if (state <= 0) state += 2147483646;
  return function uniform() {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
}
const rand = makeLcg(42);
function randNormal() {
  const u1 = rand();
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const lines = [
  { name: "Line A", f1: 1.6, f2: 0.0, n: 30 },
  { name: "Line B", f1: -1.1, f2: 1.3, n: 30 },
  { name: "Line C", f1: -0.2, f2: -1.4, n: 30 },
];
const data = lines.flatMap((g) =>
  Array.from({ length: g.n }, () => {
    const f1 = g.f1 + randNormal() * 0.9;
    const f2 = g.f2 + randNormal() * 0.9;
    const values = [
      70 + 2.2 * f1 + 0.5 * randNormal(), // Temperature (°C)
      120 + 1.6 * f1 + 0.6 * f2 + 0.5 * randNormal(), // Pressure (kPa)
      3 - 1.8 * f1 + 0.4 * randNormal(), // Vibration (mm/s)
      45 + 1.7 * f2 + 0.5 * randNormal(), // Humidity (%)
      200 - 1.3 * f2 + 0.5 * f1 + 0.5 * randNormal(), // Throughput (units/hr)
    ];
    return { [LINE]: g.name, ...Object.fromEntries(FEATURES.map((f, j) => [f, values[j]])) };
  })
);

// Plot: reads only data and the constants above
// Complete rows only: a missing measurement leaves the observation out of the PCA.
const rows = data.filter((d) => FEATURES.every((f) => d[f] != null));
const groups = [...new Set(rows.map((d) => d[LINE]))];
const nObs = rows.length;
const nFeat = FEATURES.length;

// Standardize (z-score), then the correlation matrix
const means = FEATURES.map((f) => rows.reduce((s, r) => s + r[f], 0) / nObs);
const stds = FEATURES.map((f, j) => Math.sqrt(rows.reduce((s, r) => s + (r[f] - means[j]) ** 2, 0) / (nObs - 1)));
const z = rows.map((r) => FEATURES.map((f, j) => (r[f] - means[j]) / stds[j]));
const corr = Array.from({ length: nFeat }, (_, i) =>
  Array.from({ length: nFeat }, (_, j) => z.reduce((s, row) => s + row[i] * row[j], 0) / (nObs - 1))
);

// Top-2 eigenpairs of the correlation matrix (power iteration + Hotelling
// deflation): the linear algebra behind PCA, done without a library.
function matVecMul(M, v) {
  return M.map((row) => row.reduce((s, x, j) => s + x * v[j], 0));
}
function dot(a, b) {
  return a.reduce((s, x, i) => s + x * b[i], 0);
}
function powerIteration(M, dim) {
  let v = Array.from({ length: dim }, (_, i) => 1 / (i + 1));
  for (let it = 0; it < 500; it++) {
    const mv = matVecMul(M, v);
    const n = Math.sqrt(dot(mv, mv));
    v = mv.map((x) => x / n);
  }
  return { vector: v, value: dot(v, matVecMul(M, v)) };
}
const pc1 = powerIteration(corr, nFeat);
const deflated = corr.map((row, i) => row.map((x, j) => x - pc1.value * pc1.vector[i] * pc1.vector[j]));
const pc2 = powerIteration(deflated, nFeat);

// Scores = standardized data projected onto each eigenvector. Correlation
// loadings = eigenvector * sqrt(eigenvalue): the correlation between each
// original variable and the component, so they fit inside the unit circle.
let scores1 = z.map((row) => dot(row, pc1.vector));
let scores2 = z.map((row) => dot(row, pc2.vector));
let loadings1 = pc1.vector.map((v) => v * Math.sqrt(pc1.value));
let loadings2 = pc2.vector.map((v) => v * Math.sqrt(pc2.value));

// PCA sign is arbitrary: orient the axes so the first group reads on the
// positive PC1 side and the second group on the positive PC2 side.
const groupMean = (g, scores) => {
  const idx = rows.flatMap((d, i) => (d[LINE] === g ? [i] : []));
  return idx.reduce((s, i) => s + scores[i], 0) / idx.length;
};
if (groupMean(groups[0], scores1) < 0) {
  scores1 = scores1.map((v) => -v);
  loadings1 = loadings1.map((v) => -v);
}
if (groups.length > 1 && groupMean(groups[1], scores2) < 0) {
  scores2 = scores2.map((v) => -v);
  loadings2 = loadings2.map((v) => -v);
}

const varRatio1 = pc1.value / nFeat;
const varRatio2 = pc2.value / nFeat;

// Scale loadings to reach into the score cloud; equal PC1/PC2 axis ranges
// keep vector angles meaningful.
const maxAbsScore = Math.max(...scores1.map(Math.abs), ...scores2.map(Math.abs));
const arrowScale = maxAbsScore * 0.8;
const axisLimit = Math.ceil(maxAbsScore * 1.15 * 10) / 10;

const circlePoints = Array.from({ length: 145 }, (_, i) => {
  const theta = (i / 144) * 2 * Math.PI;
  return [Math.cos(theta) * arrowScale, Math.sin(theta) * arrowScale];
});

// Each name sits beyond its arrow tip, anchored on the side facing away from
// the tip, so the head stays visible; a halo keeps the text legible over marks.
const loadingsData = FEATURES.map((name, j) => {
  const x = loadings1[j] * arrowScale;
  const y = loadings2[j] * arrowScale;
  const angle = Math.atan2(y, x);
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  return {
    name,
    coords: [
      [0, 0],
      [x, y],
    ],
    label: {
      show: true,
      formatter: () => name,
      color: t.ink,
      fontSize: 16,
      fontWeight: 600,
      position: "end",
      distance: [cos * 38, -sin * 38],
      align: cos > 0.35 ? "left" : cos < -0.35 ? "right" : "center",
      verticalAlign: sin > 0.35 ? "bottom" : sin < -0.35 ? "top" : "middle",
      textBorderColor: t.pageBg,
      textBorderWidth: 4,
    },
  };
});

const groupSeries = groups.map((g, gi) => ({
  name: g,
  type: "scatter",
  data: scores1.flatMap((x, i) => (rows[i][LINE] === g ? [[x, scores2[i]]] : [])),
  symbolSize: 16,
  itemStyle: { color: t.palette[gi], opacity: 0.75, borderColor: t.pageBg, borderWidth: 1.5 },
  z: 5,
}));

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "biplot-pca · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 24, fontWeight: 500 },
  },
  legend: {
    top: 72,
    left: "center",
    // The score groups and the correlation circle; the loading series has its
    // own arrow labels on the plot.
    data: [...groups, CIRCLE_LABEL],
    textStyle: { color: t.ink, fontSize: 15 },
    itemGap: 28,
    itemWidth: 22,
    itemHeight: 14,
  },
  grid: { left: 170, right: 50, top: 130, bottom: 90 },
  xAxis: {
    type: "value",
    min: -axisLimit,
    max: axisLimit,
    name: `PC1 (${(varRatio1 * 100).toFixed(1)}%)`,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: true, lineStyle: { color: t.inkSoft, width: 1, opacity: 0.35 } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: -axisLimit,
    max: axisLimit,
    name: `PC2 (${(varRatio2 * 100).toFixed(1)}%)`,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: true, lineStyle: { color: t.inkSoft, width: 1, opacity: 0.35 } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => {
      if (params.seriesType !== "scatter") return "";
      const [pc1v, pc2v] = params.value;
      return `<b>${params.seriesName}</b><br/>PC1 ${pc1v.toFixed(2)}, PC2 ${pc2v.toFixed(2)}`;
    },
  },
  series: [
    {
      name: CIRCLE_LABEL,
      type: "line",
      data: circlePoints,
      showSymbol: false,
      smooth: true,
      lineStyle: { type: "dashed", width: 1.5, color: t.inkSoft, opacity: 0.7 },
      itemStyle: { color: t.inkSoft },
      silent: true,
      z: 1,
      tooltip: { show: false },
    },
    {
      name: "Variable loadings",
      type: "lines",
      coordinateSystem: "cartesian2d",
      data: loadingsData,
      itemStyle: { color: t.ink },
      lineStyle: { color: t.ink, width: 2.5, opacity: 0.9 },
      symbol: ["none", "arrow"],
      symbolSize: [0, 14],
      silent: true,
      z: 10,
    },
    ...groupSeries,
  ],
});
