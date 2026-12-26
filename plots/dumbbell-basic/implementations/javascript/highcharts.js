// anyplot.ai
// dumbbell-basic: Basic Dumbbell Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EVENT = "Event"; // role: category
const ESTIMATE = "Advance estimate"; // role: start_value
const ACTUAL = "Actual count"; // role: end_value
const VISITS_AXIS = "Number of visitors"; // role: extra

// Data: replace this block with your own records, one object per row
// Advance estimate vs actual count of visitors at ten invented concerts and fairs
const data = [
  { [EVENT]: "Lantern Night", [ESTIMATE]: 5200, [ACTUAL]: 6700 },
  { [EVENT]: "Harvest Fair", [ESTIMATE]: 3400, [ACTUAL]: 3900 },
  { [EVENT]: "Spring Craft Market", [ESTIMATE]: 1900, [ACTUAL]: 2150 },
  { [EVENT]: "Harbour Lights Concert", [ESTIMATE]: 8200, [ACTUAL]: 9400 },
  { [EVENT]: "Winter Book Fair", [ESTIMATE]: 4600, [ACTUAL]: 4650 },
  { [EVENT]: "Summer Open Air", [ESTIMATE]: 9000, [ACTUAL]: 8100 },
  { [EVENT]: "Old Town Folk Night", [ESTIMATE]: 6300, [ACTUAL]: 6000 },
  { [EVENT]: "Kite Festival", [ESTIMATE]: 2800, [ACTUAL]: 2000 },
  { [EVENT]: "Food Truck Rally", [ESTIMATE]: 7200, [ACTUAL]: 6100 },
  { [EVENT]: "Maker Faire", [ESTIMATE]: 3900, [ACTUAL]: 2500 },
];

// Plot: reads only data and the constants above
// Ascending by difference, so the largest overshoot lands on the top row
const rows = data
  .filter((d) => d[ESTIMATE] != null && d[ACTUAL] != null)
  .sort((a, b) => (a[ACTUAL] - a[ESTIMATE]) - (b[ACTUAL] - b[ESTIMATE]));
const n = rows.length;
const names = rows.map((d) => d[EVENT]);
const fmt = (v) => v.toLocaleString("en-US");
const diffLabel = (d) => {
  const diff = d[ACTUAL] - d[ESTIMATE];
  return diff > 0 ? `+${fmt(diff)}` : diff < 0 ? `−${fmt(-diff)}` : "0";
};

// Round ticks around every dot, with room beside the outer dots for the difference labels
const counts = rows.flatMap((d) => [d[ESTIMATE], d[ACTUAL]]);
const lo = Math.min(...counts);
const hi = Math.max(...counts);
const rawStep = (hi - lo || hi || 1) / 6;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 5, 10].map((m) => m * magnitude).find((s) => s >= rawStep);
const pad = Math.max((hi - lo) * 0.1, step / 2);
const axisMin = Math.max(0, Math.floor((lo - pad) / step) * step);
const axisMax = Math.ceil((hi + pad) / step) * step;

// [count, row index] pairs: x = count, y = row
const estimateData = rows.map((d, i) => ({ x: d[ESTIMATE], y: i, name: d[EVENT] }));
// The difference label sits on the free side of the actual dot, away from the estimate dot
const actualData = rows.map((d, i) => ({
  x: d[ACTUAL],
  y: i,
  name: d[EVENT],
  dataLabels: { align: d[ACTUAL] < d[ESTIMATE] ? "right" : "left", x: d[ACTUAL] < d[ESTIMATE] ? -14 : 14 },
}));
// One null-separated segment per row joins its two dots
const connectorData = rows.flatMap((d, i) => [[d[ESTIMATE], i], [d[ACTUAL], i], null]);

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
    text: "Estimated and Actual Visitors · dumbbell-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: {
      text: VISITS_AXIS,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    min: axisMin,
    max: axisMax,
    tickInterval: step,
    labels: {
      formatter() { return fmt(this.value); },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
  },
  yAxis: {
    title: { text: null },
    min: -0.5,
    max: n - 0.5,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    tickPositions: names.map((_, i) => i),
    labels: {
      formatter() { return names[this.value] || ""; },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: "transparent",
  },
  legend: {
    verticalAlign: "top",
    align: "center",
    layout: "horizontal",
    borderWidth: 0,
    itemStyle: { color: t.inkSoft, fontSize: "14px", cursor: "default" },
    itemHoverStyle: { color: t.inkSoft },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      const d = rows[this.point.index];
      return `<b>${d[EVENT]}</b><br/>${ESTIMATE}: ${fmt(d[ESTIMATE])} visitors<br/>${ACTUAL}: ${fmt(d[ACTUAL])} visitors`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      states: { inactive: { enabled: false } },
      // The legend only names the two dot series; a click leaves the chart as it is
      events: { legendItemClick: () => false },
    },
    scatter: {
      marker: { radius: 9, lineWidth: 0 },
    },
  },
  series: [
    {
      type: "line",
      name: "Connector",
      data: connectorData,
      color: t.inkSoft,
      opacity: 0.35,
      lineWidth: 2.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 1,
    },
    {
      name: ESTIMATE,
      data: estimateData,
      color: t.palette[0],
      marker: { symbol: "circle" },
      zIndex: 5,
    },
    {
      name: ACTUAL,
      data: actualData,
      color: t.palette[1],
      marker: { symbol: "circle" },
      zIndex: 5,
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        verticalAlign: "middle",
        y: 0,
        padding: 2,
        backgroundColor: t.pageBg,
        borderRadius: 3,
        formatter() { return diffLabel(rows[this.point.index]); },
        style: { color: t.ink, fontSize: "14px", fontWeight: "700", textOutline: "none" },
      },
    },
  ],
});
