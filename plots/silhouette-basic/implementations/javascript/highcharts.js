// anyplot.ai
// silhouette-basic: Silhouette Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SAMPLE = "Sample"; // role: samples
const CLUSTER = "Cluster"; // role: cluster_labels
const SILHOUETTE = "Silhouette coefficient"; // role: silhouette_values

// Data: replace this block with your own records, one object per row
// Silhouette coefficients for a k=3 clustering of an iris-like dataset, one row per sample.
const data = (() => {
  const rows = [];
  // No seeded RNG in the browser: a tiny fixed-seed LCG keeps the sample deterministic.
  let seed = 42;
  const nextRandom = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const clusterDefs = [
    { count: 55, meanScore: 0.72, spread: 0.26, misclassifiedTail: false },
    { count: 50, meanScore: 0.46, spread: 0.42, misclassifiedTail: false },
    { count: 40, meanScore: 0.27, spread: 0.5, misclassifiedTail: true },
  ];
  clusterDefs.forEach((cluster, label) => {
    for (let i = 0; i < cluster.count; i++) {
      let score = cluster.meanScore + (nextRandom() - 0.5) * cluster.spread;
      if (cluster.misclassifiedTail && i >= cluster.count - Math.round(cluster.count * 0.1)) {
        score -= nextRandom() * 0.6;
      }
      rows.push({
        [SAMPLE]: rows.length,
        [CLUSTER]: label,
        [SILHOUETTE]: Math.round(Math.max(-1, Math.min(1, score)) * 1000) / 1000,
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

const rows = data.filter((d) => d[SILHOUETTE] != null);
const labels = [...new Set(rows.map((d) => d[CLUSTER]))].sort((a, b) => a - b);

// Samples sorted descending within each cluster, one empty slot between clusters
const points = [];
const plotBands = [];
labels.forEach((label, clusterIndex) => {
  const scores = rows
    .filter((d) => d[CLUSTER] === label)
    .map((d) => d[SILHOUETTE])
    .sort((a, b) => b - a);
  const color = t.palette[clusterIndex % t.palette.length];
  const start = points.length;
  scores.forEach((score) => points.push({ y: score, color }));
  const clusterAvg = scores.reduce((sum, v) => sum + v, 0) / scores.length;
  plotBands.push({
    from: start - 0.5,
    to: points.length - 0.5,
    color: hexToRgba(color, 0.08),
    label: {
      text: `Cluster ${label} · avg ${clusterAvg.toFixed(2)}`,
      align: "right",
      x: -10,
      y: 16,
      useHTML: true,
      style: {
        color: t.inkSoft,
        fontSize: "14px",
        background: t.pageBg,
        padding: "2px 6px",
        borderRadius: "3px",
      },
    },
  });
  if (clusterIndex < labels.length - 1) {
    points.push(null);
  }
});

const allScores = rows.map((d) => d[SILHOUETTE]);
const overallAverage = allScores.reduce((sum, v) => sum + v, 0) / allScores.length;
const axisMin = Math.floor(Math.min(...allScores, 0) * 10) / 10 - 0.05;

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
    text: "silhouette-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Iris-like dataset · k-means, k = ${labels.length} · samples sorted by silhouette score within cluster`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: points.map(() => ""),
    labels: { enabled: false },
    lineColor: t.inkSoft,
    tickLength: 0,
    title: { text: "Samples (grouped by cluster)", style: { color: t.inkSoft, fontSize: "16px" } },
    plotBands,
  },
  yAxis: {
    min: axisMin,
    max: 1,
    tickInterval: 0.2,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    title: { text: SILHOUETTE, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: 0,
        color: t.grid,
        width: 1,
        zIndex: 4,
      },
      {
        value: overallAverage,
        color: t.ink,
        dashStyle: "Dash",
        width: 2,
        zIndex: 5,
        label: {
          text: `Overall avg ${overallAverage.toFixed(2)}`,
          rotation: 0,
          align: "left",
          verticalAlign: "bottom",
          x: 8,
          y: -24,
          useHTML: true,
          style: {
            color: t.ink,
            fontSize: "14px",
            fontWeight: "600",
            background: t.pageBg,
            padding: "2px 6px",
            borderRadius: "3px",
          },
        },
      },
    ],
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false, pointPadding: 0.05, groupPadding: 0 },
    bar: { borderWidth: 0 },
  },
  tooltip: {
    pointFormat: "Silhouette score: <b>{point.y:.2f}</b>",
  },
  series: [
    {
      name: SILHOUETTE,
      data: points,
    },
  ],
});
