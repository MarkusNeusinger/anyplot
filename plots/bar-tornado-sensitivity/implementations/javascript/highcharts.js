// anyplot.ai
// bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
// Value labels sit on the mid-light green and lavender fills, so they take the
// dark page ink in both themes rather than the theme-following chrome ink.
const LABEL_INK = "#1A1A17";

// Columns: set these to your data's column names
const PARAMETER = "Parameter"; // role: parameter
const LOW = "Low-input NPV ($ millions)"; // role: low_value
const HIGH = "High-input NPV ($ millions)"; // role: high_value
const BASE = "Base-case NPV ($ millions)"; // role: base_value

// Data: replace this block with your own records, one object per row.
// One-way sensitivity analysis: NPV of a solar farm project under low/high
// scenarios for each input assumption, varied one at a time.
const data = [
  { [PARAMETER]: "Electricity Price", [LOW]: 8.9, [HIGH]: 15.7, [BASE]: 12.4 },
  { [PARAMETER]: "Discount Rate", [LOW]: 15.8, [HIGH]: 9.1, [BASE]: 12.4 },
  { [PARAMETER]: "Capital Cost", [LOW]: 14.6, [HIGH]: 10.1, [BASE]: 12.4 },
  { [PARAMETER]: "O&M Cost", [LOW]: 13.5, [HIGH]: 11.2, [BASE]: 12.4 },
  { [PARAMETER]: "Panel Degradation Rate", [LOW]: 13.1, [HIGH]: 11.5, [BASE]: 12.4 },
  { [PARAMETER]: "Debt Interest Rate", [LOW]: 13.0, [HIGH]: 11.7, [BASE]: 12.4 },
  { [PARAMETER]: "Construction Delay", [LOW]: 12.9, [HIGH]: 11.6, [BASE]: 12.4 },
  { [PARAMETER]: "Tax Credit Rate", [LOW]: 12.0, [HIGH]: 12.9, [BASE]: 12.4 },
];

// Plot: reads only data and the constants above
// Sorted descending by impact range so the widest bar lands at the top;
// Highcharts' "bar" (horizontal) type renders category index 0 at the top.
const parameters = [...data].sort((a, b) => Math.abs(b[HIGH] - b[LOW]) - Math.abs(a[HIGH] - a[LOW]));
const baseValue = parameters[0][BASE];
const categories = parameters.map((d) => d[PARAMETER]);
const topParam = parameters[0];
const topRange = Math.abs(topParam[HIGH] - topParam[LOW]).toFixed(1);

// The stacked series live in "delta from base" space, but readers should see
// whole-dollar NPV values on the axis: compute round absolute ticks first, then
// convert each back into delta space for Highcharts' tickPositions.
const allDeltas = parameters.flatMap((d) => [d[HIGH] - baseValue, d[LOW] - baseValue]);
const minAbs = Math.floor(baseValue + Math.min(...allDeltas));
const maxAbs = Math.ceil(baseValue + Math.max(...allDeltas));
const tickPositions = [];
for (let v = minAbs; v <= maxAbs; v++) tickPositions.push(+(v - baseValue).toFixed(4));

const pointEffect = (value) => (value >= baseValue ? "raises" : "lowers");

const labelFormatter = function () {
  return "$" + (baseValue + this.y).toFixed(1) + "M";
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-tornado-sensitivity · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${topParam[PARAMETER]} is the leading driver of NPV uncertainty (range: $${topRange}M)`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: "Project NPV ($ millions)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    tickPositions,
    startOnTick: false,
    endOnTick: false,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        const v = Math.round((baseValue + this.value) * 10) / 10;
        return "$" + (Number.isInteger(v) ? v.toFixed(0) : v.toFixed(1)) + "M";
      },
    },
    plotLines: [
      {
        value: 0,
        color: t.ink,
        width: 2,
        zIndex: 5,
        label: {
          text: "Base case: $" + baseValue.toFixed(1) + "M",
          rotation: 0,
          align: "left",
          verticalAlign: "top",
          x: 8,
          y: 4,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter: function () {
      const outcome = baseValue + this.y;
      const effect = pointEffect(outcome);
      return (
        "<b>" +
        this.point.category +
        "</b><br/>" +
        this.point.custom.scenario +
        " input " +
        effect +
        " NPV to <b>$" +
        outcome.toFixed(1) +
        "M</b>"
      );
    },
  },
  plotOptions: {
    series: { animation: false, stacking: "normal", pointPadding: 0.08, groupPadding: 0.12 },
    bar: { borderWidth: 0 },
  },
  series: [
    { name: "High input scenario", field: HIGH, scenario: "High", color: t.palette[0] },
    { name: "Low input scenario", field: LOW, scenario: "Low", color: t.palette[1] },
  ].map((s) => ({
    name: s.name,
    color: s.color,
    data: parameters.map((d, i) => ({
      y: +(d[s.field] - baseValue).toFixed(1),
      custom: { scenario: s.scenario },
      // A frame on the single highest-impact parameter draws the eye to the
      // tornado's key takeaway without adding a separate annotation.
      borderWidth: i === 0 ? 2 : 0,
      borderColor: i === 0 ? t.ink : undefined,
      dataLabels: i === 0 ? { style: { fontWeight: "800" } } : undefined,
    })),
    dataLabels: {
      enabled: true,
      color: LABEL_INK,
      style: { fontSize: "13px", fontWeight: "500", textOutline: "none" },
      formatter: labelFormatter,
    },
  })),
});
