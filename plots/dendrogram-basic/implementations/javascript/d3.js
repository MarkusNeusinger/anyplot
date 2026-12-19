// anyplot.ai
// dendrogram-basic: Basic Dendrogram
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 185, bottom: 130, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LABEL = "Language";  // role: labels
const FAMILY = "Family";  // role: extra
const FEATURES = ["feature_1", "feature_2", "feature_3", "feature_4", "feature_5"];  // role: feature_

// Data: replace this block with your own records, one object per item
// Features are 1-10 ratings: static typing, compiled, functional style, verbosity, data / numeric libraries
const data = [
  { [LABEL]: "C", [FAMILY]: "C / Systems", feature_1: 6, feature_2: 10, feature_3: 1, feature_4: 4, feature_5: 3 },
  { [LABEL]: "C++", [FAMILY]: "C / Systems", feature_1: 7, feature_2: 10, feature_3: 3, feature_4: 6, feature_5: 4 },
  { [LABEL]: "Obj-C", [FAMILY]: "C / Systems", feature_1: 6, feature_2: 9, feature_3: 2, feature_4: 7, feature_5: 2 },
  { [LABEL]: "Java", [FAMILY]: "JVM Languages", feature_1: 8, feature_2: 8, feature_3: 3, feature_4: 9, feature_5: 4 },
  { [LABEL]: "Kotlin", [FAMILY]: "JVM Languages", feature_1: 8, feature_2: 8, feature_3: 5, feature_4: 5, feature_5: 4 },
  { [LABEL]: "Scala", [FAMILY]: "JVM Languages", feature_1: 9, feature_2: 8, feature_3: 8, feature_4: 6, feature_5: 5 },
  { [LABEL]: "Haskell", [FAMILY]: "Functional", feature_1: 10, feature_2: 9, feature_3: 10, feature_4: 3, feature_5: 4 },
  { [LABEL]: "Erlang", [FAMILY]: "Functional", feature_1: 3, feature_2: 5, feature_3: 9, feature_4: 4, feature_5: 2 },
  { [LABEL]: "Elixir", [FAMILY]: "Functional", feature_1: 3, feature_2: 5, feature_3: 9, feature_4: 3, feature_5: 3 },
  { [LABEL]: "JavaScript", [FAMILY]: "Web", feature_1: 2, feature_2: 1, feature_3: 5, feature_4: 4, feature_5: 3 },
  { [LABEL]: "TypeScript", [FAMILY]: "Web", feature_1: 7, feature_2: 2, feature_3: 5, feature_4: 5, feature_5: 3 },
  { [LABEL]: "Python", [FAMILY]: "Data Science", feature_1: 2, feature_2: 1, feature_3: 4, feature_4: 3, feature_5: 9 },
  { [LABEL]: "R", [FAMILY]: "Data Science", feature_1: 1, feature_2: 1, feature_3: 6, feature_4: 3, feature_5: 10 },
  { [LABEL]: "Julia", [FAMILY]: "Data Science", feature_1: 4, feature_2: 7, feature_3: 6, feature_4: 3, feature_5: 9 }
];

// Plot: reads only data and the constants above
// Items with a missing feature are left out, the rest are standardised to z-scores
const rows = data.filter((d) => FEATURES.every((f) => d[f] != null));
const z = FEATURES.map((f) => {
  const mean = d3.mean(rows, (d) => d[f]);
  const sd = d3.deviation(rows, (d) => d[f]) || 1;
  return rows.map((d) => (d[f] - mean) / sd);
});
const dist = (i, j) => Math.hypot(...z.map((col) => col[i] - col[j]));

// Language families, coloured in Imprint palette order
const families = [...new Set(rows.map((d) => d[FAMILY]))];

// Average-linkage agglomerative clustering on Euclidean distances
let clusters = rows.map((d, i) => ({ name: d[LABEL], family: families.indexOf(d[FAMILY]), h: 0, members: [i] }));
while (clusters.length > 1) {
  let best = { h: Infinity, a: 0, b: 1 };
  for (let a = 0; a < clusters.length; a++) {
    for (let b = a + 1; b < clusters.length; b++) {
      const h = d3.mean(clusters[a].members.flatMap((i) => clusters[b].members.map((j) => dist(i, j))));
      if (h < best.h) best = { h, a, b };
    }
  }
  const pair = [clusters[best.a], clusters[best.b]].sort((p, q) => d3.min(p.members) - d3.min(q.members));
  const merged = { name: "", h: best.h, children: pair, members: pair.flatMap((c) => c.members) };
  clusters = clusters.filter((_, k) => k !== best.a && k !== best.b).concat(merged);
}
const treeData = clusters[0];
const maxH = treeData.h;

// Build hierarchy and compute x-positions via cluster layout
const root = d3.hierarchy(treeData);
d3.cluster().size([iw, ih]).separation(() => 1)(root);

// Override y with merge-distance positions (0 at the leaves, root at the top)
root.descendants().forEach((d) => {
  d.y = ih * (1 - d.data.h / maxH);
});

// Family of each node (-1 = mixed subtree)
root.descendants().forEach((d) => {
  const familySet = new Set(d.leaves().map((leaf) => leaf.data.family));
  d._family = familySet.size === 1 ? [...familySet][0] : -1;
});

// SVG
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Y scale for the distance axis
const yScale = d3.scaleLinear()
  .domain([0, maxH])
  .range([ih, 0]);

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

// Internal node horizontal bars (spanning children's x range)
const internals = root.descendants().filter((d) => d.children);

g.selectAll("line.hbar")
  .data(internals)
  .join("line")
  .attr("class", "hbar")
  .attr("x1", (d) => d3.min(d.children, (c) => c.x))
  .attr("y1", (d) => d.y)
  .attr("x2", (d) => d3.max(d.children, (c) => c.x))
  .attr("y2", (d) => d.y)
  .attr("stroke", (d) => (d._family >= 0 ? t.palette[d._family] : t.inkSoft))
  .attr("stroke-width", 2)
  .attr("stroke-linecap", "round");

// Vertical bars: each node up to its parent's merge height
const nonRoot = root.descendants().filter((d) => d.parent);

g.selectAll("line.vbar")
  .data(nonRoot)
  .join("line")
  .attr("class", "vbar")
  .attr("x1", (d) => d.x)
  .attr("y1", (d) => d.parent.y)
  .attr("x2", (d) => d.x)
  .attr("y2", (d) => d.y)
  .attr("stroke", (d) => (d._family >= 0 ? t.palette[d._family] : t.inkSoft))
  .attr("stroke-width", 2)
  .attr("stroke-linecap", "round");

// Leaf circles (coloured by language family)
const leaves = root.leaves();

g.selectAll("circle.leaf")
  .data(leaves)
  .join("circle")
  .attr("class", "leaf")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", 5)
  .attr("fill", (d) => t.palette[d.data.family])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// Leaf labels (rotated -45° so they extend down-left from the leaf)
g.selectAll("text.leaf-label")
  .data(leaves)
  .join("text")
  .attr("class", "leaf-label")
  .attr("transform", (d) => `translate(${d.x},${d.y + 12}) rotate(-45)`)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-weight", "500")
  .text((d) => d.data.name);

// Left Y axis (merge distance)
const yAxisGroup = g.append("g")
  .call(
    d3.axisLeft(yScale)
      .ticks(6)
      .tickFormat(d3.format(".1f"))
  );

yAxisGroup.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px");
yAxisGroup.selectAll("line")
  .attr("stroke", t.grid);
yAxisGroup.select(".domain")
  .attr("stroke", t.inkSoft);

// Y axis label
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -60)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Merge distance (average linkage, z-scored features)");

// Legend (inside right margin)
const legendG = g.append("g")
  .attr("transform", `translate(${iw + 22}, 10)`);

families.forEach((name, i) => {
  const row = legendG.append("g")
    .attr("transform", `translate(0, ${i * 26})`);

  row.append("circle")
    .attr("r", 6)
    .attr("cx", 6)
    .attr("fill", t.palette[i]);

  row.append("text")
    .attr("x", 18)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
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
