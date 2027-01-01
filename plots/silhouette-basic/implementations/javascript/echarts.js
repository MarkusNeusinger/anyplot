// anyplot.ai
// silhouette-basic: Silhouette Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAYTIME = "Daytime use (kWh per day)"; // role: samples
const NIGHTTIME = "Night-time use (kWh per day)"; // the second feature of the samples role
const CLUSTER = "Cluster"; // role: cluster_labels
const SILHOUETTE = "Silhouette coefficient"; // role: silhouette_values

// Data: replace this block with your own records, one object per row
// 154 invented homes, grouped by k-means (k = 4); the silhouette score of each
// home is computed from the points and their labels: s = (b - a) / max(a, b).
// Tiny fixed-seed LCG: the browser has no seeded RNG.
let seed = 31;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function gaussian(mean, std) {
  const u1 = rand() || 1e-9;
  const u2 = rand();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const homeGroups = [
  { n: 40, day: 5, night: 2, dayStd: 0.9, nightStd: 0.6 },
  { n: 38, day: 9, night: 6.5, dayStd: 1.3, nightStd: 1.4 },
  { n: 40, day: 13.5, night: 3.5, dayStd: 1.5, nightStd: 1.2 },
  { n: 36, day: 11.5, night: 9, dayStd: 2.6, nightStd: 2.2 },
];
const points = homeGroups.flatMap((g) =>
  Array.from({ length: g.n }, () => [
    Math.max(3, Math.min(17, gaussian(g.day, g.dayStd))),
    Math.max(0.3, Math.min(12, gaussian(g.night, g.nightStd))),
  ]),
);
const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);

// k-means (Lloyd) from farthest-point starting centres, so the result is fixed
const k = homeGroups.length;
const centres = [points[0]];
while (centres.length < k) {
  const far = points.reduce((best, p) => {
    const dMin = Math.min(...centres.map((c) => dist(p, c)));
    return dMin > best.d ? { d: dMin, p } : best;
  }, { d: -1, p: null });
  centres.push(far.p);
}
let labels = points.map(() => 0);
for (let iter = 0; iter < 50; iter++) {
  labels = points.map((p) => centres.map((c) => dist(p, c)).reduce((bi, d, i, arr) => (d < arr[bi] ? i : bi), 0));
  centres.forEach((c, ci) => {
    const members = points.filter((_, i) => labels[i] === ci);
    if (members.length) {
      c[0] = members.reduce((s, p) => s + p[0], 0) / members.length;
      c[1] = members.reduce((s, p) => s + p[1], 0) / members.length;
    }
  });
}
// number the clusters by their mean daytime use, so the numbering is stable
const order = centres.map((c, i) => i).sort((a, b) => centres[a][0] - centres[b][0]);
const labelOf = (i) => order.indexOf(labels[i]);

const meanDist = (i, members) => members.reduce((s, j) => s + dist(points[i], points[j]), 0) / members.length;
const data = points.map((p, i) => {
  const own = points.map((_, j) => j).filter((j) => j !== i && labelOf(j) === labelOf(i));
  let silhouette = 0; // a cluster of one scores 0
  if (own.length) {
    const a = meanDist(i, own);
    const b = Math.min(
      ...order.map((_, c) => c).filter((c) => c !== labelOf(i)).map((c) => meanDist(i, points.map((_, j) => j).filter((j) => labelOf(j) === c))),
    );
    silhouette = (b - a) / Math.max(a, b);
  }
  return { [DAYTIME]: p[0], [NIGHTTIME]: p[1], [CLUSTER]: labelOf(i), [SILHOUETTE]: silhouette };
});

// Plot: reads only data and the constants above
const clusterIds = [...new Set(data.map((d) => d[CLUSTER]))].sort((a, b) => a - b);
const clusters = clusterIds.map((id) => ({
  name: `Cluster ${id}`,
  // longest bar first, so each block tapers to its shortest bar next to the gap
  values: data
    .filter((d) => d[CLUSTER] === id)
    .map((d) => d[SILHOUETTE])
    .sort((a, b) => b - a),
}));

const allValues = data.map((d) => d[SILHOUETTE]).filter((v) => v != null);
const avgSilhouette = allValues.reduce((a, b) => a + b, 0) / allValues.length;

// One horizontal bar per sample, samples stacked cluster-by-cluster with a
// thin gap between clusters (mirrors sklearn's silhouette_plot convention).
const categories = [];
const barValues = [];
const barColors = [];
const barClusters = [];
const clusterAverages = [];
const gap = 3;
let cursor = 0;

clusters.forEach((cluster, ci) => {
  const clusterStart = cursor;
  cluster.values.forEach((v) => {
    categories.push("");
    barValues.push(v);
    barColors.push(t.palette[ci % t.palette.length]);
    barClusters.push(ci);
    cursor++;
  });
  const clusterEnd = cursor;
  const clusterAvg = cluster.values.reduce((a, b) => a + b, 0) / cluster.values.length;
  clusterAverages.push({ name: cluster.name, mid: (clusterStart + clusterEnd - 1) / 2, avg: clusterAvg });
  for (let g = 0; g < gap; g++) {
    categories.push("");
    barValues.push(0);
    barColors.push("transparent");
    barClusters.push(-1);
    cursor++;
  }
});

const barData = barValues.map((v, i) => ({ value: v, itemStyle: { color: barColors[i], borderRadius: 3 } }));

// Layout (shared so the graphic overlays never drift from the grid)
const size = window.ANYPLOT_SIZE;
const margin = { left: 190, right: 60, top: 90, bottom: 70 };
const plotWidth = size.width - margin.left - margin.right;
const plotHeight = size.height - margin.top - margin.bottom;
// even 0.2 steps from -0.2 (or lower, when a score needs it) up to 1
const xMin = Math.min(-0.2, Math.floor(Math.min(...allValues) * 5) / 5);
const xMax = 1;
const xToPixel = (x) => margin.left + ((x - xMin) / (xMax - xMin)) * plotWidth;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Home Energy · silhouette-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: margin.left, right: margin.right, top: margin.top, bottom: margin.bottom },
  tooltip: {
    trigger: "item",
    formatter: (p) => `${clusters[barClusters[p.dataIndex]]?.name ?? ""}<br/>${SILHOUETTE}: ${Number(p.value).toFixed(2)}`,
  },
  xAxis: {
    type: "value",
    name: SILHOUETTE,
    nameLocation: "middle",
    nameGap: 36,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
    interval: 0.2,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(1) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: categories,
    inverse: true,
    axisLabel: { show: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      type: "bar",
      data: barData,
      barCategoryGap: "0%",
      markLine: {
        symbol: "none",
        silent: true,
        label: { show: false },
        lineStyle: { color: t.ink, type: "dashed", width: 2.5 },
        data: [{ xAxis: avgSilhouette }],
      },
    },
  ],
  graphic: clusterAverages
    .map((c) => ({
      type: "text",
      left: 20,
      top: margin.top + (c.mid / cursor) * plotHeight - 12,
      style: {
        text: `{name|${c.name}}\n{avg|avg ${c.avg.toFixed(2)}}`,
        rich: {
          name: { fill: t.inkSoft, fontSize: 14, fontWeight: 600, lineHeight: 18 },
          avg: { fill: t.inkSoft, fontSize: 14, lineHeight: 18 },
        },
      },
    }))
    .concat([
      {
        type: "text",
        left: xToPixel(avgSilhouette) + 8,
        top: margin.top - 22,
        style: {
          text: `avg = ${avgSilhouette.toFixed(2)}`,
          fill: t.ink,
          fontSize: 14,
          fontWeight: 600,
        },
      },
    ]),
});
