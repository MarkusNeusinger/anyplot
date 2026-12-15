// anyplot.ai
// lollipop-grouped: Grouped Lollipop Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: category
const PRODUCT = "Product line"; // role: series
const REVENUE = "Revenue ($M)"; // role: value

// Data: replace this block with your own records, one object per row
// Quarterly product-line revenue ($M) by region, sorted by total descending.
const data = [
  { [REGION]: "South", [PRODUCT]: "Solar", [REVENUE]: 58 },
  { [REGION]: "South", [PRODUCT]: "Wind", [REVENUE]: 33 },
  { [REGION]: "South", [PRODUCT]: "Storage", [REVENUE]: 24 },
  { [REGION]: "North", [PRODUCT]: "Solar", [REVENUE]: 42 },
  { [REGION]: "North", [PRODUCT]: "Wind", [REVENUE]: 51 },
  { [REGION]: "North", [PRODUCT]: "Storage", [REVENUE]: 18 },
  { [REGION]: "West", [PRODUCT]: "Solar", [REVENUE]: 61 },
  { [REGION]: "West", [PRODUCT]: "Wind", [REVENUE]: 29 },
  { [REGION]: "West", [PRODUCT]: "Storage", [REVENUE]: 15 },
  { [REGION]: "East", [PRODUCT]: "Solar", [REVENUE]: 35 },
  { [REGION]: "East", [PRODUCT]: "Wind", [REVENUE]: 47 },
  { [REGION]: "East", [PRODUCT]: "Storage", [REVENUE]: 21 },
];

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[REGION]))];
const products = [...new Set(data.map((d) => d[PRODUCT]))];

// Side-by-side offset for lollipops within a group.
const offsetStep = 0.22;
const offsets = products.map((_, i) => (i - (products.length - 1) / 2) * offsetStep);

// Standout data point (the highest value) gets a larger radius and a bolder
// ink ring as a focal point.
const globalMax = Math.max(...data.map((d) => d[REVENUE]).filter((v) => v != null));

// Each lollipop is a 2-point segment (baseline -> value) followed by a null
// gap, so one "line" series draws every stem of a product line without
// connecting across categories.
const series = products.map((product, si) => {
  const points = [];
  categories.forEach((region, ci) => {
    const row = data.find((d) => d[REGION] === region && d[PRODUCT] === product);
    const value = row ? row[REVENUE] : null;
    if (value == null) return;
    const x = ci + offsets[si];
    points.push({ x, y: 0, marker: { enabled: false } });
    points.push({
      x,
      y: value,
      marker: value === globalMax ? { enabled: true, radius: 10, lineWidth: 3, lineColor: t.ink } : { enabled: true },
    });
    points.push({ x, y: null });
  });
  return {
    name: product,
    type: "line",
    data: points,
    cropThreshold: Infinity,
    lineWidth: 2.5,
    marker: { enabled: true, radius: 7, symbol: "circle", lineColor: t.pageBg, lineWidth: 1.5 },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "lollipop-grouped · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "26px", fontWeight: "700" },
  },
  xAxis: {
    min: -0.5,
    max: categories.length - 0.5,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    tickPositions: categories.map((_, ci) => ci),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: {
      formatter: function () {
        return categories[this.value];
      },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    title: { text: REGION, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: 0,
    title: { text: REVENUE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter: function () {
      if (this.y === 0 || this.y === null) return false;
      const category = categories[Math.round(this.x)];
      return `<b>${this.series.name}</b><br/>${category}: $${this.y}M`;
    },
  },
  plotOptions: {
    series: { animation: false, enableMouseTracking: true },
  },
  series,
});
