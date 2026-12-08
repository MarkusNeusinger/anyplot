// anyplot.ai
// bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-08

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PARAMETER = "Parameter";  // role: category
const LOW_VALUE = "NPV at low input ($M)";  // role: value (output in the low scenario)
const HIGH_VALUE = "NPV at high input ($M)";  // role: value (output in the high scenario)
const BASE_VALUE = 12.5;  // role: base case, drawn as the reference line
const METRIC = "Net Present Value ($ Million)";  // role: axis title

// Data: NPV sensitivity of a manufacturing plant investment, one input varied at a time
const data = [
  { [PARAMETER]: "Revenue Growth Rate", [LOW_VALUE]: 7.8,  [HIGH_VALUE]: 18.2 },
  { [PARAMETER]: "Market Share",        [LOW_VALUE]: 9.1,  [HIGH_VALUE]: 15.6 },
  { [PARAMETER]: "Discount Rate",       [LOW_VALUE]: 15.8, [HIGH_VALUE]: 10.1 },
  { [PARAMETER]: "Operating Margin",    [LOW_VALUE]: 9.8,  [HIGH_VALUE]: 15.2 },
  { [PARAMETER]: "Capital Expenditure", [LOW_VALUE]: 14.9, [HIGH_VALUE]: 10.6 },
  { [PARAMETER]: "Raw Material Cost",   [LOW_VALUE]: 14.2, [HIGH_VALUE]: 11.3 },
  { [PARAMETER]: "Tax Rate",            [LOW_VALUE]: 13.7, [HIGH_VALUE]: 11.4 },
  { [PARAMETER]: "Salvage Value",       [LOW_VALUE]: 11.7, [HIGH_VALUE]: 13.4 },
];

// Plot: reads only data and the constants above
// Ascending by range: ECharts puts the first category at the bottom, so the widest bar ends up on top
const rows = data.slice().sort(function (a, b) {
  return Math.abs(a[HIGH_VALUE] - a[LOW_VALUE]) - Math.abs(b[HIGH_VALUE] - b[LOW_VALUE]);
});
const names = rows.map(function (d) { return d[PARAMETER]; });
const byName = {};
rows.forEach(function (d) { byName[d[PARAMETER]] = d; });

const lowIsLeft = function (d) { return d[LOW_VALUE] < d[HIGH_VALUE]; };
const lowest = Math.min.apply(null, rows.map(function (d) { return Math.min(d[LOW_VALUE], d[HIGH_VALUE]); }));
const highest = Math.max.apply(null, rows.map(function (d) { return Math.max(d[LOW_VALUE], d[HIGH_VALUE]); }));
const axisMin = Math.floor(lowest - 1.5);
const axisMax = Math.ceil(highest + 1.5);

// Each bar is split at the base case into a left and a right segment. A segment takes the color of
// the scenario (low or high input) whose result ends there, wherever that end falls.
const scenarios = [
  { name: "Low scenario",  value: LOW_VALUE,  color: t.palette[0], left: lowIsLeft },
  { name: "High scenario", value: HIGH_VALUE, color: t.palette[2], left: function (d) { return !lowIsLeft(d); } },
];
const sides = [
  { side: "left",  radius: [3, 0, 0, 3] },
  { side: "right", radius: [0, 3, 3, 0] },
];

const segments = [];
scenarios.forEach(function (s, i) {
  sides.forEach(function (sd) {
    segments.push({
      name: s.name,
      type: "bar",
      stack: "tornado",
      barWidth: "55%",
      data: rows.map(function (d) {
        const onThisSide = (sd.side === "left") === s.left(d);
        return onThisSide ? +Math.abs(d[s.value] - BASE_VALUE).toFixed(3) : null;
      }),
      itemStyle: { color: s.color, borderRadius: sd.radius },
      label: {
        show: true,
        position: sd.side,
        color: t.inkSoft,
        fontSize: 13,
        fontWeight: "bold",
        formatter: function (p) { return "$" + byName[p.name][s.value].toFixed(1) + "M"; },
      },
      markLine: i === 0 && sd.side === "left" ? {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.ink, width: 2, type: "dashed", opacity: 0.65 },
        label: { show: false },
        data: [{ xAxis: BASE_VALUE }],
      } : undefined,
    });
  });
});

// Transparent offset positions every bar at its lower end. Segments are stacked after it,
// left segments first, so the series order is: offset, left segments, right segments.
const offset = {
  name: "_offset",
  type: "bar",
  stack: "tornado",
  barWidth: "55%",
  data: rows.map(function (d) { return +Math.min(d[LOW_VALUE], d[HIGH_VALUE]).toFixed(3); }),
  itemStyle: { color: "transparent" },
  emphasis: { disabled: true },
  silent: true,
};
const ordered = [offset].concat(
  segments.filter(function (s, k) { return k % 2 === 0; }),
  segments.filter(function (s, k) { return k % 2 === 1; })
);

const chart = echarts.init(document.getElementById("container"));

// Title font size scaled to title length (baseline 67 chars at 22px)
const titleText = "NPV Sensitivity Analysis · bar-tornado-sensitivity · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(16, Math.round(22 * 67 / titleText.length));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: titleText,
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "bold" },
  },

  legend: {
    data: scenarios.map(function (s) { return s.name; }),
    top: 66,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 22,
    itemHeight: 14,
  },

  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 13 },
    formatter: function (seriesParams) {
      const d = byName[seriesParams[0].name];
      return [
        "<b>" + d[PARAMETER] + "</b>",
        "Low scenario: <b>$" + d[LOW_VALUE].toFixed(1) + "M</b>",
        "Base case: <b>$" + BASE_VALUE.toFixed(1) + "M</b>",
        "High scenario: <b>$" + d[HIGH_VALUE].toFixed(1) + "M</b>",
        "Range: <b>$" + Math.abs(d[HIGH_VALUE] - d[LOW_VALUE]).toFixed(1) + "M</b>",
      ].join("<br/>");
    },
  },

  grid: { containLabel: true, left: 60, right: 110, top: 106, bottom: 84 },

  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    name: METRIC,
    nameLocation: "middle",
    nameGap: 48,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: function (v) { return "$" + v + "M"; },
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
    axisTick: { show: false },
  },

  yAxis: {
    type: "category",
    data: names,
    axisLabel: { color: t.inkSoft, fontSize: 14, margin: 12 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
    axisTick: { show: false },
  },

  series: ordered,
});
