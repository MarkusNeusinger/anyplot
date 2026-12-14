// anyplot.ai
// elbow-curve: Elbow Curve for K-Means Clustering
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const ELBOW_K = 4; // the k the elbow method selects

// Columns: set these to your data's column names
const K = "Number of Clusters (k)"; // role: k_values
const INERTIA = "Inertia (within-cluster sum of squares)"; // role: inertia

// Data: customer segmentation, K-means on annual spend + visit frequency
const data = [
  { [K]: 1, [INERTIA]: 8420 },
  { [K]: 2, [INERTIA]: 4180 },
  { [K]: 3, [INERTIA]: 2350 },
  { [K]: 4, [INERTIA]: 1580 },
  { [K]: 5, [INERTIA]: 1310 },
  { [K]: 6, [INERTIA]: 1120 },
  { [K]: 7, [INERTIA]: 980 },
  { [K]: 8, [INERTIA]: 870 },
  { [K]: 9, [INERTIA]: 790 },
  { [K]: 10, [INERTIA]: 730 },
];

// Plot: reads only data and the constants above
const seriesData = data.map((d) =>
  d[K] === ELBOW_K
    ? { x: d[K], y: d[INERTIA], marker: { radius: 11, lineWidth: 3, lineColor: t.ink } }
    : [d[K], d[INERTIA]]
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "area", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "elbow-curve · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  xAxis: { title: { text: K, style: { color: t.inkSoft, fontSize: "16px" } },
           tickInterval: 1,
           lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } },
           plotLines: [{
             value: ELBOW_K, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3,
             label: { text: `Optimal k = ${ELBOW_K}`, style: { color: t.inkSoft, fontSize: "14px" },
                      align: "left", x: 8, y: 16 },
           }] },
  yAxis: { title: { text: INERTIA, style: { color: t.inkSoft, fontSize: "16px" } },
           gridLineColor: t.grid,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
  legend: { enabled: false },
  tooltip: { enabled: true, backgroundColor: t.elevatedBg, borderColor: t.grid,
             style: { color: t.ink, fontSize: "13px" },
             formatter() {
               return `k = ${this.x}<br/>Inertia: ${this.y.toLocaleString()}`;
             } },
  plotOptions: { series: { animation: false, lineWidth: 3,
                            fillOpacity: 0.12,
                            marker: { radius: 7, fillColor: t.palette[0], lineWidth: 0 } } },
  series: [{ name: "Inertia", data: seriesData, color: t.palette[0] }],
});
