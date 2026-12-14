// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STUDY = "Study"; // role: study
const EFFECT = "Risk ratio"; // role: effect_size
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper
const WEIGHT = "Weight (%)"; // role: weight

// Data: meta-analysis of randomized controlled trials, drug vs. placebo, risk
// ratio for the primary outcome. The null effect for a ratio measure is RR = 1.
// The pooled estimate is computed from these rows below.
const data = [
  { [STUDY]: "Chen 2015", [EFFECT]: 0.72, [CI_LOWER]: 0.55, [CI_UPPER]: 0.94, [WEIGHT]: 12 },
  { [STUDY]: "Kumar 2016", [EFFECT]: 0.85, [CI_LOWER]: 0.68, [CI_UPPER]: 1.08, [WEIGHT]: 15 },
  { [STUDY]: "Silva 2017", [EFFECT]: 0.63, [CI_LOWER]: 0.44, [CI_UPPER]: 0.9, [WEIGHT]: 9 },
  { [STUDY]: "Fischer 2019", [EFFECT]: 0.91, [CI_LOWER]: 0.75, [CI_UPPER]: 1.12, [WEIGHT]: 18 },
  { [STUDY]: "Tanaka 2020", [EFFECT]: 0.77, [CI_LOWER]: 0.6, [CI_UPPER]: 0.99, [WEIGHT]: 14 },
  { [STUDY]: "Okafor 2021", [EFFECT]: 0.68, [CI_LOWER]: 0.5, [CI_UPPER]: 0.93, [WEIGHT]: 11 },
  { [STUDY]: "Rossi 2022", [EFFECT]: 0.8, [CI_LOWER]: 0.64, [CI_UPPER]: 1.0, [WEIGHT]: 16 },
];

// Plot: reads only data and the constants above
const nullEffect = 1;
const POOLED_NAME = "Pooled Estimate";
const Z95 = 1.959964;

// Fixed-effect inverse-variance pooling on the log scale: each study's standard
// error comes from its interval, the pooled interval from the summed precision.
const complete = data.filter((d) => d[EFFECT] != null && d[CI_LOWER] != null && d[CI_UPPER] != null);
const logSe = (d) => (Math.log(d[CI_UPPER]) - Math.log(d[CI_LOWER])) / (2 * Z95);
const precision = complete.map((d) => 1 / logSe(d) ** 2);
const totalPrecision = precision.reduce((a, b) => a + b, 0);
const pooledLog = complete.reduce((sum, d, i) => sum + precision[i] * Math.log(d[EFFECT]), 0) / totalPrecision;
const pooledSe = 1 / Math.sqrt(totalPrecision);
const pooled = {
  [STUDY]: POOLED_NAME,
  [EFFECT]: Math.exp(pooledLog),
  [CI_LOWER]: Math.exp(pooledLog - Z95 * pooledSe),
  [CI_UPPER]: Math.exp(pooledLog + Z95 * pooledSe),
};

const studyRows = data;
const pooledIndex = studyRows.length;
const weights = studyRows.map((r) => r[WEIGHT]).filter((w) => w != null);
const minWeight = Math.min(...weights);
const weightSpan = Math.max(...weights) - minWeight || 1;
const weightShare = (weight) => ((weight ?? minWeight) - minWeight) / weightSpan;
const markerRadius = (weight) => 6 + weightShare(weight) * 10;
// CI whisker thickness echoes the same weight scale as the marker radius, so a
// heavy study (e.g. Fischer 2019) reads as "more precise" via both encodings.
const whiskerLineWidth = (weight) => 1.5 + weightShare(weight) * 2.5;
const bounds = [...studyRows, pooled];
const lowers = bounds.map((r) => r[CI_LOWER]).filter((v) => v != null);
const uppers = bounds.map((r) => r[CI_UPPER]).filter((v) => v != null);
const axisMin = Math.floor(Math.min(...lowers) * 10) / 10;
const axisMax = Math.ceil(Math.max(...uppers) * 10) / 10;

// Each whisker series draws the CI line plus a short perpendicular end-cap at
// both bounds (classic forest-plot styling), using null points to break the
// path into three disconnected segments: low cap, main line, high cap.
const capHalfWidth = 0.12;
const whiskerSeries = studyRows.map((row, index) => ({
  type: "line",
  data: [
    [index - capHalfWidth, row[CI_LOWER]],
    [index + capHalfWidth, row[CI_LOWER]],
    [index, null],
    [index, row[CI_LOWER]],
    [index, row[CI_UPPER]],
    [index, null],
    [index - capHalfWidth, row[CI_UPPER]],
    [index + capHalfWidth, row[CI_UPPER]],
  ],
  color: Highcharts.color(t.palette[0]).setOpacity(0.55).get(),
  lineWidth: whiskerLineWidth(row[WEIGHT]),
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  animation: false,
}));

const ciLabelFormatter = function () {
  const fmt = (v) => (v == null ? "n/a" : v.toFixed(2));
  return `${fmt(this.y)} (${fmt(this.point.low)}–${fmt(this.point.high)})`;
};

const studySeries = {
  name: "Study estimate",
  type: "scatter",
  color: t.palette[0],
  data: studyRows.map((r, index) => ({
    x: index,
    y: r[EFFECT],
    low: r[CI_LOWER],
    high: r[CI_UPPER],
    marker: { radius: markerRadius(r[WEIGHT]) },
  })),
  marker: { symbol: "circle", lineWidth: 1, lineColor: t.pageBg },
  dataLabels: {
    enabled: true,
    formatter: ciLabelFormatter,
    style: { color: t.inkSoft, fontSize: "12px", fontWeight: "400", textOutline: "none" },
    verticalAlign: "bottom",
    y: -12,
  },
  zIndex: 5,
  animation: false,
};

// The pooled diamond is a stacked pair of area series over the row axis: the
// transparent base runs along the diamond's lower edge and the filled layer on
// top spans lower to upper bound, so the left and right tips sit on the bounds.
const diamondHalfHeight = 0.32;
const diamondX = [pooledIndex - diamondHalfHeight, pooledIndex, pooledIndex + diamondHalfHeight];
const diamondBase = [pooled[EFFECT], pooled[CI_LOWER], pooled[EFFECT]];
const diamondSpan = [0, pooled[CI_UPPER] - pooled[CI_LOWER], 0];
const diamondLayer = (name, values, fill) => ({
  type: "area",
  name,
  data: diamondX.map((x, i) => [x, values[i]]),
  stacking: "normal",
  color: t.ink,
  fillColor: fill,
  lineWidth: 2,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  zIndex: 6,
  animation: false,
});

// Carries the legend glyph and the value label of the pooled row; its single
// point is hidden because the stacked areas draw the diamond.
const pooledSeries = {
  name: "Pooled estimate",
  type: "scatter",
  color: t.ink,
  data: [
    {
      x: pooledIndex,
      y: pooled[EFFECT],
      low: pooled[CI_LOWER],
      high: pooled[CI_UPPER],
      marker: { enabled: false },
    },
  ],
  marker: { symbol: "diamond", radius: 7, lineWidth: 1, lineColor: t.pageBg },
  dataLabels: {
    enabled: true,
    formatter: ciLabelFormatter,
    style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
    verticalAlign: "bottom",
    y: -30,
  },
  zIndex: 7,
  animation: false,
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    inverted: true,
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "forest-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "25px", fontWeight: "600" },
  },
  xAxis: {
    categories: [...studyRows.map((row) => row[STUDY]), POOLED_NAME],
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: axisMin,
    max: axisMax,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 0.1,
    reversedStacks: false,
    title: { text: EFFECT, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: nullEffect,
        color: t.inkSoft,
        dashStyle: "Dash",
        width: 2,
        zIndex: 4,
        label: {
          text: "No effect (RR = 1)",
          rotation: 0,
          align: "right",
          verticalAlign: "top",
          x: -8,
          y: 20,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [
    ...whiskerSeries,
    diamondLayer("Pooled lower edge", diamondBase, "transparent"),
    diamondLayer("Pooled interval", diamondSpan, t.ink),
    studySeries,
    pooledSeries,
  ],
});
