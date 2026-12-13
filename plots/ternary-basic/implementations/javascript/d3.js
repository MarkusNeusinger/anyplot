// anyplot.ai
// ternary-basic: Basic Ternary Plot
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Updated: 2026-08-05

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 210, right: 110, bottom: 110, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const CLAY = "Clay (%)"; // role: component_a
const SAND = "Sand (%)"; // role: component_b
const SILT = "Silt (%)"; // role: component_c

// Seeded generator (fixed seed, deterministic)
function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}
const rand = lcg(42123);

// Data: soil samples, each triplet sums to 100 (%); replace with your own records
const data = Array.from({ length: 28 }, () => {
  const wClay = 0.02 + rand() * 0.98;
  const wSand = 0.02 + rand() * 0.98;
  const wSilt = 0.02 + rand() * 0.98;
  const total = wClay + wSand + wSilt;
  return {
    [CLAY]: (wClay / total) * 100,
    [SAND]: (wSand / total) * 100,
    [SILT]: (wSilt / total) * 100,
  };
});

// Plot: reads only data and the constants above
// --- Triangle geometry --------------------------------------------------------
// Apex = clay, bottom-left = sand, bottom-right = silt (classic soil-texture layout).
const side = iw;
const triHeight = (side * Math.sqrt(3)) / 2;
const apex = { x: margin.left + side / 2, y: margin.top };
const left = { x: margin.left, y: margin.top + triHeight };
const right = { x: margin.left + side, y: margin.top + triHeight };
const centroid = {
  x: (apex.x + left.x + right.x) / 3,
  y: (apex.y + left.y + right.y) / 3,
};

// Barycentric (a=clay, b=sand, c=silt, each 0-1, a+b+c=1) -> pixel coordinates.
function toXY(a, b, c) {
  return {
    x: a * apex.x + b * left.x + c * right.x,
    y: a * apex.y + b * left.y + c * right.y,
  };
}
function outward(p, dist) {
  const dx = p.x - centroid.x;
  const dy = p.y - centroid.y;
  const len = Math.hypot(dx, dy) || 1;
  return { x: p.x + (dx / len) * dist, y: p.y + (dy / len) * dist };
}

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Grid lines (20% intervals, three families parallel to each edge) --------
const levels = [0.2, 0.4, 0.6, 0.8];
const gridSegments = [];
for (const lv of levels) {
  gridSegments.push([toXY(lv, 1 - lv, 0), toXY(lv, 0, 1 - lv)]); // parallel to base
  gridSegments.push([toXY(1 - lv, lv, 0), toXY(0, lv, 1 - lv)]); // parallel to apex-right
  gridSegments.push([toXY(1 - lv, 0, lv), toXY(0, 1 - lv, lv)]); // parallel to apex-left
}
svg
  .selectAll(".grid-line")
  .data(gridSegments)
  .join("line")
  .attr("class", "grid-line")
  .attr("x1", (d) => d[0].x)
  .attr("y1", (d) => d[0].y)
  .attr("x2", (d) => d[1].x)
  .attr("y2", (d) => d[1].y)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// --- Triangle border ------------------------------------------------------------
svg
  .append("path")
  .attr("d", `M${apex.x},${apex.y} L${left.x},${left.y} L${right.x},${right.y} Z`)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2.5);

// --- Tick marks + labels (one axis per edge, 0-100 by 20%) -------------------
const tickLevels = [0, 0.2, 0.4, 0.6, 0.8, 1];
const ticks = [];
for (const lv of tickLevels) {
  ticks.push(toXY(lv, 1 - lv, 0)); // clay axis, edge apex-left
  ticks.push(toXY(1 - lv, 0, lv)); // silt axis, edge apex-right
  ticks.push(toXY(0, lv, 1 - lv)); // sand axis, edge base
}
for (const p of ticks) {
  const tickEnd = outward(p, 14);
  const labelPos = outward(p, 34);
  svg
    .append("line")
    .attr("x1", p.x)
    .attr("y1", p.y)
    .attr("x2", tickEnd.x)
    .attr("y2", tickEnd.y)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5);
}
// Skip lv=0: each axis's "0" tick lands exactly on the vertex where a
// different axis's "100" tick already sits (e.g. the silt axis's 0 coincides
// with the clay axis's 100 at the apex) - drawing both stacks two labels on
// one pixel. The "100" from the owning axis is kept and is unambiguous.
const tickLabels = [];
for (const lv of tickLevels) {
  if (lv === 0) continue;
  tickLabels.push({ p: outward(toXY(lv, 1 - lv, 0), 34), text: Math.round(lv * 100) });
  tickLabels.push({ p: outward(toXY(1 - lv, 0, lv), 34), text: Math.round(lv * 100) });
  tickLabels.push({ p: outward(toXY(0, lv, 1 - lv), 34), text: Math.round(lv * 100) });
}
svg
  .selectAll(".tick-label")
  .data(tickLabels)
  .join("text")
  .attr("class", "tick-label")
  .attr("x", (d) => d.p.x)
  .attr("y", (d) => d.p.y)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-family", "sans-serif")
  .text((d) => d.text);

// --- Vertex labels --------------------------------------------------------------
// The apex label stays centered (ample horizontal room either side), but the
// left/right vertex labels grow inward from their vertex ("start"/"end"
// anchors) instead of centering past the canvas edge - "Sand (%)" is wide
// enough that a centered anchor pushed its leading "S" off the left border.
const vertexLabels = [
  { p: outward(apex, 78), text: CLAY, anchor: "middle" },
  { p: outward(left, 78), text: SAND, anchor: "start" },
  { p: outward(right, 78), text: SILT, anchor: "end" },
];
svg
  .selectAll(".vertex-label")
  .data(vertexLabels)
  .join("text")
  .attr("class", "vertex-label")
  .attr("x", (d) => d.p.x)
  .attr("y", (d) => d.p.y)
  .attr("text-anchor", (d) => d.anchor)
  .attr("dominant-baseline", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "600")
  .style("font-family", "sans-serif")
  .text((d) => d.text);

// --- Data points --------------------------------------------------------------
const points = data
  .filter((d) => d[CLAY] != null && d[SAND] != null && d[SILT] != null)
  .map((d) => {
    const total = d[CLAY] + d[SAND] + d[SILT];
    return toXY(d[CLAY] / total, d[SAND] / total, d[SILT] / total);
  });
svg
  .selectAll(".sample")
  .data(points)
  .join("circle")
  .attr("class", "sample")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", 10)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.85)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .style("font-family", "sans-serif")
  .text("ternary-basic · javascript · d3 · anyplot.ai");
