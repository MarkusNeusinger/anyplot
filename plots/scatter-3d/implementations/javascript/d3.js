// anyplot.ai
// scatter-3d: 3D Scatter Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SEGMENT = "Segment"; // role: color
const RECENCY = "Recency (days)"; // role: x
const FREQUENCY = "Frequency (orders/yr)"; // role: y
const MONETARY = "Monetary ($ avg order)"; // role: z

// Data: customer segments across three RFM behavioral dimensions
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}
const random = mulberry32(42);
function gaussian() {
  const u1 = Math.max(random(), 1e-9);
  const u2 = random();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

const segments = [
  { name: "Champions", n: 60, recency: [12, 4], frequency: [20, 3], monetary: [190, 25] },
  { name: "At Risk", n: 60, recency: [150, 22], frequency: [4, 1.4], monetary: [85, 15] },
  { name: "New Customers", n: 60, recency: [32, 9], frequency: [3, 1], monetary: [55, 12] },
];

const data = segments.flatMap((seg) =>
  Array.from({ length: seg.n }, () => ({
    [SEGMENT]: seg.name,
    [RECENCY]: Math.max(1, seg.recency[0] + gaussian() * seg.recency[1]),
    [FREQUENCY]: Math.max(0.5, seg.frequency[0] + gaussian() * seg.frequency[1]),
    [MONETARY]: Math.max(10, seg.monetary[0] + gaussian() * seg.monetary[1]),
  })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => [RECENCY, FREQUENCY, MONETARY].every((c) => d[c] != null));
const groups = Array.from(new Set(rows.map((d) => d[SEGMENT])));

// Normalize each axis into a [-1, 1] cube for the 3D projection
const normX = d3.scaleLinear().domain(d3.extent(rows, (d) => d[RECENCY])).range([-1, 1]);
const normY = d3.scaleLinear().domain(d3.extent(rows, (d) => d[FREQUENCY])).range([-1, 1]);
const normZ = d3.scaleLinear().domain(d3.extent(rows, (d) => d[MONETARY])).range([-1, 1]);

// --- Axonometric projection: fixed camera angle, no interactive rotation ---
// (D3 has no native 3D scene graph — this rotates the normalized cube with a
// standard yaw/pitch rotation matrix and keeps the post-rotation z as a depth
// value for painter's-algorithm ordering and near/far size + opacity cueing.)
const yaw = (-32 * Math.PI) / 180;
const pitch = (18 * Math.PI) / 180;

function project(x, y, z) {
  const x1 = x * Math.cos(yaw) + z * Math.sin(yaw);
  const z1 = -x * Math.sin(yaw) + z * Math.cos(yaw);
  const y2 = y * Math.cos(pitch) - z1 * Math.sin(pitch);
  const z2 = y * Math.sin(pitch) + z1 * Math.cos(pitch);
  return { sx: x1, sy: y2, depth: z2 };
}

// Frame the view from the 8 cube corners so the projection is data-independent.
const corners = [];
for (const cx of [-1, 1]) for (const cy of [-1, 1]) for (const cz of [-1, 1]) corners.push(project(cx, cy, cz));

const margin = { top: 100, right: 180, bottom: 80, left: 130 };
const screenX = d3.scaleLinear().domain(d3.extent(corners, (c) => c.sx)).range([margin.left, width - margin.right]);
const screenY = d3.scaleLinear().domain(d3.extent(corners, (c) => c.sy)).range([height - margin.bottom, margin.top]);

const projected = rows.map((d) => ({ ...d, ...project(normX(d[RECENCY]), normY(d[FREQUENCY]), normZ(d[MONETARY])) }));
const depthExtent = d3.extent(projected, (d) => d.depth);
const radiusScale = d3.scaleLinear().domain(depthExtent).range([6, 11]);
const opacityScale = d3.scaleLinear().domain(depthExtent).range([0.55, 0.92]);
// Push the "Champions" segment forward as the focal cluster by keeping it at
// full size/opacity while slightly de-emphasizing the two background segments.
const emphasis = (group) => (group === groups[0] ? 1 : 0.82);

const color = d3.scaleOrdinal().domain(groups).range(t.palette);

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- 3D axes: three edges from the cube's front-bottom-left corner ---------
const axes = [
  { label: RECENCY, from: [-1, -1, -1], to: [1, -1, -1], scale: normX, format: d3.format(".0f") },
  { label: FREQUENCY, from: [-1, -1, -1], to: [-1, 1, -1], scale: normY, format: d3.format(".0f") },
  { label: MONETARY, from: [-1, -1, -1], to: [-1, -1, 1], scale: normZ, format: (v) => `$${d3.format(".0f")(v)}` },
];

// The three axes share one corner; offset tick labels and axis titles
// perpendicular to each axis line, pointing away from that shared tripod
// center, so labels never crowd the axis line or a neighboring title.
const axisEndsPx = axes.map((axis) => {
  const p0 = project(...axis.from);
  const p1 = project(...axis.to);
  return { x0: screenX(p0.sx), y0: screenY(p0.sy), x1: screenX(p1.sx), y1: screenY(p1.sy) };
});
const tripodCenter = {
  x: d3.mean([axisEndsPx[0].x0, ...axisEndsPx.map((e) => e.x1)]),
  y: d3.mean([axisEndsPx[0].y0, ...axisEndsPx.map((e) => e.y1)]),
};

// Back-box edges: the cube's other nine edges, drawn faint as a depth cue.
const boxGroup = svg.append("g");
const cubeCorners = [];
for (const cx of [-1, 1]) for (const cy of [-1, 1]) for (const cz of [-1, 1]) cubeCorners.push([cx, cy, cz]);
const axisEdgeKeys = new Set(axes.map((a) => a.from.join() + "|" + a.to.join()));
cubeCorners.forEach((c0, i) => {
  cubeCorners.forEach((c1, j) => {
    if (j <= i || c0.filter((v, k) => v !== c1[k]).length !== 1) return;
    if (axisEdgeKeys.has(c0.join() + "|" + c1.join()) || axisEdgeKeys.has(c1.join() + "|" + c0.join())) return;
    const p0 = project(...c0);
    const p1 = project(...c1);
    boxGroup
      .append("line")
      .attr("x1", screenX(p0.sx))
      .attr("y1", screenY(p0.sy))
      .attr("x2", screenX(p1.sx))
      .attr("y2", screenY(p1.sy))
      .attr("stroke", t.grid)
      .attr("stroke-width", 1)
      .attr("stroke-dasharray", "4 4");
  });
});

const axisGroup = svg.append("g");
// Tick labels live in their own group, raised above the points after they are drawn.
const tickGroup = svg.append("g");
axes.forEach((axis, i) => {
  const { x0, y0, x1, y1 } = axisEndsPx[i];
  const dx = x1 - x0;
  const dy = y1 - y0;
  const len = Math.hypot(dx, dy) || 1;
  const dir = { x: dx / len, y: dy / len };
  let perp = { x: -dir.y, y: dir.x };
  const mid = { x: (x0 + x1) / 2, y: (y0 + y1) / 2 };
  if (perp.x * (mid.x - tripodCenter.x) + perp.y * (mid.y - tripodCenter.y) < 0) {
    perp = { x: -perp.x, y: -perp.y };
  }
  const anchorFor = (vx) => (vx > 0.35 ? "start" : vx < -0.35 ? "end" : "middle");

  axisGroup
    .append("line")
    .attr("x1", x0)
    .attr("y1", y0)
    .attr("x2", x1)
    .attr("y2", y1)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.2);

  axis.scale.ticks(4).forEach((value) => {
    const tPos = axis.scale(value);
    const point = axis.from.map((v, idx) => (axis.to[idx] !== v ? tPos : v));
    const pr = project(...point);
    const px = screenX(pr.sx);
    const py = screenY(pr.sy);
    axisGroup
      .append("circle")
      .attr("cx", px)
      .attr("cy", py)
      .attr("r", 2)
      .attr("fill", t.grid);
    const lx = px + perp.x * 16;
    const ly = py + perp.y * 16;
    tickGroup
      .append("text")
      .attr("x", lx)
      .attr("y", ly)
      .attr("dy", "0.32em")
      .attr("text-anchor", anchorFor(perp.x))
      .attr("fill", t.inkSoft)
      .style("font-size", "15px")
      .attr("stroke", t.pageBg)
      .attr("stroke-width", 4)
      .attr("paint-order", "stroke")
      .text(axis.format(value));
  });

  // Titles stay "middle"-anchored (long strings would overflow the canvas
  // edge under a directional anchor near the tripod's outer corners) and are
  // only nudged perpendicular to the axis, clear of the last tick label.
  // A steep axis gets its title beyond its end, along the axis, so the line never crosses it.
  const steep = Math.abs(dir.y) > Math.abs(dir.x);
  const tx = steep ? x1 + dir.x * 30 : Math.min(width - 120, Math.max(120, x1 + perp.x * 24));
  const ty = steep ? y1 + dir.y * 30 : y1 + perp.y * 24;
  axisGroup
    .append("text")
    .attr("x", tx)
    .attr("y", ty)
    .attr("dy", "0.32em")
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "18px")
    .style("font-weight", "600")
    .text(axis.label);
});

// --- Scatter points, painter's algorithm (far to near) ----------------------
svg
  .append("g")
  .selectAll("circle.point")
  .data([...projected].sort((a, b) => a.depth - b.depth))
  .join("circle")
  .attr("class", "point")
  .attr("cx", (d) => screenX(d.sx))
  .attr("cy", (d) => screenY(d.sy))
  .attr("r", (d) => radiusScale(d.depth) * emphasis(d[SEGMENT]))
  .attr("fill", (d) => color(d[SEGMENT]))
  .attr("fill-opacity", (d) => opacityScale(d.depth) * emphasis(d[SEGMENT]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.75);
tickGroup.raise();

// --- Legend -------------------------------------------------------------------
// Placed inside the plot's own empty upper-mid-right region (above the "At
// Risk" cluster, beside "Champions") rather than the far outer margin, so it
// reads as part of the composition instead of an isolated corner element.
const innerWidth = width - margin.left - margin.right;
const legendX = margin.left + innerWidth * 0.6;
const legendY = margin.top + 6;
const legend = svg.append("g").attr("transform", `translate(${legendX}, ${legendY})`);
legend
  .append("rect")
  .attr("x", -16)
  .attr("y", -22)
  .attr("width", 176)
  .attr("height", groups.length * 34 + 16)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);
groups.forEach((group, i) => {
  const row = legend.append("g").attr("transform", `translate(0, ${i * 34})`);
  row.append("circle").attr("r", 8).attr("cx", 8).attr("cy", 0).attr("fill", color(group));
  row.append("text").attr("x", 24).attr("y", 5).attr("fill", t.ink).style("font-size", "15px").text(group);
});

// --- Title --------------------------------------------------------------------
const titleText = "Customer Segments in 3D Feature Space · scatter-3d · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / titleText.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(titleText);
