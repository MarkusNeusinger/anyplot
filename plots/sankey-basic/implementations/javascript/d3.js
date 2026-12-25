// anyplot.ai
// sankey-basic: Basic Sankey Diagram
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

// NOTE: the pinned bundle exposes only core d3 (d3-selection, d3-scale,
// d3-shape, d3-array, ...) — the `d3-sankey` layout plugin is not part of it.
// The node/link layout below (columns, value-proportional stacking, link
// centreline routing) is a small hand-rolled Sankey layout using only core d3.

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 200, bottom: 60, left: 200 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const SOURCE = "Source";  // role: source
const TARGET = "Target";  // role: target
const VALUE = "Energy (TWh)";  // role: value

// Data: national energy flow, source -> carrier -> end use, one row per flow
const data = [
  { [SOURCE]: "Coal", [TARGET]: "Electricity", [VALUE]: 40 },
  { [SOURCE]: "Coal", [TARGET]: "Direct Heat", [VALUE]: 10 },
  { [SOURCE]: "Gas", [TARGET]: "Electricity", [VALUE]: 25 },
  { [SOURCE]: "Gas", [TARGET]: "Direct Heat", [VALUE]: 35 },
  { [SOURCE]: "Nuclear", [TARGET]: "Electricity", [VALUE]: 30 },
  { [SOURCE]: "Wind", [TARGET]: "Electricity", [VALUE]: 20 },
  { [SOURCE]: "Solar", [TARGET]: "Electricity", [VALUE]: 15 },
  { [SOURCE]: "Electricity", [TARGET]: "Residential", [VALUE]: 45 },
  { [SOURCE]: "Electricity", [TARGET]: "Commercial", [VALUE]: 35 },
  { [SOURCE]: "Electricity", [TARGET]: "Industrial", [VALUE]: 30 },
  { [SOURCE]: "Electricity", [TARGET]: "Transport", [VALUE]: 20 },
  { [SOURCE]: "Direct Heat", [TARGET]: "Residential", [VALUE]: 25 },
  { [SOURCE]: "Direct Heat", [TARGET]: "Industrial", [VALUE]: 20 },
];

// Plot: reads only data and the constants above
// --- Build node/link graph: nodes are the distinct names in the rows; a
// node's column is the longest path from a pure source, so flows run left to
// right whatever the table holds. ------------------------------------------
const rows = data.filter((d) => d[VALUE] != null && d[SOURCE] !== d[TARGET]);
const nodeById = new Map();
for (const id of new Set(rows.flatMap((d) => [d[SOURCE], d[TARGET]]))) {
  nodeById.set(id, { id, column: 0, sourceLinks: [], targetLinks: [] });
}

const links = rows.map((d) => {
  const link = { source: nodeById.get(d[SOURCE]), target: nodeById.get(d[TARGET]), value: d[VALUE] };
  link.source.sourceLinks.push(link);
  link.target.targetLinks.push(link);
  return link;
});
for (let pass = 0; pass < nodeById.size; pass++) {
  for (const l of links) l.target.column = Math.max(l.target.column, l.source.column + 1);
}
const numColumns = 1 + d3.max(nodeById.values(), (n) => n.column);
// Palette order: by column, then by order of appearance in the table.
const nodes = d3.sort(Array.from(nodeById.values()), (a, b) => a.column - b.column);

for (const n of nodes) {
  const out = d3.sum(n.sourceLinks, (l) => l.value);
  const inn = d3.sum(n.targetLinks, (l) => l.value);
  n.value = Math.max(out, inn);
}

// --- Column x-extents ---------------------------------------------------------
const nodeWidth = 22;
const columnStep = numColumns > 1 ? (iw - nodeWidth) / (numColumns - 1) : 0;
for (const n of nodes) {
  n.x0 = margin.left + n.column * columnStep;
  n.x1 = n.x0 + nodeWidth;
}

// --- Crossing reduction: reorder nodes within each column by the value-
// weighted average rank of the nodes they connect to in the adjacent column
// (barycenter heuristic), sweeping forward then backward until it converges.
// This is a lightweight, d3-sankey-free stand-in for the iterative relaxation
// idiomatic Sankey layouts use, and it only reorders nodes within a column --
// it never touches the `nodes` array that drives palette-index assignment.
const columns = d3.groups(nodes, (d) => d.column).sort((a, b) => a[0] - b[0]);
for (const [, colNodes] of columns) colNodes.forEach((n, i) => (n.rank = i));

const barycenter = (n, links, neighborOf) => {
  const weight = d3.sum(links, (l) => l.value);
  return weight > 0 ? d3.sum(links, (l) => neighborOf(l).rank * l.value) / weight : n.rank;
};

for (let sweep = 0; sweep < 4; sweep++) {
  const forward = sweep % 2 === 0;
  const order = forward ? d3.range(1, numColumns) : d3.range(numColumns - 2, -1, -1);
  for (const c of order) {
    const [, colNodes] = columns[c];
    const links = forward ? "targetLinks" : "sourceLinks";
    const neighborOf = forward ? (l) => l.source : (l) => l.target;
    colNodes
      .map((n) => ({ n, key: barycenter(n, n[links], neighborOf) }))
      .sort((a, b) => a.key - b.key)
      .forEach(({ n }, i) => {
        colNodes[i] = n;
        n.rank = i;
      });
  }
}

// --- Vertical (value-proportional) layout ------------------------------------
// Interior (non-first/last) columns label above each node, which needs ~41px
// of clearance to the sibling node stacked above it -- outer columns label
// beside the node at its own mid-height instead, so they don't need extra
// room. Give interior columns a taller gap so a stacked sibling's rect never
// sits under another node's label (independent of which node the
// crossing-reduction pass above happens to rank first).
const outerPadding = 26;
const innerPadding = 50;
const paddingFor = (c) => (c === 0 || c === numColumns - 1 ? outerPadding : innerPadding);
const maxPadding = d3.max(columns, ([c, ns]) => (ns.length - 1) * paddingFor(c));
const maxColumnValue = d3.max(columns, ([, ns]) => d3.sum(ns, (n) => n.value));
const ky = (ih - maxPadding) / maxColumnValue;

for (const [c, colNodes] of columns) {
  for (const n of colNodes) n.h = n.value * ky;
  const pad = paddingFor(c);
  const total = d3.sum(colNodes, (n) => n.h) + (colNodes.length - 1) * pad;
  let cursor = margin.top + (ih - total) / 2;
  for (const n of colNodes) {
    n.y0 = cursor;
    n.y1 = cursor + n.h;
    cursor = n.y1 + pad;
  }
}

// Stack each node's source/target links along its height in the order of the
// bars at their other end (top to bottom), so links that run to or from
// neighbouring bars stay neighbours and only unavoidable crossings remain.
// Record the vertical centre of each link's allocated segment.
for (const n of nodes) {
  n.sourceLinks.sort((a, b) => a.target.y0 - b.target.y0);
  n.targetLinks.sort((a, b) => a.source.y0 - b.source.y0);
}
for (const n of nodes) {
  let sy = n.y0;
  for (const l of n.sourceLinks) {
    const h = l.value * ky;
    l.sy = sy + h / 2;
    l.width = Math.max(1.25, h);
    sy += h;
  }
  let ty = n.y0;
  for (const l of n.targetLinks) {
    const h = l.value * ky;
    l.ty = ty + h / 2;
    ty += h;
  }
}

// --- Color: source and carrier nodes each get a distinct Imprint hue (links
// inherit their immediate source node's color); the first encountered node
// (a true source, "Coal") is #009E73 — the mandated first categorical series.
// End-use nodes (the last column) each aggregate multiple unrelated flows, so
// they get the theme-adaptive "muted" semantic anchor instead of continuing
// the palette cycle, which would otherwise recycle hues onto categories that
// have no relationship to the source node that first used that color. ------
const isLight = window.ANYPLOT_THEME === "light";
const muted = isLight ? "#6B6A63" : "#A8A79F";
const colorOf = new Map();
let paletteIdx = 0;
for (const n of nodes) {
  if (n.column === numColumns - 1) {
    colorOf.set(n.id, muted);
  } else {
    colorOf.set(n.id, t.palette[paletteIdx % t.palette.length]);
    paletteIdx++;
  }
}

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Links ----------------------------------------------------------------
const linkPath = d3
  .linkHorizontal()
  .x((d) => d.x)
  .y((d) => d.y);

svg
  .append("g")
  .attr("fill", "none")
  .selectAll("path")
  .data(links)
  .join("path")
  .attr("d", (l) =>
    linkPath({
      source: { x: l.source.x1, y: l.sy },
      target: { x: l.target.x0, y: l.ty },
    })
  )
  .attr("stroke", (l) => colorOf.get(l.source.id))
  .attr("stroke-width", (l) => l.width)
  .attr("stroke-opacity", 0.42)
  .attr("class", "flow-link");

// --- Hover text: a tooltip that exists only while the pointer is over a link
// or a bar (hidden otherwise, so a still render shows nothing). -------------
const unit = VALUE.match(/\(([^)]+)\)/)?.[1] ?? "";
const container = d3.select("#container").style("position", "relative");
const tip = container
  .append("div")
  .style("position", "absolute")
  .style("display", "none")
  .style("pointer-events", "none")
  .style("padding", "8px 12px")
  .style("border-radius", "6px")
  .style("border", `1px solid ${t.grid}`)
  .style("background", t.elevatedBg)
  .style("color", t.ink)
  .style("font-size", "16px")
  .style("white-space", "nowrap")
  .style("z-index", "10");
const showTip = (event, text) => {
  const [px, py] = d3.pointer(event, container.node());
  tip
    .style("display", "block")
    .text(text)
    .style("left", `${Math.min(px + 14, width - 330)}px`)
    .style("top", `${Math.max(py - 40, 4)}px`);
};
const hideTip = () => tip.style("display", "none");
const flowText = (l) => `${l.source.id} → ${l.target.id}: ${l.value} ${unit}`;
svg
  .selectAll(".flow-link")
  .on("mousemove", (event, l) => showTip(event, flowText(l)))
  .on("mouseleave", hideTip);

// --- Nodes ----------------------------------------------------------------
const nodeG = svg.append("g").selectAll("g").data(nodes).join("g");

nodeG
  .append("rect")
  .attr("x", (n) => n.x0)
  .attr("y", (n) => n.y0)
  .attr("width", (n) => n.x1 - n.x0)
  .attr("height", (n) => Math.max(1, n.y1 - n.y0))
  .attr("rx", 3)
  .attr("fill", (n) => colorOf.get(n.id))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .on("mousemove", (event, n) => showTip(event, `${n.id}: ${n.value} ${unit} total`))
  .on("mouseleave", hideTip);

// --- Node labels: side columns get flush left/right labels outside the
// diagram body; the middle column (fed from both sides) labels above. ---------
const fmt = d3.format(",");
nodeG.each(function (n) {
  const g = d3.select(this);
  const isFirst = n.column === 0;
  const isLast = n.column === numColumns - 1;
  const midY = (n.y0 + n.y1) / 2;

  let anchor, tx, ty1, ty2;
  if (isFirst) {
    anchor = "end";
    tx = n.x0 - 12;
    ty1 = midY - 5;
    ty2 = midY + 15;
  } else if (isLast) {
    anchor = "start";
    tx = n.x1 + 12;
    ty1 = midY - 5;
    ty2 = midY + 15;
  } else {
    anchor = "middle";
    tx = (n.x0 + n.x1) / 2;
    ty1 = n.y0 - 28;
    ty2 = n.y0 - 10;
  }

  // A page-bg halo keeps labels legible where a link ribbon's curve happens
  // to sweep behind them (e.g. the middle carrier column, whose incoming
  // ribbons fan out across the full source-column height).
  g.append("text")
    .attr("x", tx)
    .attr("y", ty1)
    .attr("text-anchor", anchor)
    .attr("fill", t.ink)
    .attr("paint-order", "stroke")
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 5)
    .attr("stroke-linejoin", "round")
    .style("font-size", "17px")
    .style("font-weight", "600")
    .text(n.id);

  g.append("text")
    .attr("x", tx)
    .attr("y", ty2)
    .attr("text-anchor", anchor)
    .attr("fill", t.inkSoft)
    .attr("paint-order", "stroke")
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 5)
    .attr("stroke-linejoin", "round")
    .style("font-size", "14px")
    .style("font-weight", "600")
    .text(`${fmt(n.value)} ${VALUE.match(/\(([^)]+)\)/)?.[1] ?? ""}`.trim());
});

// --- Title + subtitle -----------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "28px")
  .style("font-weight", "700")
  .text("National Energy Flow · sankey-basic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 84)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text("Generation sources route through carriers to residential, commercial, industrial, and transport demand (TWh)");
