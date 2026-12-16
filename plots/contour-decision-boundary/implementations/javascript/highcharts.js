// anyplot.ai
// contour-decision-boundary: Decision Boundary Classifier Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-04

const t = window.ANYPLOT_TOKENS;

// Constants
const K_NEIGHBORS = 5; // nearest neighbors that vote on a class
const MARGIN = 0.08; // share of each feature's range kept as empty border
const MESH_COLS = 400; // vertical strips of the region fill
const MESH_ROWS = 160; // probe rows per strip; class changes are bisected exactly
const REGION_TINT = 0.24; // share of the class color mixed into the page color

// Columns: set these to your data's column names
const SPEND = "Monthly Spend ($)"; // role: X1
const VISITS = "Visits per Month"; // role: X2
const SEGMENT = "Customer Segment"; // role: y

// Data: synthetic customer segments, replace with your own records, one object per row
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
const segmentSpecs = [
  { name: "Budget", spendMean: 25, spendSd: 9, visitMean: 3.0, visitSd: 1.0 },
  { name: "Regular", spendMean: 60, spendSd: 11, visitMean: 6.2, visitSd: 1.3 },
  { name: "Premium", spendMean: 102, spendSd: 13, visitMean: 9.6, visitSd: 1.2 },
];
const data = segmentSpecs.flatMap((spec) =>
  Array.from({ length: 50 }, () => ({
    [SPEND]: spec.spendMean + gaussian(rng) * spec.spendSd,
    [VISITS]: spec.visitMean + gaussian(rng) * spec.visitSd,
    [SEGMENT]: spec.name,
  })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SPEND] != null && d[VISITS] != null && d[SEGMENT] != null);
const classNames = [...new Set(rows.map((d) => d[SEGMENT]))];
const trainClass = rows.map((d) => classNames.indexOf(d[SEGMENT]));
const trainSpend = rows.map((d) => d[SPEND]);
const trainVisits = rows.map((d) => d[VISITS]);

function meanStd(values) {
  const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
  const variance = values.reduce((sum, v) => sum + (v - mean) * (v - mean), 0) / values.length;
  return [mean, Math.sqrt(variance) || 1];
}

// k-NN on standardized features, so both axes weigh equally in the distance
const [spendMean, spendSd] = meanStd(trainSpend);
const [visitMean, visitSd] = meanStd(trainVisits);
const trainSpendZ = trainSpend.map((v) => (v - spendMean) / spendSd);
const trainVisitZ = trainVisits.map((v) => (v - visitMean) / visitSd);
const kNeighbors = Math.max(1, Math.min(K_NEIGHBORS, rows.length - 1));

function knnPredict(spend, visits, excludeIndex) {
  const spendZ = (spend - spendMean) / spendSd;
  const visitZ = (visits - visitMean) / visitSd;
  const distances = [];
  for (let i = 0; i < trainSpendZ.length; i++) {
    if (i === excludeIndex) continue;
    const dSpend = spendZ - trainSpendZ[i];
    const dVisit = visitZ - trainVisitZ[i];
    distances.push([dSpend * dSpend + dVisit * dVisit, trainClass[i]]);
  }
  distances.sort((a, b) => a[0] - b[0]);
  const votes = new Array(classNames.length).fill(0);
  for (let i = 0; i < kNeighbors; i++) votes[distances[i][1]] += 1;
  let best = 0;
  for (let c = 1; c < votes.length; c++) if (votes[c] > votes[best]) best = c;
  return best;
}

// Leave-one-out prediction flags every training point as correct or misclassified
const trainPredicted = trainClass.map((_, i) => knnPredict(trainSpend[i], trainVisits[i], i));

const spendLow = Math.min(...trainSpend);
const visitLow = Math.min(...trainVisits);
const spendMin = spendLow - MARGIN * (Math.max(...trainSpend) - spendLow);
const spendMax = Math.max(...trainSpend) + MARGIN * (Math.max(...trainSpend) - spendLow);
const visitMin = visitLow - MARGIN * (Math.max(...trainVisits) - visitLow);
const visitMax = Math.max(...trainVisits) + MARGIN * (Math.max(...trainVisits) - visitLow);

// Region fill: one thin vertical strip per mesh column and class run. A run ends at the
// bisected class change, so the frontier is exact vertically and only steps by a strip
// width (a few pixels) sideways.
const regionLines = classNames.map(() => []);
const rowStep = (visitMax - visitMin) / MESH_ROWS;
for (let i = 0; i < MESH_COLS; i++) {
  const spend = spendMin + ((i + 0.5) * (spendMax - spendMin)) / MESH_COLS;
  let current = knnPredict(spend, visitMin, -1);
  let runStart = visitMin;
  for (let j = 1; j <= MESH_ROWS; j++) {
    const visits = visitMin + j * rowStep;
    const predicted = knnPredict(spend, visits, -1);
    if (predicted === current) continue;
    let lo = visits - rowStep;
    let hi = visits;
    for (let step = 0; step < 9; step++) {
      const mid = (lo + hi) / 2;
      if (knnPredict(spend, mid, -1) === current) lo = mid;
      else hi = mid;
    }
    const boundary = (lo + hi) / 2;
    regionLines[current].push([spend, runStart], [spend, boundary], { x: spend, y: null });
    runStart = boundary;
    current = predicted;
  }
  regionLines[current].push([spend, runStart], [spend, visitMax], { x: spend, y: null });
}

// Opaque tints (class color mixed into the page color) keep overlapping strips seamless
const tint = (color) => Highcharts.color(t.pageBg).tweenTo(Highcharts.color(color), REGION_TINT);
const stripWidth = (1.25 * (window.ANYPLOT_SIZE.width - 150)) / MESH_COLS;

const regionSeries = classNames.map((name, c) => ({
  type: "line",
  name: name + " region",
  data: regionLines[c],
  color: tint(t.palette[c]),
  lineWidth: stripWidth,
  linecap: "butt",
  cropThreshold: Infinity,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  states: { hover: { enabled: false }, inactive: { enabled: false } },
}));

const circleMarker = { symbol: "circle", radius: 6, lineWidth: 1, lineColor: t.pageBg };
const trainingSeries = classNames.map((name, c) => ({
  type: "scatter",
  name,
  color: t.palette[c],
  marker: circleMarker,
  data: rows.flatMap((_, i) => (trainClass[i] === c && trainPredicted[i] === c ? [[trainSpend[i], trainVisits[i]]] : [])),
  states: { hover: { enabled: false } },
}));

const missedSeries = {
  type: "scatter",
  name: "Misclassified (true class color)",
  color: t.inkSoft,
  marker: { symbol: "diamond", radius: 8, lineWidth: 2, lineColor: t.ink, fillColor: t.inkSoft },
  data: rows.flatMap((_, i) =>
    trainPredicted[i] === trainClass[i]
      ? []
      : [{ x: trainSpend[i], y: trainVisits[i], marker: { fillColor: t.palette[trainClass[i]] } }],
  ),
  states: { hover: { enabled: false } },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "contour-decision-boundary · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${kNeighbors}-NN decision regions · diamonds mark leave-one-out misclassifications`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: SPEND, style: { color: t.inkSoft, fontSize: "16px" } },
    min: spendMin,
    max: spendMax,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: VISITS, style: { color: t.inkSoft, fontSize: "16px" } },
    min: visitMin,
    max: visitMax,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    pointFormat: "Spend: {point.x:.0f}<br/>Visits: {point.y:.1f}",
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [...regionSeries, ...trainingSeries, missedSeries],
});
