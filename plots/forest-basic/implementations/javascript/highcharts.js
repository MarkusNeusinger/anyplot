// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STUDY = "Study"; // role: study
const EFFECT = "Risk ratio"; // role: effect_size
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper
const WEIGHT = "Weight (%)"; // role: weight

// Data: meta-analysis of randomized controlled trials, drug vs. placebo, risk
// ratio for the primary outcome. The last row is the pooled estimate (no
// weight). The null effect for a ratio measure is RR = 1.
const data = [
  { [STUDY]: "Chen 2015", [EFFECT]: 0.72, [CI_LOWER]: 0.55, [CI_UPPER]: 0.94, [WEIGHT]: 12 },
  { [STUDY]: "Kumar 2016", [EFFECT]: 0.85, [CI_LOWER]: 0.68, [CI_UPPER]: 1.08, [WEIGHT]: 15 },
  { [STUDY]: "Silva 2017", [EFFECT]: 0.63, [CI_LOWER]: 0.44, [CI_UPPER]: 0.9, [WEIGHT]: 9 },
  { [STUDY]: "Fischer 2019", [EFFECT]: 0.91, [CI_LOWER]: 0.75, [CI_UPPER]: 1.12, [WEIGHT]: 18 },
  { [STUDY]: "Tanaka 2020", [EFFECT]: 0.77, [CI_LOWER]: 0.6, [CI_UPPER]: 0.99, [WEIGHT]: 14 },
  { [STUDY]: "Okafor 2021", [EFFECT]: 0.68, [CI_LOWER]: 0.5, [CI_UPPER]: 0.93, [WEIGHT]: 11 },
  { [STUDY]: "Rossi 2022", [EFFECT]: 0.8, [CI_LOWER]: 0.64, [CI_UPPER]: 1.0, [WEIGHT]: 16 },
  { [STUDY]: "Pooled Estimate", [EFFECT]: 0.78, [CI_LOWER]: 0.7, [CI_UPPER]: 0.87, [WEIGHT]: null },
];

// Plot: reads only data and the constants above
const nullEffect = 1;
// The last record is the pooled estimate, drawn in its own row at the bottom.
const pooledIndex = data.length - 1;
const rows = data.map((d, index) => ({ ...d, pooled: index === pooledIndex }));
const weights = rows.filter((r) => !r.pooled && r[WEIGHT] != null).map((r) => r[WEIGHT]);
const minWeight = Math.min(...weights);
const weightSpan = Math.max(...weights) - minWeight || 1;
const weightShare = (weight) => ((weight ?? minWeight) - minWeight) / weightSpan;
const markerRadius = (weight) => 6 + weightShare(weight) * 10;
// CI whisker thickness echoes the same weight scale as the marker radius, so a
// heavy study (e.g. Fischer 2019) reads as "more precise" via both encodings.
const whiskerLineWidth = (weight) => 1.5 + weightShare(weight) * 2.5;
const lowers = rows.map((r) => r[CI_LOWER]).filter((v) => v != null);
const uppers = rows.map((r) => r[CI_UPPER]).filter((v) => v != null);
const axisMin = Math.floor(Math.min(...lowers) * 10) / 10;
const axisMax = Math.ceil(Math.max(...uppers) * 10) / 10;

// Each whisker series draws the CI line plus a short perpendicular end-cap at
// both bounds (classic forest-plot styling), using null points to break the
// path into three disconnected segments: low cap, main line, high cap.
const capHalfWidth = 0.12;
const whiskerSeries = rows.map((row, index) => ({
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
  color: Highcharts.color(row.pooled ? t.ink : t.palette[0])
    .setOpacity(0.55)
    .get(),
  lineWidth: row.pooled ? 3 : whiskerLineWidth(row[WEIGHT]),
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
  data: rows
    .map((r, index) => ({
      x: index,
      y: r[EFFECT],
      low: r[CI_LOWER],
      high: r[CI_UPPER],
      marker: { radius: r.pooled ? 0 : markerRadius(r[WEIGHT]) },
      pooled: r.pooled,
    }))
    .filter((p) => !p.pooled),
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

const pooledSeries = {
  name: "Pooled estimate",
  type: "scatter",
  color: t.ink,
  data: [
    {
      x: pooledIndex,
      y: rows[pooledIndex][EFFECT],
      low: rows[pooledIndex][CI_LOWER],
      high: rows[pooledIndex][CI_UPPER],
      marker: { radius: 14 },
    },
  ],
  marker: { symbol: "diamond", lineWidth: 1, lineColor: t.pageBg },
  dataLabels: {
    enabled: true,
    formatter: ciLabelFormatter,
    style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
    verticalAlign: "bottom",
    y: -14,
  },
  zIndex: 6,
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
    categories: rows.map((row) => row[STUDY]),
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
  series: [...whiskerSeries, studySeries, pooledSeries],
});
