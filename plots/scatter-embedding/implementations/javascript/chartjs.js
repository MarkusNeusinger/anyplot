// anyplot.ai
// scatter-embedding: t-SNE and UMAP Embedding Visualization
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-11

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Imprint palette position i as a translucent fill
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Redundant shape encoding (on top of hue) so cluster identity survives
// colorblind confusion at n=8 — each shape maps 1:1 to a cluster/legend entry.
const POINT_STYLES = ["circle", "triangle", "rect", "rectRot", "star", "crossRot", "rectRounded", "cross"];

// Columns: set these to your data's column names
const X = "UMAP 1"; // role: x
const Y = "UMAP 2"; // role: y
const CELL_TYPE = "Cell type"; // role: label

// Data: replace this block with your own records, one object per row.
// Simulated UMAP projection of PBMC (peripheral blood mononuclear cell)
// scRNA-seq profiles: 8 immune cell-type clusters, each an isotropic Gaussian
// blob around a hand-placed 2D centroid (related cell types sit closer together).
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
function gaussian() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const clusters = [
  { label: "T cells", cx: -20, cy: 14, sx: 6, sy: 5 },
  { label: "B cells", cx: -28, cy: -10, sx: 5, sy: 6 },
  { label: "NK cells", cx: -6, cy: 24, sx: 4, sy: 4 },
  { label: "Monocytes", cx: 16, cy: 20, sx: 7, sy: 6 },
  { label: "Dendritic cells", cx: 30, cy: 6, sx: 5, sy: 5 },
  { label: "Neutrophils", cx: 24, cy: -16, sx: 6, sy: 5 },
  { label: "Erythrocytes", cx: -10, cy: -26, sx: 6, sy: 7 },
  { label: "Platelets", cx: 4, cy: -6, sx: 4, sy: 4 },
];
const data = clusters.flatMap((cluster) =>
  Array.from({ length: 80 }, () => ({
    [X]: cluster.cx + gaussian() * cluster.sx,
    [Y]: cluster.cy + gaussian() * cluster.sy,
    [CELL_TYPE]: cluster.label,
  })),
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[CELL_TYPE]))];
const datasets = groups.map((group, i) => {
  const color = t.palette[i % t.palette.length];
  return {
    label: group,
    data: data.filter((d) => d[CELL_TYPE] === group).map((d) => ({ x: d[X], y: d[Y] })),
    backgroundColor: hexToRgba(color, 0.65),
    borderColor: color,
    borderWidth: 1,
    pointStyle: POINT_STYLES[i % POINT_STYLES.length],
    pointRadius: 4,
    pointHoverRadius: 4,
  };
});

// Cluster centroids (mean of each cluster's points), used by the
// centroid-label plugin below.
const centroids = datasets.map((dataset) => {
  const n = dataset.data.length;
  const sumX = dataset.data.reduce((acc, p) => acc + p.x, 0);
  const sumY = dataset.data.reduce((acc, p) => acc + p.y, 0);
  return { label: dataset.label, x: sumX / n, y: sumY / n };
});

// Native Chart.js plugin that draws a halo-outlined label at each cluster centroid.
const centroidLabelsPlugin = {
  id: "centroidLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "600 13px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    centroids.forEach((c) => {
      const px = scales.x.getPixelForValue(c.x);
      const py = scales.y.getPixelForValue(c.y) - 16;
      ctx.lineWidth = 3;
      ctx.strokeStyle = t.pageBg;
      ctx.strokeText(c.label, px, py);
      ctx.fillStyle = t.ink;
      ctx.fillText(c.label, px, py);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [centroidLabelsPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 8, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "PBMC Cell Types · scatter-embedding · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 21, weight: "500" },
        padding: { bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "UMAP projection (n_neighbors=15, min_dist=0.1)",
        color: t.inkSoft,
        font: { size: 16, style: "italic" },
        padding: { bottom: 16 },
      },
      legend: {
        position: "right",
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          usePointStyle: true,
          boxWidth: 10,
          boxHeight: 10,
          padding: 14,
        },
      },
    },
    scales: {
      x: {
        title: { display: true, text: X, color: t.ink, font: { size: 16 } },
        ticks: { display: false },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
      },
      y: {
        title: { display: true, text: Y, color: t.ink, font: { size: 16 } },
        ticks: { display: false },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
      },
    },
  },
});
