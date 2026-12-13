// anyplot.ai
// network-directed: Directed Network Graph
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 90, bottom: 45, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const radius = 26;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group

// Data: a software package dependency graph, one row per edge; an arrow runs
// from a package to the package it imports (its dependency)
const layerOf = {
  app: "Entry points", cli: "Entry points", worker: "Entry points",
  api: "Services", admin: "Services", scheduler: "Services",
  auth: "Middleware", cache: "Middleware", queue: "Middleware",
  db: "Foundation", config: "Foundation", logging: "Foundation", utils: "Foundation",
};
const imports = [
  ["app", "api"], ["app", "admin"],
  ["cli", "scheduler"], ["cli", "admin"],
  ["worker", "scheduler"],
  ["api", "auth"], ["api", "cache"],
  ["worker", "queue"],
  ["admin", "auth"], ["admin", "db"],
  ["scheduler", "queue"], ["scheduler", "db"],
  ["auth", "db"], ["auth", "config"],
  ["cache", "config"], ["cache", "logging"],
  ["queue", "config"], ["queue", "utils"],
];
const data = imports.map(([source, target]) => ({
  [SOURCE]: source,
  [TARGET]: target,
  [SOURCE_GROUP]: layerOf[source],
  [TARGET_GROUP]: layerOf[target],
}));

// Plot: reads only data and the constants above
const edgeRows = data.filter((d) => d[SOURCE] != null && d[TARGET] != null);

// Nodes in order of appearance, each with its group; groups become the tiers
const nodeGroup = new Map();
for (const d of edgeRows) {
  if (!nodeGroup.has(d[SOURCE])) nodeGroup.set(d[SOURCE], d[SOURCE_GROUP]);
  if (!nodeGroup.has(d[TARGET])) nodeGroup.set(d[TARGET], d[TARGET_GROUP]);
}
const groups = [...new Set(nodeGroup.values())];
const groupColor = d3.scaleOrdinal().domain(groups).range(t.palette);

// Weight each edge by its target's in-degree: packages many others depend on
// ("db", "config") read as thicker, more prominent arrows.
const inDegree = d3.rollup(edgeRows, (v) => v.length, (d) => d[TARGET]);
const weightScale = d3
  .scaleLinear()
  .domain([1, d3.max(inDegree.values())])
  .range([2, 3.2])
  .clamp(true);
const edges = edgeRows.map((d) => ({
  source: d[SOURCE],
  target: d[TARGET],
  weight: weightScale(inDegree.get(d[TARGET])),
}));

// Layout: one column per group; every column's node row spans the same
// fraction of the plot height regardless of node count.
const tierX = d3.scalePoint().domain(groups).range([margin.left, margin.left + iw]);
const yScale = d3.scaleLinear().domain([0, 1]).range([margin.top + ih * 0.08, margin.top + ih * 0.92]);

const nodeById = new Map();
for (const group of groups) {
  const ids = [...nodeGroup].filter(([, g]) => g === group).map(([id]) => id);
  ids.forEach((id, i) => {
    const frac = ids.length > 1 ? i / (ids.length - 1) : 0.5;
    nodeById.set(id, { id, x: tierX(group), y: yScale(frac), tier: groups.indexOf(group), color: groupColor(group) });
  });
}

// Trim a quadratic curve to the circle boundary at both ends so the
// arrowhead lands right at the node edge instead of under the fill.
function edgePath(source, target, bow) {
  const mx = (source.x + target.x) / 2;
  const my = (source.y + target.y) / 2 + bow;
  const d1x = mx - source.x, d1y = my - source.y;
  const len1 = Math.hypot(d1x, d1y) || 1;
  const sx = source.x + (d1x / len1) * radius;
  const sy = source.y + (d1y / len1) * radius;
  const d2x = target.x - mx, d2y = target.y - my;
  const len2 = Math.hypot(d2x, d2y) || 1;
  const ex = target.x - (d2x / len2) * (radius + 2);
  const ey = target.y - (d2y / len2) * (radius + 2);
  return `M${sx},${sy} Q${mx},${my} ${ex},${ey}`;
}

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

svg
  .append("defs")
  .append("marker")
  .attr("id", "arrowhead")
  .attr("viewBox", "0 0 10 10")
  .attr("refX", 9)
  .attr("refY", 5)
  .attr("markerWidth", 8)
  .attr("markerHeight", 8)
  .attr("orient", "auto")
  .append("path")
  .attr("d", "M0,0 L10,5 L0,10 Z")
  .attr("fill", t.inkSoft);

// --- Edges (drawn first, so nodes sit on top) --------------------------------
svg
  .selectAll("path.edge")
  .data(edges)
  .join("path")
  .attr("class", "edge")
  .attr("d", (d) => {
    const source = nodeById.get(d.source);
    const target = nodeById.get(d.target);
    const bow = target.tier - source.tier === 1 ? 0 : -60;
    return edgePath(source, target, bow);
  })
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.85)
  .attr("stroke-width", (d) => d.weight)
  .attr("marker-end", "url(#arrowhead)");

// --- Nodes --------------------------------------------------------------------
const node = svg
  .selectAll("g.node")
  .data([...nodeById.values()])
  .join("g")
  .attr("class", "node")
  .attr("transform", (d) => `translate(${d.x},${d.y})`);

node
  .append("circle")
  .attr("r", radius)
  .attr("fill", (d) => d.color)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 3);

node
  .append("text")
  .attr("y", radius + 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", 500)
  .text((d) => d.id);

// --- Tier headers (double as the color legend) -------------------------------
svg
  .selectAll("text.tier")
  .data(groups)
  .join("text")
  .attr("class", "tier")
  .attr("x", (d) => tierX(d))
  .attr("y", margin.top - 46)
  .attr("text-anchor", "middle")
  .attr("fill", (d) => groupColor(d))
  .style("font-size", "14px")
  .style("font-weight", 700)
  .style("letter-spacing", "0.5px")
  .text((d) => d.toUpperCase());

// --- Title ---------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", 600)
  .text("network-directed · javascript · d3 · anyplot.ai");
