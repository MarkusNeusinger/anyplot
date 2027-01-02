// anyplot.ai
// dendrogram-basic: Basic Dendrogram
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 185, bottom: 130, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LOT = "Lot";  // role: labels
const REGION = "Region";  // region of origin, colors the leaves
const FEATURES = ["Caffeine (%)", "pH", "Moisture (%)", "Sugar (%)", "Lipids (%)"];  // role: feature_

// Data: coffee lots from four growing regions, five measured columns from a seeded generator
const data = (() => {
  let seed = 20240611;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const normal = () => {
    const u = Math.max(rand(), 1e-9);
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rand());
  };
  // mean and spread per feature and region: the regions differ, with a little overlap
  const profile = {
    A: { mean: [1.35, 5.05, 11.2, 7.4, 13.0], sd: [0.10, 0.08, 0.5, 0.5, 0.7] },
    B: { mean: [1.15, 5.25, 10.4, 8.6, 14.6], sd: [0.10, 0.08, 0.5, 0.5, 0.7] },
    C: { mean: [1.55, 4.90, 11.8, 6.6, 12.2], sd: [0.10, 0.08, 0.5, 0.5, 0.7] },
    D: { mean: [1.25, 5.10, 10.9, 7.9, 13.6], sd: [0.10, 0.08, 0.5, 0.5, 0.7] },
  };
  const counts = { A: 4, B: 4, C: 3, D: 3 };
  const rows = [];
  for (const [region, n] of Object.entries(counts)) {
    for (let i = 1; i <= n; i++) {
      const row = { [LOT]: `Lot ${region}${i}`, [REGION]: `Region ${region}` };
      FEATURES.forEach((f, k) => {
        row[f] = +(profile[region].mean[k] + profile[region].sd[k] * normal()).toFixed(2);
      });
      rows.push(row);
    }
  }
  return rows;
})();

// Plot: standardize the features, then average-linkage agglomeration
const items = data.filter((d) => FEATURES.every((f) => d[f] != null));
const z = FEATURES.map((f) => {
  const mu = d3.mean(items, (d) => d[f]);
  const sd = d3.deviation(items, (d) => d[f]);
  return items.map((d) => (d[f] - mu) / sd);
});
const pointDist = items.map((_, i) =>
  items.map((_, j) => Math.sqrt(d3.sum(z, (col) => (col[i] - col[j]) ** 2)))
);
let clusters = items.map((d, i) => ({ members: [i], node: { name: d[LOT], h: 0, region: d[REGION] } }));
while (clusters.length > 1) {
  let best = { dist: Infinity, a: 0, b: 1 };
  for (let a = 0; a < clusters.length; a++) {
    for (let b = a + 1; b < clusters.length; b++) {
      const dist = d3.mean(clusters[a].members.flatMap((i) => clusters[b].members.map((j) => pointDist[i][j])));
      if (dist < best.dist) best = { dist, a, b };
    }
  }
  const { a, b, dist } = best;
  const merged = {
    members: [...clusters[a].members, ...clusters[b].members],
    node: { name: "merge", h: dist, children: [clusters[a].node, clusters[b].node] },
  };
  clusters = clusters.filter((_, i) => i !== a && i !== b).concat(merged);
}
const treeData = clusters[0].node;

// Colors: one per region, taken from the records in order of appearance
const regions = [...new Set(items.map((d) => d[REGION]))];
const regionColor = d3.scaleOrdinal().domain(regions).range(t.palette);

const root = d3.hierarchy(treeData);
d3.cluster().size([iw, ih]).separation(() => 1)(root);

// Heights come from the linkage distance (leaves at 0, bottom)
const maxH = root.data.h;
const yScale = d3.scaleLinear().domain([0, maxH * 1.04]).range([ih, 0]);
root.descendants().forEach((d) => {
  d.y = yScale(d.data.h);
  const regionSet = new Set(d.leaves().map((leaf) => leaf.data.region));
  d._region = regionSet.size === 1 ? [...regionSet][0] : null;
});
const branchColor = (d) => (d._region ? regionColor(d._region) : t.inkSoft);

const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Horizontal gridlines
g.selectAll("line.grid")
  .data(yScale.ticks(6))
  .join("line")
  .attr("class", "grid")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => yScale(d))
  .attr("y2", (d) => yScale(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Crossbars: each merge spans its two children at the merge distance
const internals = root.descendants().filter((d) => d.children);

g.selectAll("line.hbar")
  .data(internals)
  .join("line")
  .attr("class", "hbar")
  .attr("x1", (d) => d3.min(d.children, (c) => c.x))
  .attr("y1", (d) => d.y)
  .attr("x2", (d) => d3.max(d.children, (c) => c.x))
  .attr("y2", (d) => d.y)
  .attr("stroke", branchColor)
  .attr("stroke-width", 2)
  .attr("stroke-linecap", "round")
  .append("title")
  .text((d) => `Merge of ${d.leaves().length} lots at distance ${d.data.h.toFixed(2)}`);

// Stems: each node up to its parent's merge height
g.selectAll("line.vbar")
  .data(root.descendants().filter((d) => d.parent))
  .join("line")
  .attr("class", "vbar")
  .attr("x1", (d) => d.x)
  .attr("y1", (d) => d.parent.y)
  .attr("x2", (d) => d.x)
  .attr("y2", (d) => d.y)
  .attr("stroke", branchColor)
  .attr("stroke-width", 2)
  .attr("stroke-linecap", "round");

// Leaf dots carry the region color
const leaves = root.leaves();

g.selectAll("circle.leaf")
  .data(leaves)
  .join("circle")
  .attr("class", "leaf")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", 7)
  .attr("fill", (d) => regionColor(d.data.region))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2)
  .append("title")
  .text((d) => `${d.data.name} (${d.data.region})`);

// Leaf labels in the normal text color, rotated -45°
g.selectAll("text.leaf-label")
  .data(leaves)
  .join("text")
  .attr("class", "leaf-label")
  .attr("transform", (d) => `translate(${d.x},${d.y + 16}) rotate(-45)`)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => d.data.name);

// Height axis
const yAxisGroup = g.append("g").call(d3.axisLeft(yScale).ticks(6).tickFormat(d3.format(".1f")));
yAxisGroup.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
yAxisGroup.selectAll("line").attr("stroke", t.grid);
yAxisGroup.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -68)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text("Average linkage distance");

// Legend (inside right margin)
const legendG = g.append("g").attr("transform", `translate(${iw + 22}, 10)`);

regions.forEach((name, i) => {
  const row = legendG.append("g").attr("transform", `translate(0, ${i * 30})`);
  row.append("circle").attr("r", 7).attr("cx", 7).attr("fill", regionColor(name));
  row.append("text")
    .attr("x", 22)
    .attr("y", 6)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(name);
});

// Title
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("dendrogram-basic · javascript · d3 · anyplot.ai");
