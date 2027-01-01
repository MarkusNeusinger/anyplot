// anyplot.ai
// dendrogram-radial: Radial Dendrogram
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-09-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const NAME = "Stone"; // role: labels
const STONE_TYPE = "Stone type"; // role: clusters
const FEATURES = [
  "Density (g/cm³)",
  "Porosity (%)",
  "Compressive strength (MPa)",
  "Flexural strength (MPa)",
  "Quartz content (%)",
]; // role: feature_

// Data: replace this block with your own records, one object per row
// 60 invented building stones, 12 per type, scattered around typical values.
const typical = {
  Granite: [2.65, 0.8, 200, 15, 30],
  Marble: [2.7, 0.6, 110, 12, 3],
  Limestone: [2.4, 8, 60, 7, 4],
  Sandstone: [2.3, 14, 70, 8, 75],
  Slate: [2.78, 0.5, 130, 55, 25],
};
let seed = 42;
const nextRandom = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return (seed + 0.5) / 4294967296;
};
const nextNormal = () => Math.sqrt(-2 * Math.log(nextRandom())) * Math.cos(2 * Math.PI * nextRandom());
const data = Object.entries(typical).flatMap(([type, values]) =>
  d3.range(12).map((i) => {
    const row = { [NAME]: `${type} ${i + 1}`, [STONE_TYPE]: type };
    FEATURES.forEach((feature, k) => {
      const v = values[k] * (1 + 0.09 * nextNormal());
      row[feature] = +v.toFixed(k === 0 ? 2 : 1);
    });
    return row;
  }),
);

// Plot: reads only data and the constants above
// Rows with a missing measurement are left out, then every feature is z-scored
const rows = data.filter((d) => FEATURES.every((f) => d[f] != null));
const zscored = rows.map(() => []);
FEATURES.forEach((feature) => {
  const mean = d3.mean(rows, (d) => d[feature]);
  const sd = d3.deviation(rows, (d) => d[feature]) || 1;
  rows.forEach((d, i) => zscored[i].push((d[feature] - mean) / sd));
});

// Average-linkage (UPGMA) agglomerative clustering on Euclidean distances
const distance = (a, b) => Math.hypot(...a.map((v, k) => v - b[k]));
let active = rows.map((d, i) => ({ row: d, index: i, size: 1, height: 0 }));
const pairDist = new Map();
const key = (a, b) => (a.id < b.id ? `${a.id}|${b.id}` : `${b.id}|${a.id}`);
active.forEach((node, i) => (node.id = i));
active.forEach((a) => active.forEach((b) => a.id < b.id && pairDist.set(key(a, b), distance(zscored[a.index], zscored[b.index]))));
let nextId = active.length;
while (active.length > 1) {
  let best = null;
  active.forEach((a, i) =>
    active.slice(i + 1).forEach((b) => {
      const dist = pairDist.get(key(a, b));
      if (best === null || dist < best.dist) best = { a, b, dist };
    }),
  );
  const { a, b, dist } = best;
  const merged = { id: nextId++, children: [a, b], size: a.size + b.size, height: dist };
  active = active.filter((n) => n !== a && n !== b);
  active.forEach((n) => pairDist.set(key(n, merged), (pairDist.get(key(n, a)) * a.size + pairDist.get(key(n, b)) * b.size) / merged.size));
  active.push(merged);
}

const root = d3.hierarchy(active[0]);
const leafCount = root.leaves().length;
const maxHeight = root.data.height;
const types = Array.from(new Set(rows.map((d) => d[STONE_TYPE])));
const typeColor = d3.scaleOrdinal().domain(types).range(t.palette);
// A merge is pure when all its leaves share one stone type; otherwise it is neutral
root.eachAfter((n) => {
  const set = n.children ? new Set(n.children.map((c) => c.stoneType)) : new Set([n.data.row[STONE_TYPE]]);
  n.stoneType = set.size === 1 && !set.has(null) ? [...set][0] : null;
});
const branchColor = (n) => (n.stoneType === null ? t.inkSoft : typeColor(n.stoneType));

// Layout: equal angular leaf spacing; radius is the merge distance, root at the center
const titleSpace = 110;
const outerRadius = Math.min(width, height - titleSpace) / 2 - 110;
d3.cluster().size([2 * Math.PI * (1 - 1 / leafCount), outerRadius])(root);
const radius = d3.scaleLinear().domain([maxHeight, 0]).range([0, outerRadius]);
root.each((n) => (n.r = radius(n.data.height)));
const point = (angle, r) => [r * Math.cos(angle - Math.PI / 2), r * Math.sin(angle - Math.PI / 2)];
const fmt = (p) => p.map((v) => v.toFixed(2)).join(" ");

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g");

// Rings at round merge distances
// (a ring closer to the center than 60 px would sit on the root's branches)
const ringValues = d3.ticks(0, maxHeight, 5).filter((v) => v > 0 && radius(v) > 60);
g.append("g")
  .selectAll("circle")
  .data(ringValues)
  .join("circle")
  .attr("r", (v) => radius(v))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.2)
  .attr("stroke-dasharray", "2 5");

// Branches: an arc at each merge radius plus a radial line to each child
const internal = root.descendants().filter((n) => n.children);
g.append("g")
  .attr("fill", "none")
  .attr("stroke-linecap", "round")
  .selectAll("path.arc")
  .data(internal)
  .join("path")
  .attr("d", (n) => {
    const [a, b] = n.children.map((c) => c.x).sort((p, q) => p - q);
    return `M${fmt(point(a, n.r))} A${n.r.toFixed(2)} ${n.r.toFixed(2)} 0 ${b - a > Math.PI ? 1 : 0} 1 ${fmt(point(b, n.r))}`;
  })
  .attr("stroke", branchColor)
  .attr("stroke-width", 2.4)
  .append("title")
  .text((n) => `Merge of ${n.data.size} stones at distance ${n.data.height.toFixed(2)}`);
g.append("g")
  .attr("fill", "none")
  .attr("stroke-linecap", "round")
  .selectAll("path")
  .data(root.links())
  .join("path")
  .attr("d", (l) => `M${fmt(point(l.target.x, l.source.r))} L${fmt(point(l.target.x, l.target.r))}`)
  .attr("stroke", (l) => branchColor(l.target))
  .attr("stroke-width", 2.4);

// Ring labels sit in the empty gap between the last and the first leaf
const gapAngle = -Math.PI / leafCount;
g.append("g")
  .selectAll("text")
  .data(ringValues)
  .join("text")
  .attr("transform", (v) => `translate(${point(gapAngle, radius(v)).join(",")})`)
  .attr("text-anchor", "middle")
  .attr("dy", "0.35em")
  .attr("fill", t.inkSoft)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 4)
  .attr("paint-order", "stroke")
  .style("font-size", "13px")
  .style("font-family", "sans-serif")
  .text((v) => v);

// Leaf markers and labels
const leaves = root.leaves();
g.append("g")
  .selectAll("circle")
  .data(leaves)
  .join("circle")
  .attr("transform", (n) => `translate(${point(n.x, n.r).join(",")})`)
  .attr("r", 4.5)
  .attr("fill", (n) => typeColor(n.data.row[STONE_TYPE]))
  .append("title")
  .text((n) => {
    const row = n.data.row;
    return `${row[NAME]}\n${FEATURES.map((f) => `${f}: ${row[f]}`).join("\n")}`;
  });
g.append("g")
  .selectAll("text")
  .data(leaves)
  .join("text")
  .attr("transform", (n) => `rotate(${(n.x * 180) / Math.PI - 90}) translate(${n.r + 11},0) ${n.x >= Math.PI ? "rotate(180)" : ""}`)
  .attr("text-anchor", (n) => (n.x < Math.PI ? "start" : "end"))
  .attr("dy", "0.32em")
  .attr("fill", (n) => typeColor(n.data.row[STONE_TYPE]))
  .style("font-size", "15px")
  .style("font-family", "sans-serif")
  .text((n) => n.data.row[NAME]);

// Center the drawing, labels included, below the title block
const bbox = g.node().getBBox();
g.attr("transform", `translate(${width / 2 - bbox.x - bbox.width / 2},${(height + titleSpace) / 2 - bbox.y - bbox.height / 2})`);

// Legend
const hasMixed = root.descendants().some((n) => n.stoneType === null);
const legendEntries = [
  ...types.map((type) => ({ name: type, color: typeColor(type) })),
  ...(hasMixed ? [{ name: "Mixed types", color: t.inkSoft }] : []),
];
const legend = svg.append("g").attr("transform", `translate(40, ${titleSpace + 10})`);
legend
  .append("text")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .style("font-family", "sans-serif")
  .text(STONE_TYPE);
legend
  .selectAll("g")
  .data(legendEntries)
  .join("g")
  .attr("transform", (_, i) => `translate(0, ${30 + i * 26})`)
  .call((sel) => {
    sel.append("rect").attr("width", 14).attr("height", 14).attr("y", -11).attr("fill", (d) => d.color);
    sel
      .append("text")
      .attr("x", 22)
      .attr("fill", t.inkSoft)
      .style("font-size", "15px")
      .style("font-family", "sans-serif")
      .text((d) => d.name);
  });

// Title and subtitle
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .style("font-family", "sans-serif")
  .text("dendrogram-radial · javascript · d3 · anyplot.ai");
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 74)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .style("font-family", "sans-serif")
  .text("Building stones by five measured properties · rings show the merge distance");
