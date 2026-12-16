// anyplot.ai
// contour-decision-boundary: Decision Boundary Classifier Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-04

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
const K_NEIGHBORS = 5; // neighbors voting in the k-NN classifier
const MESH_COLS = 200; // mesh columns (spec: 100x100 to 200x200)
const MESH_MARGIN = 0.08; // share of each feature's range the plane extends past the data
const REGION_TINT = t.theme === "light" ? 0.22 : 0.3; // share of the class color mixed into the page color

// Columns: set these to your data's column names
const X1 = "Monthly Spend ($)"; // role: X1
const X2 = "Visits per Month"; // role: X2
const Y = "Customer segment"; // role: y

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function gaussian(rng) {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

const rng = makeLcg(42);
const segments = [
  { name: "Budget", spendMean: 25, spendSd: 9, visitMean: 3.0, visitSd: 1.0 },
  { name: "Regular", spendMean: 60, spendSd: 11, visitMean: 6.2, visitSd: 1.3 },
  { name: "Premium", spendMean: 102, spendSd: 13, visitMean: 9.6, visitSd: 1.2 },
];
const data = segments.flatMap((segment) =>
  Array.from({ length: 50 }, () => ({
    [X1]: segment.spendMean + gaussian(rng) * segment.spendSd,
    [X2]: segment.visitMean + gaussian(rng) * segment.visitSd,
    [Y]: segment.name,
  })),
);

// Plot: reads only data and the constants above
const classes = [...new Set(data.map((d) => d[Y]))];
const classOf = data.map((d) => classes.indexOf(d[Y]));

// k-NN classifier on standardized features
function meanStd(values) {
  const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
  const variance = values.reduce((sum, v) => sum + (v - mean) * (v - mean), 0) / values.length;
  return [mean, Math.sqrt(variance)];
}

const x1Values = data.map((d) => d[X1]);
const x2Values = data.map((d) => d[X2]);
const [x1Mean, x1Sd] = meanStd(x1Values);
const [x2Mean, x2Sd] = meanStd(x2Values);
const x1Z = x1Values.map((v) => (v - x1Mean) / x1Sd);
const x2Z = x2Values.map((v) => (v - x2Mean) / x2Sd);

function knnPredict(a, b, excludeIndex) {
  const distances = [];
  for (let i = 0; i < x1Z.length; i++) {
    if (i === excludeIndex) continue;
    distances.push([(a - x1Z[i]) ** 2 + (b - x2Z[i]) ** 2, classOf[i]]);
  }
  distances.sort((p, q) => p[0] - q[0]);
  const votes = new Array(classes.length).fill(0);
  for (let i = 0; i < K_NEIGHBORS; i++) votes[distances[i][1]] += 1;
  return votes.indexOf(Math.max(...votes));
}

// Leave-one-out prediction flags every training point as correct or misclassified
const predicted = classOf.map((_, i) => knnPredict(x1Z[i], x2Z[i], i));

// Mesh over the plotted plane; chart margins are fixed so the cell size in pixels is known
const margins = { top: 78, right: 36, bottom: 120, left: 96 };
const plotW = size.width - margins.left - margins.right;
const plotH = size.height - margins.top - margins.bottom;
const x1Span = Math.max(...x1Values) - Math.min(...x1Values);
const x2Span = Math.max(...x2Values) - Math.min(...x2Values);
const x1Min = Math.min(...x1Values) - MESH_MARGIN * x1Span;
const x1Max = Math.max(...x1Values) + MESH_MARGIN * x1Span;
const x2Min = Math.min(...x2Values) - MESH_MARGIN * x2Span;
const x2Max = Math.max(...x2Values) + MESH_MARGIN * x2Span;
const meshRows = Math.round((MESH_COLS * plotH) / plotW);
const cellHalf = plotW / MESH_COLS / 2 + 0.5;

const meshPoints = classes.map(() => []);
for (let i = 0; i < MESH_COLS; i++) {
  const a = x1Min + ((i + 0.5) * (x1Max - x1Min)) / MESH_COLS;
  for (let j = 0; j < meshRows; j++) {
    const b = x2Min + ((j + 0.5) * (x2Max - x2Min)) / meshRows;
    meshPoints[knnPredict((a - x1Mean) / x1Sd, (b - x2Mean) / x2Sd, -1)].push([a, b]);
  }
}

// Opaque tint of a class color over the page color: cells abut without compounding alpha
function tint(hex, share) {
  const mix = (from, to) => Math.round(from + (to - from) * share);
  const page = parseInt(t.pageBg.slice(1), 16);
  const color = parseInt(hex.slice(1), 16);
  const channel = (shift) => mix((page >> shift) & 255, (color >> shift) & 255);
  return `rgb(${channel(16)},${channel(8)},${channel(0)})`;
}

const regionSeries = classes.map((name, c) => ({
  type: "scatter",
  name: name + " region",
  data: meshPoints[c],
  marker: { symbol: "square", radius: cellHalf, fillColor: tint(t.palette[c % t.palette.length], REGION_TINT), lineWidth: 0 },
  enableMouseTracking: false,
  showInLegend: false,
  states: { hover: { enabled: false }, inactive: { enabled: false } },
}));

const trainingSeries = classes.map((name, c) => ({
  type: "scatter",
  name,
  color: t.palette[c],
  marker: { symbol: "circle", radius: 6, lineWidth: 1, lineColor: t.pageBg },
  data: data.flatMap((d, i) => (classOf[i] === c && predicted[i] === c ? [[d[X1], d[X2]]] : [])),
  states: { hover: { enabled: false } },
}));

const misclassified = data.flatMap((d, i) =>
  predicted[i] === classOf[i] ? [] : [{ x: d[X1], y: d[X2], color: t.palette[classOf[i]] }],
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: margins.top,
    marginRight: margins.right,
    marginBottom: margins.bottom,
    marginLeft: margins.left,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "contour-decision-boundary · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "5-NN decision regions · diamonds mark leave-one-out misclassifications",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: X1, style: { color: t.inkSoft, fontSize: "16px" } },
    min: x1Min,
    max: x1Max,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: X2, style: { color: t.inkSoft, fontSize: "16px" } },
    min: x2Min,
    max: x2Max,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    verticalAlign: "bottom",
    y: 6,
    symbolRadius: 6,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { pointFormat: "Spend: {point.x:.0f}<br/>Visits: {point.y:.1f}" },
  plotOptions: { series: { animation: false } },
  series: [
    ...regionSeries,
    ...trainingSeries,
    {
      type: "scatter",
      name: "Misclassified (true class color)",
      color: t.inkSoft,
      marker: { symbol: "diamond", radius: 8, lineWidth: 2, lineColor: t.ink },
      data: misclassified,
      states: { hover: { enabled: false } },
    },
  ],
});
