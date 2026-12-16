// anyplot.ai
// biplot-pca: PCA Biplot with Scores and Loading Vectors
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-01
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURES = ["Temperature", "Pressure", "Vibration", "Humidity", "Throughput"]; // role: feature_
const LINE = "Production line"; // role: labels

// Data: replace this block with your own records, one object per row
// Five correlated process-quality measurements from three production lines,
// generated from two latent factors so PC1/PC2 recover most of the variance.
const data = (() => {
  // Seeded generator: the browser has no seeded RNG
  let state = 42;
  const rand = () => {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
  const randNormal = () => Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
  const lines = [
    { name: "Line A", f1: 1.6, f2: 0.0, n: 30 },
    { name: "Line B", f1: -1.1, f2: 1.3, n: 30 },
    { name: "Line C", f1: -0.2, f2: -1.4, n: 30 },
  ];
  const rows = [];
  lines.forEach((g) => {
    for (let i = 0; i < g.n; i++) {
      const f1 = g.f1 + randNormal() * 0.9;
      const f2 = g.f2 + randNormal() * 0.9;
      rows.push({
        [LINE]: g.name,
        [FEATURES[0]]: 70 + 2.2 * f1 + 0.5 * randNormal(), // °C
        [FEATURES[1]]: 120 + 1.6 * f1 + 0.6 * f2 + 0.5 * randNormal(), // kPa
        [FEATURES[2]]: 3 - 1.8 * f1 + 0.4 * randNormal(), // mm/s
        [FEATURES[3]]: 45 + 1.7 * f2 + 0.5 * randNormal(), // %
        [FEATURES[4]]: 200 - 1.3 * f2 + 0.5 * f1 + 0.5 * randNormal(), // units/hr
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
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

// Top-2 eigenpairs of the correlation matrix by power iteration with Hotelling
// deflation: no JavaScript runtime here has an eigen decomposition.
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

// Scores: standardized data projected on each eigenvector. Correlation loadings:
// eigenvector * sqrt(eigenvalue), the correlation of each variable with the
// component, so they fit inside the unit circle.
let scores1 = z.map((row) => dot(row, pc1.vector));
let scores2 = z.map((row) => dot(row, pc2.vector));
let loadings1 = pc1.vector.map((v) => v * Math.sqrt(pc1.value));
let loadings2 = pc2.vector.map((v) => v * Math.sqrt(pc2.value));

// PCA sign is arbitrary: orient the axes so the first group reads on +PC1 and
// the second on +PC2.
const meanOf = (vals, group) => {
  const sel = vals.filter((_, i) => rows[i][LINE] === group);
  return sel.reduce((s, v) => s + v, 0) / sel.length;
};
if (meanOf(scores1, groups[0]) < 0) {
  scores1 = scores1.map((v) => -v);
  loadings1 = loadings1.map((v) => -v);
}
if (groups.length > 1 && meanOf(scores2, groups[1]) < 0) {
  scores2 = scores2.map((v) => -v);
  loadings2 = loadings2.map((v) => -v);
}

const varRatio1 = pc1.value / nFeat;
const varRatio2 = pc2.value / nFeat;

// One common factor scales every loading into the score cloud; equal PC1/PC2
// ranges keep the vector angles meaningful.
const maxAbsScore = Math.max(...scores1.map(Math.abs), ...scores2.map(Math.abs));
const arrowScale = maxAbsScore * 0.8;
const axisLimit = Math.ceil(maxAbsScore * 1.15 * 10) / 10;

const CIRCLE_NAME = "Correlation circle (r = 1)";
const circlePoints = Array.from({ length: 145 }, (_, i) => {
  const theta = (i / 144) * 2 * Math.PI;
  return [Math.cos(theta) * arrowScale, Math.sin(theta) * arrowScale];
});

const tips = FEATURES.map((_, j) => [loadings1[j] * arrowScale, loadings2[j] * arrowScale]);
const arrows = tips.map((tip) => ({
  coords: [
    [0, 0],
    tip,
  ],
}));

// Names sit beyond the arrow tip, on the side with the fewest score points
// under the label (about 90 CSS px per axis unit; label 16 px bold).
const pxPerUnit = 900 / (2 * axisLimit);
const labelSide = ([x, y], name) => {
  const w = (name.length * 10 + 14) / pxPerUnit;
  const h = 26 / pxPerUnit;
  const gap = 16 / pxPerUnit;
  const boxes = {
    right: [x + gap, x + gap + w, y - h / 2, y + h / 2],
    left: [x - gap - w, x - gap, y - h / 2, y + h / 2],
    top: [x - w / 2, x + w / 2, y + gap, y + gap + h],
    bottom: [x - w / 2, x + w / 2, y - gap - h, y - gap],
  };
  const natural = Math.abs(x) >= Math.abs(y) * 0.6 ? (x >= 0 ? "right" : "left") : y >= 0 ? "top" : "bottom";
  const cost = (side) => {
    const [x0, x1, y0, y1] = boxes[side];
    return scores1.filter((px, i) => px > x0 - 0.2 && px < x1 + 0.2 && scores2[i] > y0 - 0.2 && scores2[i] < y1 + 0.2).length;
  };
  return ["right", "left", "top", "bottom"].reduce(
    (best, side) => (cost(side) < cost(best) || (cost(side) === cost(best) && side === natural) ? side : best),
    natural
  );
};
const labelPoints = FEATURES.map((name, j) => ({
  value: tips[j],
  label: { position: labelSide(tips[j], name), formatter: name },
}));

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
    top: 80,
    left: "center",
    data: [...groups, { name: CIRCLE_NAME, icon: "path://M0 6h6v2H0z M10 6h6v2h-6z M20 6h6v2h-6z M0 0v0 M26 14v0", itemStyle: { color: t.inkSoft } }],
    textStyle: { color: t.ink, fontSize: 15 },
    itemGap: 28,
    itemWidth: 26,
    itemHeight: 14,
  },
  grid: { left: 170, right: 130, top: 140, bottom: 90 },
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
      if (params.seriesType !== "scatter" || params.name === "label") return "";
      const [pc1v, pc2v] = params.value;
      return `<b>${params.seriesName}</b><br/>PC1 ${pc1v.toFixed(2)}, PC2 ${pc2v.toFixed(2)}`;
    },
  },
  series: [
    {
      name: CIRCLE_NAME,
      type: "line",
      data: circlePoints,
      showSymbol: false,
      symbol: "none",
      smooth: true,
      lineStyle: { type: "dashed", width: 2, color: t.inkSoft, opacity: 0.7 },
      itemStyle: { color: t.inkSoft },
      silent: true,
      z: 1,
      tooltip: { show: false },
    },
    {
      type: "lines",
      coordinateSystem: "cartesian2d",
      data: arrows,
      lineStyle: { color: t.ink, width: 2.5, opacity: 0.9 },
      itemStyle: { color: t.ink },
      symbol: ["none", "arrow"],
      symbolSize: [0, 14],
      silent: true,
      z: 10,
    },
    {
      // Invisible anchors at the arrow tips that carry the variable names
      type: "scatter",
      name: "label",
      data: labelPoints,
      symbolSize: 0,
      silent: true,
      tooltip: { show: false },
      label: {
        show: true,
        distance: 14,
        color: t.ink,
        fontSize: 16,
        fontWeight: 600,
        textBorderColor: t.pageBg,
        textBorderWidth: 4,
      },
      z: 11,
    },
    ...groupSeries,
  ],
});
