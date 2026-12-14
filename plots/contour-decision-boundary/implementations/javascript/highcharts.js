// anyplot.ai
// contour-decision-boundary: Decision Boundary Classifier Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-04

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPEND = "Monthly Spend ($)"; // role: X1
const VISITS = "Visits per Month"; // role: X2
const SEGMENT = "Segment"; // role: y

// Data
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

const rng = makeLcg(42);
const gaussian = () =>
  Math.sqrt(-2 * Math.log(Math.max(rng(), 1e-9))) * Math.cos(2 * Math.PI * rng());

const data = [
  { name: "Budget", spendMean: 25, spendSd: 9, visitMean: 3.0, visitSd: 1.0 },
  { name: "Regular", spendMean: 60, spendSd: 11, visitMean: 6.2, visitSd: 1.3 },
  { name: "Premium", spendMean: 102, spendSd: 13, visitMean: 9.6, visitSd: 1.2 },
].flatMap((s) =>
  Array.from({ length: 50 }, () => ({
    [SPEND]: s.spendMean + gaussian() * s.spendSd,
    [VISITS]: s.visitMean + gaussian() * s.visitSd,
    [SEGMENT]: s.name,
  })),
);

// Plot: k-NN classifier (k=5) on standardized features, evaluated on a dense mesh
const segments = [...new Set(data.map((d) => d[SEGMENT]))];
const trainClass = data.map((d) => segments.indexOf(d[SEGMENT]));

const meanStd = (values) => {
  const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
  const variance = values.reduce((sum, v) => sum + (v - mean) ** 2, 0) / values.length;
  return [mean, Math.sqrt(variance)];
};
const [spendMean, spendSd] = meanStd(data.map((d) => d[SPEND]));
const [visitMean, visitSd] = meanStd(data.map((d) => d[VISITS]));
const trainSpendZ = data.map((d) => (d[SPEND] - spendMean) / spendSd);
const trainVisitZ = data.map((d) => (d[VISITS] - visitMean) / visitSd);

const K_NEIGHBORS = 5;

function knnPredict(spendZ, visitZ, excludeIndex) {
  const distances = [];
  for (let i = 0; i < trainSpendZ.length; i++) {
    if (i === excludeIndex) continue;
    const dSpend = spendZ - trainSpendZ[i];
    const dVisit = visitZ - trainVisitZ[i];
    distances.push([dSpend * dSpend + dVisit * dVisit, trainClass[i]]);
  }
  distances.sort((a, b) => a[0] - b[0]);
  const votes = new Array(segments.length).fill(0);
  for (let i = 0; i < K_NEIGHBORS; i++) votes[distances[i][1]] += 1;
  return votes.indexOf(Math.max(...votes));
}

// Leave-one-out prediction flags every training point as correct or misclassified.
const trainPredicted = trainClass.map((_, i) => knnPredict(trainSpendZ[i], trainVisitZ[i], i));

const spendVals = data.map((d) => d[SPEND]);
const visitVals = data.map((d) => d[VISITS]);
const margin = 0.08;
const spendLo = Math.min(...spendVals);
const spendHi = Math.max(...spendVals);
const visitLo = Math.min(...visitVals);
const visitHi = Math.max(...visitVals);
const spendMin = spendLo - margin * (spendHi - spendLo);
const spendMax = spendHi + margin * (spendHi - spendLo);
const visitMin = visitLo - margin * (visitHi - visitLo);
const visitMax = visitHi + margin * (visitHi - visitLo);

const gridCols = 180;
const gridRows = 101;
const cellW = (spendMax - spendMin) / gridCols;
const cellH = (visitMax - visitMin) / gridRows;

// Classify the mesh: one opaque square per cell.
const regionPoints = segments.map(() => []);
for (let j = 0; j < gridRows; j++) {
  const visits = visitMin + (j + 0.5) * cellH;
  const visitZ = (visits - visitMean) / visitSd;
  for (let i = 0; i < gridCols; i++) {
    const spend = spendMin + (i + 0.5) * cellW;
    regionPoints[knnPredict((spend - spendMean) / spendSd, visitZ, -1)].push([spend, visits]);
  }
}

// Opaque tint = class color blended into the page color. Same-colored opaque squares
// that overlap by a pixel leave no alpha seams and no checkerboard texture.
const hexToRgb = (hex) => [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
const REGION_STRENGTH = 0.3;
const tint = (hex) => {
  const [r, g, b] = hexToRgb(hex);
  const [pr, pg, pb] = hexToRgb(t.pageBg);
  const mix = (c, p) => Math.round(p + (c - p) * REGION_STRENGTH);
  return `rgb(${mix(r, pr)},${mix(g, pg)},${mix(b, pb)})`;
};
const size = window.ANYPLOT_SIZE;
const cellRadius = Math.ceil(Math.max((size.width - 120) / gridCols, (size.height - 170) / gridRows) / 2) + 1;

const regionSeries = segments.map((segment, classIndex) => {
  const color = tint(t.palette[classIndex % t.palette.length]);
  return {
    type: "scatter",
    name: segment + " region",
    data: regionPoints[classIndex],
    marker: { symbol: "square", radius: cellRadius, fillColor: color, lineWidth: 0 },
    enableMouseTracking: false,
    showInLegend: false,
    states: { hover: { enabled: false }, inactive: { enabled: false } },
    zIndex: 0,
  };
});

const trainingSeries = segments.map((segment, classIndex) => ({
  type: "scatter",
  name: segment,
  color: t.palette[classIndex % t.palette.length],
  marker: { symbol: "circle", radius: 6, lineWidth: 1, lineColor: t.pageBg },
  zIndex: 2,
  data: data
    .map((d, i) => ({ d, i }))
    .filter(({ i }) => trainClass[i] === classIndex)
    .map(({ d, i }) => ({
      x: d[SPEND],
      y: d[VISITS],
      marker:
        trainPredicted[i] === trainClass[i]
          ? { symbol: "circle", radius: 6, lineWidth: 1, lineColor: t.pageBg }
          : { symbol: "diamond", radius: 9, lineWidth: 2, lineColor: t.ink },
    })),
  states: { hover: { enabled: false } },
}));

const axisStyle = (title) => ({
  title: { text: title, style: { color: t.inkSoft, fontSize: "16px" } },
  startOnTick: false,
  endOnTick: false,
  lineColor: t.inkSoft,
  tickColor: t.inkSoft,
  gridLineWidth: 0,
  labels: { style: { color: t.inkSoft, fontSize: "14px" } },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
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
  xAxis: { ...axisStyle(SPEND), min: spendMin, max: spendMax },
  yAxis: { ...axisStyle(VISITS), min: visitMin, max: visitMax },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "14px" }, itemHoverStyle: { color: t.ink } },
  tooltip: { pointFormat: "Spend: {point.x:.0f}<br/>Visits: {point.y:.1f}" },
  plotOptions: { series: { animation: false } },
  series: [...regionSeries, ...trainingSeries],
});
