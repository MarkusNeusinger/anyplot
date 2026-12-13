// anyplot.ai
// bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-08

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PARAMETER = "Parameter";  // role: parameter
const LOW = "NPV at low input ($M)";  // role: low_value
const HIGH = "NPV at high input ($M)";  // role: high_value
const BASE = "Base case NPV ($M)";  // role: base_value

// Data: NPV sensitivity of a manufacturing plant investment, one parameter varied at a time
const data = [
  { [PARAMETER]: "Salvage Value",       [LOW]: 11.7, [HIGH]: 13.4, [BASE]: 12.5 },
  { [PARAMETER]: "Tax Rate",            [LOW]: 13.7, [HIGH]: 11.4, [BASE]: 12.5 },
  { [PARAMETER]: "Raw Material Cost",   [LOW]: 14.2, [HIGH]: 11.3, [BASE]: 12.5 },
  { [PARAMETER]: "Capital Expenditure", [LOW]: 14.9, [HIGH]: 10.6, [BASE]: 12.5 },
  { [PARAMETER]: "Operating Margin",    [LOW]:  9.8, [HIGH]: 15.2, [BASE]: 12.5 },
  { [PARAMETER]: "Discount Rate",       [LOW]: 15.8, [HIGH]: 10.1, [BASE]: 12.5 },
  { [PARAMETER]: "Market Share",        [LOW]:  9.1, [HIGH]: 15.6, [BASE]: 12.5 },
  { [PARAMETER]: "Revenue Growth Rate", [LOW]:  7.8, [HIGH]: 18.2, [BASE]: 12.5 },
];

// Plot: widest range first (drawn at the top through the inverted category axis)
const range = (d) => Math.abs(d[HIGH] - d[LOW]);
const rows = data.filter((d) => d[LOW] != null && d[HIGH] != null).sort((a, b) => range(b) - range(a));
const base = rows[0][BASE];
const allValues = rows.flatMap((d) => [d[LOW], d[HIGH]]);
const axisMin = Math.floor(Math.min(...allValues) - 1);
const axisMax = Math.ceil(Math.max(...allValues) + 1);

// Stacked bars: a transparent offset up to each bar's minimum, then the segment
// of each scenario on each side of the base case, colored by scenario
const offset = rows.map((d) => Math.min(d[LOW], d[HIGH]));
const wing = (key, side, name, color) => ({
  name,
  type: "bar",
  stack: "tornado",
  barWidth: "55%",
  itemStyle: { color },
  data: rows.map((d) => {
    const v = d[key];
    const len = side === "left" ? base - v : v - base;
    return { value: Math.max(len, 0), label: { show: len > 0 } };
  }),
  label: {
    position: side,
    color: t.inkSoft,
    fontSize: 13,
    fontWeight: "bold",
    formatter: (p) => "$" + rows[p.dataIndex][key].toFixed(1) + "M",
  },
});

const LOW_NAME = "Low input scenario";
const HIGH_NAME = "High input scenario";
const lowColor = t.palette[0];
const highColor = t.palette[1];

const titleText = "NPV Sensitivity Analysis · bar-tornado-sensitivity · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(16, Math.round(22 * 67 / titleText.length));

const chart = echarts.init(document.getElementById("container"));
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
    data: [LOW_NAME, HIGH_NAME],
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
    formatter: (ps) => {
      const d = rows[ps[0].dataIndex];
      return [
        "<b>" + d[PARAMETER] + "</b>",
        LOW_NAME + ": <b>$" + d[LOW].toFixed(1) + "M</b>",
        "Base case: <b>$" + base.toFixed(1) + "M</b>",
        HIGH_NAME + ": <b>$" + d[HIGH].toFixed(1) + "M</b>",
        "Range: <b>$" + range(d).toFixed(1) + "M</b>",
      ].join("<br/>");
    },
  },
  grid: { containLabel: true, left: 60, right: 110, top: 106, bottom: 84 },
  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    name: "Net Present Value ($ Million)",
    nameLocation: "middle",
    nameGap: 48,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => "$" + v + "M" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
    axisTick: { show: false },
  },
  yAxis: {
    type: "category",
    inverse: true,
    data: rows.map((d) => d[PARAMETER]),
    axisLabel: { color: t.inkSoft, fontSize: 14, margin: 12 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
    axisTick: { show: false },
  },
  series: [
    {
      name: "_offset",
      type: "bar",
      stack: "tornado",
      barWidth: "55%",
      data: offset,
      itemStyle: { color: "transparent" },
      emphasis: { disabled: true },
      silent: true,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.ink, width: 2, type: "dashed", opacity: 0.65 },
        label: { show: false },
        data: [{ xAxis: base }],
      },
    },
    wing(LOW, "left", LOW_NAME, lowColor),
    wing(HIGH, "left", HIGH_NAME, highColor),
    wing(LOW, "right", LOW_NAME, lowColor),
    wing(HIGH, "right", HIGH_NAME, highColor),
  ],
});
