// anyplot.ai
// scatter-embedding: t-SNE and UMAP Embedding Visualization
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIM1 = "UMAP dimension 1";  // role: x
const DIM2 = "UMAP dimension 2";  // role: y
const CELL_TYPE = "Cell type";  // role: label

// Data: replace this block with your own records, one object per row;
// a row without a label (null) is an unassigned point drawn in gray
const data = (() => {
  const rows = [];
  // Deterministic PRNG (LCG) + Box-Muller for gaussian jitter
  let seed = 20260811;
  const rnd = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const gauss = () => {
    const u1 = Math.max(rnd(), 1e-9);
    const u2 = rnd();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // Synthetic single-cell RNA-seq UMAP embedding: 8 cell-type clusters, each
  // with its own center, elongation, rotation and size.
  const clusters = [
    { label: "T cells", cx: -6.5, cy: 3.0, sx: 1.3, sy: 1.0, rot: 0.4, n: 95 },
    { label: "B cells", cx: -3.0, cy: 6.0, sx: 1.0, sy: 0.9, rot: -0.3, n: 70 },
    { label: "NK cells", cx: -8.0, cy: -1.0, sx: 0.9, sy: 1.1, rot: 0.8, n: 55 },
    { label: "Monocytes", cx: 4.0, cy: 4.5, sx: 1.6, sy: 1.3, rot: 0.2, n: 90 },
    { label: "Dendritic cells", cx: 6.5, cy: 1.0, sx: 0.8, sy: 0.8, rot: 0.0, n: 40 },
    { label: "Neutrophils", cx: 2.0, cy: -4.5, sx: 1.4, sy: 1.0, rot: -0.5, n: 65 },
    { label: "Erythrocytes", cx: -1.5, cy: -7.0, sx: 1.1, sy: 1.4, rot: 0.6, n: 80 },
    { label: "Platelets", cx: 7.5, cy: -6.0, sx: 0.7, sy: 0.7, rot: 0.0, n: 35 },
  ];
  for (const c of clusters) {
    for (let i = 0; i < c.n; i++) {
      const gx = gauss() * c.sx;
      const gy = gauss() * c.sy;
      const rx = gx * Math.cos(c.rot) - gy * Math.sin(c.rot);
      const ry = gx * Math.sin(c.rot) + gy * Math.cos(c.rot);
      rows.push({ [DIM1]: c.cx + rx, [DIM2]: c.cy + ry, [CELL_TYPE]: c.label });
    }
  }
  // A thin scatter of unassigned cells between clusters
  for (let i = 0; i < 26; i++) {
    const a = clusters[Math.floor(rnd() * clusters.length)];
    const b = clusters[Math.floor(rnd() * clusters.length)];
    const frac = 0.25 + rnd() * 0.5;
    const jx = gauss() * 0.5;
    const jy = gauss() * 0.5;
    rows.push({
      [DIM1]: a.cx + (b.cx - a.cx) * frac + jx,
      [DIM2]: a.cy + (b.cy - a.cy) * frac + jy,
      [CELL_TYPE]: null,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const labels = [...new Set(data.map((d) => d[CELL_TYPE]).filter((v) => v != null))];
const groups = labels.map((label, idx) => {
  const rows = data.filter((d) => d[CELL_TYPE] === label);
  const xs = rows.map((d) => d[DIM1]);
  const ys = rows.map((d) => d[DIM2]);
  const mean = (v) => v.reduce((s, x) => s + x, 0) / v.length;
  const sd = (v) => Math.sqrt(mean(v.map((x) => (x - mean(v)) ** 2)));
  return { label, idx, n: rows.length, points: rows.map((d) => [d[DIM1], d[DIM2]]), cx: mean(xs), cy: mean(ys), sy: sd(ys) };
});
const nMin = Math.min(...groups.map((g) => g.n));
const nMax = Math.max(...groups.map((g) => g.n));

// Denser clusters get slightly lower opacity so overplotting stays legible
const densityOpacity = (n) => 0.78 - (nMax > nMin ? (n - nMin) / (nMax - nMin) : 0) * 0.24;

const clusterSeries = groups
  .map((g) => ({
    name: g.label,
    type: "scatter",
    data: g.points,
    symbolSize: 11,
    // Color pinned to the order of appearance, not render order
    itemStyle: { color: t.palette[g.idx % t.palette.length], opacity: densityOpacity(g.n), borderColor: t.pageBg, borderWidth: 0.5 },
    emphasis: { itemStyle: { opacity: 1, borderWidth: 1.5 } },
    n: g.n,
  }))
  // Densest clusters first (bottom layer) so sparser ones stay visible on top
  .sort((a, b) => b.n - a.n);

const noiseSeries = {
  name: "unassigned",
  type: "scatter",
  silent: true,
  data: data.filter((d) => d[CELL_TYPE] == null).map((d) => [d[DIM1], d[DIM2]]),
  symbolSize: 7,
  itemStyle: { color: t.inkSoft, opacity: 0.28 },
};

const centroidLabels = {
  name: "centroids",
  type: "scatter",
  silent: true,
  symbolSize: 0,
  // Nudged above each centroid so the label sits over sparser edge points
  data: groups.map((g) => ({ value: [g.cx, g.cy + g.sy * 0.95], name: g.label })),
  label: {
    show: true,
    formatter: "{b}",
    color: t.ink,
    fontSize: 14,
    fontWeight: 600,
    padding: [3, 7],
    borderRadius: 4,
    backgroundColor: t.elevatedBg,
  },
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "scatter-embedding · javascript · echarts · anyplot.ai",
    subtext: "UMAP (n_neighbors=15, min_dist=0.1) · colored by cell type",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: [...labels, noiseSeries.name],
    icon: "circle",
    orient: "vertical",
    right: 24,
    top: "middle",
    itemWidth: 12,
    itemHeight: 12,
    itemGap: 16,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => p.seriesName,
  },
  grid: { left: 60, right: 240, top: 110, bottom: 70 },
  // Minimal frame (style-guide "remove all spines" alternative for clean
  // scatter plots): no axis line, no split lines — just the descriptive
  // dimension names, since embedding coordinates carry no interpretable
  // ticks and a full box border reads as unnecessary chartjunk here.
  xAxis: {
    type: "value",
    name: DIM1,
    nameLocation: "middle",
    nameGap: 30,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { show: false },
    axisTick: { show: false },
    axisLine: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: DIM2,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { show: false },
    axisTick: { show: false },
    axisLine: { show: false },
    splitLine: { show: false },
  },
  series: [noiseSeries, ...clusterSeries, centroidLabels],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
