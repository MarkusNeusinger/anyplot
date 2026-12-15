// anyplot.ai
// scatter-embedding: t-SNE and UMAP Embedding Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-11
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Deterministic LCG so the layout is reproducible across renders.
let seed = 42;
function nextRandom() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function gaussian() {
  const u1 = Math.max(nextRandom(), 1e-9);
  const u2 = nextRandom();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Columns: set these to your data's column names
const DIM_1 = "UMAP Dimension 1"; // role: x
const DIM_2 = "UMAP Dimension 2"; // role: y
const TOPIC = "Topic cluster"; // role: label

// Data: UMAP projection of customer-support ticket embeddings (replace with your own records)
const clusterSpecs = [
  { name: "Billing", center: [-6, 4], spread: 1.1 },
  { name: "Shipping", center: [5, 5], spread: 1.3 },
  { name: "Product Quality", center: [0, -1], spread: 1.6 },
  { name: "Account Access", center: [-6.5, -4.5], spread: 1.0 },
  { name: "Returns", center: [6, -4.5], spread: 1.2 },
];
const data = clusterSpecs.flatMap((spec) =>
  Array.from({ length: 120 }, () => ({
    [DIM_1]: spec.center[0] + gaussian() * spec.spread,
    [DIM_2]: spec.center[1] + gaussian() * spec.spread,
    [TOPIC]: spec.name,
  })),
);

// Plot: reads only data and the constants above
const symbols = ["circle", "diamond", "triangle", "square", "triangle-down"];
const topics = [...new Set(data.map((d) => d[TOPIC]))];
const rowsOf = (topic) => data.filter((d) => d[TOPIC] === topic);

const clusterSeries = topics.map((topic, i) => ({
  type: "scatter",
  name: topic,
  data: rowsOf(topic).map((d) => [d[DIM_1], d[DIM_2]]),
  opacity: 0.6,
  marker: { radius: 6, symbol: symbols[i % symbols.length] },
}));

// Each label sits just above the top edge of its own cluster, clear of the markers.
const labelSeries = {
  type: "scatter",
  name: "Cluster labels",
  showInLegend: false,
  enableMouseTracking: false,
  marker: { enabled: false },
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    verticalAlign: "bottom",
    y: -8,
    style: {
      color: t.ink,
      fontSize: "15px",
      fontWeight: "600",
      textOutline: `4px ${t.pageBg}`,
    },
  },
  data: topics.map((topic) => {
    const rows = rowsOf(topic);
    return {
      x: rows.reduce((sum, d) => sum + d[DIM_1], 0) / rows.length,
      y: Math.max(...rows.map((d) => d[DIM_2])),
      name: topic,
    };
  }),
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    zoomType: "xy",
    style: { fontFamily: "inherit" },
    resetZoomButton: {
      theme: { fill: t.elevatedBg, stroke: t.grid, style: { color: t.ink } },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "scatter-embedding · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "UMAP projection (n_neighbors=15) of support-ticket embeddings, colored by topic cluster",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: DIM_1, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { enabled: false },
    tickLength: 0,
    lineColor: t.inkSoft,
    gridLineWidth: 1,
    gridLineColor: t.grid,
  },
  yAxis: {
    title: { text: DIM_2, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { enabled: false },
    tickLength: 0,
    lineColor: t.inkSoft,
    gridLineWidth: 1,
    gridLineColor: t.grid,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    headerFormat: '<span style="font-weight:600">{series.name}</span><br/>',
    pointFormat: `${DIM_1}: {point.x:.2f}  ·  ${DIM_2}: {point.y:.2f}`,
  },
  plotOptions: {
    series: { animation: false },
    scatter: { states: { hover: { enabled: false } } },
  },
  series: [...clusterSeries, labelSeries],
});
