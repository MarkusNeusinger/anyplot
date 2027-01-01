// anyplot.ai
// network-directed: Directed Network Graph
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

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

// The data has no weight column, so every edge shares one stroke width and
// one arrowhead size.
const edgeWidth = 2.5;
const edges = edgeRows.map((d) => ({ source: d[SOURCE], target: d[TARGET] }));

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

// Edge routing, found from the positions alone: each target's arrowheads are
// spread around its circle in the order of their sources, and each edge takes
// the smallest bow whose curve keeps clear of every node and node name it does
// not join, and of the arrowheads of the other edges.
const gap = radius * 0.5;
const labelBox = (n) => {
  const halfW = n.id.length * 4.4 + 6;
  return { x0: n.x - halfW, x1: n.x + halfW, y0: n.y + radius + 6, y1: n.y + radius + 28 };
};
const boxDist = (px, py, b) => Math.hypot(Math.max(b.x0 - px, 0, px - b.x1), Math.max(b.y0 - py, 0, py - b.y1));

const nodes = [...nodeById.values()];
const tips = edges.map(() => null);
const minSep = 0.66;
for (const n of nodes) {
  const incoming = edges.map((e, i) => ({ e, i })).filter(({ e }) => e.target === n.id);
  const items = incoming
    .map(({ e, i }) => {
      const s = nodeById.get(e.source);
      return { i, a: Math.atan2(s.y - n.y, s.x - n.x) };
    })
    .map((o) => ({ ...o, a: o.a < 0 && o.a < -Math.PI / 2 ? o.a + 2 * Math.PI : o.a }))
    .sort((p, q) => p.a - q.a);
  // relax the angles until neighbours are at least minSep apart, keeping their centre
  for (let pass = 0; pass < 50; pass++) {
    for (let k = 1; k < items.length; k++) {
      const over = minSep - (items[k].a - items[k - 1].a);
      if (over > 0) {
        items[k - 1].a -= over / 2;
        items[k].a += over / 2;
      }
    }
  }
  for (const o of items) {
    tips[o.i] = { x: n.x + Math.cos(o.a) * (radius + 2), y: n.y + Math.sin(o.a) * (radius + 2), a: o.a };
  }
}

const curves = [];
edges.forEach((e, i) => {
  const source = nodeById.get(e.source);
  const end = tips[i];
  const ux = end.x - source.x, uy = end.y - source.y;
  const ulen = Math.hypot(ux, uy);
  const start = { x: source.x + (ux / ulen) * radius, y: source.y + (uy / ulen) * radius };
  const nx = -uy / ulen, ny = ux / ulen;
  const mx = (start.x + end.x) / 2, my = (start.y + end.y) / 2;
  const others = nodes.filter((n) => n.id !== e.source && n.id !== e.target);
  const headZones = tips.flatMap((tp, j) => {
    if (j === i) return [];
    const back = nodeById.get(edges[j].source);
    const bx = back.x - tp.x, by = back.y - tp.y, bl = Math.hypot(bx, by);
    return [0, 9, 18].map((d) => ({ x: tp.x + (bx / bl) * d, y: tp.y + (by / bl) * d }));
  });
  let best = null, bestScore = -Infinity;
  for (let k = 0; k <= 40 && best === null; k++) {
    for (const sign of k === 0 ? [1] : [1, -1]) {
      const bow = sign * k * 12;
      const cx = mx + nx * bow * 2, cy = my + ny * bow * 2;
      let room = Infinity;
      for (let s = 0; s <= 80; s++) {
        const u = s / 80;
        const px = (1 - u) ** 2 * start.x + 2 * u * (1 - u) * cx + u * u * end.x;
        const py = (1 - u) ** 2 * start.y + 2 * u * (1 - u) * cy + u * u * end.y;
        if (py < margin.top - 10 || py > height - 10 || px < 10 || px > width - 10) room = -Infinity;
        for (const n of others) {
          room = Math.min(room, Math.hypot(px - n.x, py - n.y) - radius - gap, boxDist(px, py, labelBox(n)) - gap);
        }
        if (u < 0.97) for (const z of headZones) room = Math.min(room, Math.hypot(px - z.x, py - z.y) - 14);
      }
      if (room >= 0) { best = { cx, cy }; break; }
    }
  }
  if (best === null) best = { cx: mx, cy: my };
  curves.push(`M${start.x},${start.y} Q${best.cx},${best.cy} ${end.x},${end.y}`);
});

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

svg
  .append("defs")
  .append("marker")
  .attr("id", "arrowhead")
  .attr("viewBox", "0 0 10 10")
  .attr("refX", 10)
  .attr("refY", 5)
  .attr("markerUnits", "userSpaceOnUse")
  .attr("markerWidth", 16)
  .attr("markerHeight", 16)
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
  .attr("d", (d, i) => curves[i])
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.85)
  .attr("stroke-width", edgeWidth)
  .attr("marker-end", "url(#arrowhead)")
  .attr("pointer-events", "stroke")
  .append("title")
  .text((d) => `${d.source} imports ${d.target}`);

// --- Nodes --------------------------------------------------------------------
const node = svg
  .selectAll("g.node")
  .data([...nodeById.values()])
  .join("g")
  .attr("class", "node")
  .attr("transform", (d) => `translate(${d.x},${d.y})`);

node.append("title").text((d) => `${d.id} (${groups[d.tier]})`);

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
