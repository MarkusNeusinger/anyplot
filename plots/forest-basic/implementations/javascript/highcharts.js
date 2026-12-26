// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STUDY = "Study"; // role: study
const EFFECT = "Change in electricity use (%)"; // role: effect_size
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper

// Data: invented town programs of home energy reports (a letter comparing a
// household's use with its neighbours'), change in electricity use against
// towns without reports. The null effect for a difference is 0. Largest saving
// first; the weights and the pooled estimate are computed from the intervals.
const data = [
  { [STUDY]: "Tarnholt 2018", [EFFECT]: -3.2, [CI_LOWER]: -4.6, [CI_UPPER]: -1.8 },
  { [STUDY]: "Brennick 2019", [EFFECT]: -2.9, [CI_LOWER]: -3.7, [CI_UPPER]: -2.1 },
  { [STUDY]: "Vossmere 2017", [EFFECT]: -2.6, [CI_LOWER]: -4.2, [CI_UPPER]: -1.0 },
  { [STUDY]: "Kelderby 2020", [EFFECT]: -2.4, [CI_LOWER]: -3.0, [CI_UPPER]: -1.8 },
  { [STUDY]: "Oakhollow 2018", [EFFECT]: -1.8, [CI_LOWER]: -2.4, [CI_UPPER]: -1.2 },
  { [STUDY]: "Marrowby 2021", [EFFECT]: -1.5, [CI_LOWER]: -2.9, [CI_UPPER]: -0.1 },
  { [STUDY]: "Dunwick 2019", [EFFECT]: -1.3, [CI_LOWER]: -1.9, [CI_UPPER]: -0.7 },
  { [STUDY]: "Pellam 2022", [EFFECT]: -0.6, [CI_LOWER]: -2.2, [CI_UPPER]: 1.0 },
];

// Plot: reads only data and the constants above
const nullEffect = 0;
const POOLED_NAME = "Pooled estimate";
const AXIS_TITLE = "Change in electricity use, reports against no reports (%, 95% CI)";
const Z95 = 1.959964;

// Fixed-effect inverse-variance pooling: each study's standard error comes
// from its interval, the weight is the inverse variance, and the pooled
// interval from the summed precision.
const studyRows = data.filter((d) => d[EFFECT] != null && d[CI_LOWER] != null && d[CI_UPPER] != null);
const precision = studyRows.map((d) => 1 / ((d[CI_UPPER] - d[CI_LOWER]) / (2 * Z95)) ** 2);
const totalPrecision = precision.reduce((a, b) => a + b, 0);
const pooledEffect = studyRows.reduce((sum, d, i) => sum + d[EFFECT] * precision[i], 0) / totalPrecision;
const pooledSe = 1 / Math.sqrt(totalPrecision);
const pooled = {
  [STUDY]: POOLED_NAME,
  [EFFECT]: pooledEffect,
  [CI_LOWER]: pooledEffect - Z95 * pooledSe,
  [CI_UPPER]: pooledEffect + Z95 * pooledSe,
};
const pooledIndex = studyRows.length;

// Marker area is proportional to the weight: radius grows with its square root.
const maxPrecision = Math.max(...precision);
const MAX_RADIUS = 19;
const markerRadius = (p) => MAX_RADIUS * Math.sqrt(p / maxPrecision);

const bounds = [...studyRows, pooled];
const axisMin = Math.floor(Math.min(...bounds.map((r) => r[CI_LOWER])));
const axisMax = Math.floor(Math.max(...bounds.map((r) => r[CI_UPPER]))) + 1;

// Typographic minus sign for every printed figure
const fmt = (v) => (v < 0 ? "−" : "") + Math.abs(v).toFixed(1);
const figures = (r) => `${fmt(r[EFFECT])} (${fmt(r[CI_LOWER])} to ${fmt(r[CI_UPPER])})`;
const rowInfo = (r) => ({ rowName: r[STUDY], figureText: figures(r) });

// Hover shows the row name and its figures on every mark of the row
const tooltipFormatter = function () {
  return `<b>${this.point.rowName}</b><br/>${this.point.figureText}`;
};

// Each whisker series draws the CI line plus a short perpendicular end-cap at
// both bounds, using null points to break the path into three segments.
const capHalfWidth = 0.12;
const whiskerSeries = studyRows.map((row, index) => {
  const info = rowInfo(row);
  const pt = (x, y) => ({ x, y, ...info });
  return {
    type: "line",
    data: [
      pt(index - capHalfWidth, row[CI_LOWER]),
      pt(index + capHalfWidth, row[CI_LOWER]),
      { x: index, y: null },
      pt(index, row[CI_LOWER]),
      pt(index, row[CI_UPPER]),
      { x: index, y: null },
      pt(index - capHalfWidth, row[CI_UPPER]),
      pt(index + capHalfWidth, row[CI_UPPER]),
    ],
    color: Highcharts.color(t.palette[0]).setOpacity(0.6).get(),
    lineWidth: 2.5,
    marker: { enabled: false },
    states: { hover: { lineWidthPlus: 0 } },
    showInLegend: false,
    animation: false,
  };
});

const studySeries = {
  name: "Study estimate",
  type: "scatter",
  color: t.palette[0],
  data: studyRows.map((r, index) => ({
    x: index,
    y: r[EFFECT],
    ...rowInfo(r),
    marker: { radius: markerRadius(precision[index]) },
    dataLabels: { y: -(Math.max(markerRadius(precision[index]), 11) + 6) },
  })),
  marker: { symbol: "circle", lineWidth: 1, lineColor: t.pageBg, states: { hover: { radiusPlus: 0, lineWidthPlus: 0 } } },
  dataLabels: {
    enabled: true,
    formatter: function () {
      return this.point.figureText;
    },
    style: { color: t.inkSoft, fontSize: "13px", fontWeight: "400", textOutline: "none" },
    verticalAlign: "bottom",
    y: -20,
  },
  zIndex: 5,
  animation: false,
};

// The pooled diamond is a pair of area series over the row axis: one triangle
// reaches from the pooled estimate to the lower bound, the other to the upper
// bound, each filled down to the estimate (threshold) so that negative values
// work; together the tips sit on the interval's bounds.
const diamondHalfHeight = 0.32;
const diamondX = [pooledIndex - diamondHalfHeight, pooledIndex, pooledIndex + diamondHalfHeight];
const pooledInfo = rowInfo(pooled);
const diamondHalf = (name, tip) => ({
  type: "area",
  name,
  data: diamondX.map((x, i) => ({ x, y: i === 1 ? tip : pooled[EFFECT], ...pooledInfo })),
  threshold: pooled[EFFECT],
  color: t.ink,
  fillColor: t.ink,
  lineWidth: 2,
  marker: { enabled: false },
  states: { hover: { lineWidthPlus: 0, halo: { size: 0 } } },
  showInLegend: false,
  zIndex: 6,
  animation: false,
});

// Carries the legend glyph and the value label of the pooled row; its single
// point is hidden because the area pair draws the diamond.
const pooledSeries = {
  name: POOLED_NAME,
  type: "scatter",
  color: t.ink,
  data: [{ x: pooledIndex, y: pooled[EFFECT], ...pooledInfo, marker: { enabled: false } }],
  marker: { symbol: "diamond", radius: 7, lineWidth: 1, lineColor: t.pageBg },
  dataLabels: {
    enabled: true,
    formatter: function () {
      return this.point.figureText;
    },
    style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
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
    marginTop: 100,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Home Energy Reports and Electricity Use · forest-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "25px", fontWeight: "600" },
  },
  tooltip: {
    formatter: tooltipFormatter,
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "14px" },
  },
  xAxis: {
    categories: [...studyRows.map((row) => row[STUDY]), POOLED_NAME],
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "15px" } },
  },
  yAxis: {
    min: axisMin,
    max: axisMax,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 1,
    title: { text: AXIS_TITLE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return fmt(this.value);
      },
    },
    plotLines: [
      {
        value: nullEffect,
        color: t.inkSoft,
        dashStyle: "Dash",
        width: 2,
        zIndex: 4,
        label: {
          text: "No effect",
          rotation: 0,
          align: "center",
          verticalAlign: "top",
          y: -10,
          style: { color: t.inkSoft, fontSize: "14px" },
        },
      },
    ],
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.inkSoft },
  },
  plotOptions: {
    series: {
      animation: false,
      states: { inactive: { opacity: 1 } },
      events: { legendItemClick: () => false },
    },
  },
  series: [
    ...whiskerSeries,
    diamondHalf("Pooled lower half", pooled[CI_LOWER]),
    diamondHalf("Pooled upper half", pooled[CI_UPPER]),
    studySeries,
    pooledSeries,
  ],
});
