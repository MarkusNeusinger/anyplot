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
const VISITORS_AXIS = "Number of visitors"; // role: extra

// Data: replace this block with your own records, one object per row
// Advance visitor estimates and actual counts for ten invented concerts and fairs
const data = [
  { [EVENT]: "Lantern Night", [ESTIMATE]: 5200, [ACTUAL]: 6700 },
  { [EVENT]: "Riverside Kite Festival", [ESTIMATE]: 8200, [ACTUAL]: 9400 },
  { [EVENT]: "Starlight Open-Air Concert", [ESTIMATE]: 6100, [ACTUAL]: 6900 },
  { [EVENT]: "Cedar Hollow Harvest Fair", [ESTIMATE]: 3400, [ACTUAL]: 4100 },
  { [EVENT]: "Old Mill Craft Fair", [ESTIMATE]: 2600, [ACTUAL]: 2650 },
  { [EVENT]: "Meadowbrook Folk Weekend", [ESTIMATE]: 9000, [ACTUAL]: 8700 },
  { [EVENT]: "Silverleaf Symphony Evening", [ESTIMATE]: 5800, [ACTUAL]: 5500 },
  { [EVENT]: "Foxglove Winter Fair", [ESTIMATE]: 2400, [ACTUAL]: 1900 },
  { [EVENT]: "Copperfield Night Market", [ESTIMATE]: 4800, [ACTUAL]: 3900 },
  { [EVENT]: "Juniper Bay Regatta Party", [ESTIMATE]: 7000, [ACTUAL]: 5600 },
];

// Plot: reads only data and the constants above
// Ascending by difference, so the largest gain lands on the top row
const rows = data
  .filter((d) => d[ESTIMATE] != null && d[ACTUAL] != null)
  .sort((a, b) => (a[ACTUAL] - a[ESTIMATE]) - (b[ACTUAL] - b[ESTIMATE]));
const n = rows.length;
const allValues = rows.flatMap((d) => [d[ESTIMATE], d[ACTUAL]]);
const axisMin = Math.floor(Math.min(...allValues) / 1000) * 1000;
const axisMax = Math.ceil(Math.max(...allValues) / 1000) * 1000;

// Signed difference text, e.g. "+1,500" or "−300"; a tie reads "0"
const signed = (diff) =>
  diff === 0 ? "0" : (diff > 0 ? "+" : "−") + Highcharts.numberFormat(Math.abs(diff), 0, ".", ",");

// Dots: x = visitors, y = row. The count label sits on the dot's free side.
const estimateData = rows.map((d, i) => ({ x: d[ESTIMATE], y: i, name: d[EVENT] }));
const actualData = rows.map((d, i) => {
  const diff = d[ACTUAL] - d[ESTIMATE];
  const right = diff >= 0;
  return {
    x: d[ACTUAL],
    y: i,
    name: d[EVENT],
    custom: { diff },
    dataLabels: { align: right ? "left" : "right", x: right ? 15 : -15 },
  };
});

// One null-separated segment per row joins its two dots
const connectorData = rows.flatMap((d, i) => [[d[ESTIMATE], i], [d[ACTUAL], i], null]);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  lang: { thousandsSep: "," },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginLeft: 230,
    marginRight: 50,
    marginTop: 100,
    marginBottom: 75,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Estimated and Actual Visitors · dumbbell-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: {
      text: VISITORS_AXIS,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    min: axisMin,
    max: axisMax,
    tickInterval: 1000,
    startOnTick: false,
    endOnTick: false,
    labels: { format: "{value:,.0f}", style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: null },
    min: -0.5,
    max: n - 0.5,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    tickPositions: rows.map((_, i) => i),
    labels: {
      formatter() { return rows[this.value]?.[EVENT] ?? ""; },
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
    y: 34,
    borderWidth: 0,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "<b>{point.key}</b><br/>",
    pointFormat: "{series.name}: {point.x:,.0f} visitors",
  },
  plotOptions: {
    series: {
      animation: false,
      states: { inactive: { enabled: false } },
      events: { legendItemClick() { return false; } },
    },
    scatter: {
      marker: { radius: 9, lineWidth: 0, symbol: "circle" },
    },
  },
  series: [
    {
      type: "line",
      name: "Difference",
      data: connectorData,
      color: t.inkSoft,
      lineWidth: 2.5,
      opacity: 0.35,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      cropThreshold: Infinity,
      zIndex: 1,
    },
    {
      name: ESTIMATE,
      data: estimateData,
      color: t.palette[0],
      zIndex: 5,
    },
    {
      name: ACTUAL,
      data: actualData,
      color: t.palette[1],
      zIndex: 5,
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        verticalAlign: "middle",
        y: -1,
        formatter() { return signed(this.point.options.custom.diff); },
        style: { color: t.ink, fontSize: "13px", fontWeight: "700", textOutline: "none" },
      },
    },
  ],
});
