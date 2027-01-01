// anyplot.ai
// silhouette-basic: Silhouette Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 230, bottom: 100, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LENGTH = "Length (mm)";  // role: samples
const WIDTH = "Width (mm)";  // second feature of the samples
const CLUSTER = "Cluster";  // role: cluster_labels
const SILHOUETTE = "Silhouette Coefficient";  // role: silhouette_values

// Data: replace this block with your own records, one object per sample
// (invented metal brackets, k-means with k = 3, silhouette computed from the
// points and their labels; fixed-seed LCG in place of a seeded RNG, which the
// browser lacks)
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function randNormal(mean, std) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}
const K = 3;
const groups = [
  { count: 45, length: [72, 6], width: [38, 4.5] },
  { count: 50, length: [108, 15], width: [68, 12] },
  { count: 45, length: [142, 6], width: [98, 5] },
];
const points = groups.flatMap((g) =>
  Array.from({ length: g.count }, () => [
    Math.max(50, Math.min(165, randNormal(...g.length))),
    Math.max(25, Math.min(115, randNormal(...g.width))),
  ]),
);
const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);

// k-means: deterministic farthest-first start, then Lloyd iterations
const centroids = [points[0]];
while (centroids.length < K) {
  centroids.push(
    d3.greatest(points, (p) => d3.min(centroids, (c) => dist(p, c))),
  );
}
let labels = [];
for (let iter = 0; iter < 50; iter++) {
  labels = points.map((p) => d3.leastIndex(centroids, (c) => dist(p, c)));
  for (let k = 0; k < K; k++) {
    const members = points.filter((_, i) => labels[i] === k);
    centroids[k] = [d3.mean(members, (p) => p[0]), d3.mean(members, (p) => p[1])];
  }
}

// number the clusters by centroid length, so Cluster 0 is the shortest brackets
const rank = d3.sort(d3.range(K), (k) => centroids[k][0]);
labels = labels.map((k) => rank.indexOf(k));

// silhouette s =(b - a) / max(a, b); 0 for a cluster of one
const silhouettes = points.map((p, i) => {
  const mean = Array.from({ length: K }, (_, k) => {
    const others = points.filter((q, j) => labels[j] === k && j !== i);
    return others.length ? d3.mean(others, (q) => dist(p, q)) : NaN;
  });
  const a = mean[labels[i]];
  if (Number.isNaN(a)) return 0;
  const b = d3.min(mean.filter((m, k) => k !== labels[i] && !Number.isNaN(m)));
  return (b - a) / Math.max(a, b);
});

const data = points.map((p, i) => ({
  [LENGTH]: p[0],
  [WIDTH]: p[1],
  [CLUSTER]: `Cluster ${labels[i]}`,
  [SILHOUETTE]: silhouettes[i],
}));

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[SILHOUETTE] != null);
const clusters = Array.from(new Set(valid.map((d) => d[CLUSTER]))).map((label, i) => {
  const values = valid
    .filter((d) => d[CLUSTER] === label)
    .map((d) => d[SILHOUETTE])
    .sort((a, b) => b - a);
  return { label, index: i, values, avg: d3.mean(values) };
});

const allValues = valid.map((d) => d[SILHOUETTE]);
const overallAvg = d3.mean(allValues);

// --- Sample-space row layout (one thin bar per sample, gap between clusters)
const GAP = 10;
let cursor = 0;
const rows = [];
for (const cluster of clusters) {
  const start = cursor;
  cluster.values.forEach((val, i) =>
    rows.push({ y0: cursor + i, y1: cursor + i + 1, val, cluster }),
  );
  cursor += cluster.values.length;
  cluster.mid = (start + cursor) / 2;
  cursor += GAP;
}
const ySpaceMax = cursor - GAP;

// --- Scales -------------------------------------------------------------
const xMin = Math.min(-0.1, d3.min(allValues) - 0.02);
const x = d3.scaleLinear().domain([xMin, 1]).nice().range([0, iw]);
const y = d3.scaleLinear().domain([0, ySpaceMax]).range([0, ih]);

// --- SVG mount ------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Gridlines (value axis) -------------------------------------------------
g.selectAll(".grid-line")
  .data(x.ticks(6))
  .join("line")
  .attr("class", "grid-line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid);

// --- Zero-reference line -----------------------------------------------------
g.append("line")
  .attr("x1", x(0))
  .attr("x2", x(0))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// --- Per-sample silhouette bars ---------------------------------------------
g.selectAll("rect")
  .data(rows)
  .join("rect")
  .attr("x", (d) => x(Math.min(0, d.val)))
  .attr("width", (d) => Math.abs(x(d.val) - x(0)))
  .attr("y", (d) => y(d.y0))
  .attr("height", (d) => y(d.y1) - y(d.y0) + 0.5)
  .attr("shape-rendering", "crispEdges")
  .attr("fill", (d) => t.palette[d.cluster.index])
  .append("title")
  .text((d) => `${d.cluster.label}: silhouette ${d.val.toFixed(2)}`);

// --- Overall average reference line -----------------------------------------
g.append("line")
  .attr("x1", x(overallAvg))
  .attr("x2", x(overallAvg))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.ink)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "6,5");

g.append("text")
  .attr("x", x(overallAvg) + 10)
  .attr("y", -18)
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text(`Overall avg = ${overallAvg.toFixed(2)}`);

// --- X axis -------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 28)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(SILHOUETTE);

// --- Cluster legend + per-cluster average annotation ------------------------
const clusterLabel = g
  .selectAll(".cluster-label")
  .data(clusters)
  .join("g")
  .attr("class", "cluster-label")
  .attr("transform", (d) => `translate(${iw + 24},${y(d.mid)})`);

clusterLabel
  .append("rect")
  .attr("x", 0)
  .attr("y", -9)
  .attr("width", 16)
  .attr("height", 16)
  .attr("rx", 3)
  .attr("fill", (d) => t.palette[d.index]);

clusterLabel
  .append("text")
  .attr("x", 24)
  .attr("y", -1)
  .attr("dy", "0.35em")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text((d) => d.label);

clusterLabel
  .append("text")
  .attr("x", 24)
  .attr("y", 20)
  .attr("dy", "0.35em")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text((d) => `avg = ${d.avg.toFixed(2)}`);

// --- Title --------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("Metal Brackets · silhouette-basic · javascript · d3 · anyplot.ai");
