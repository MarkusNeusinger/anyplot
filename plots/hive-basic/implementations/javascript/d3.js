// anyplot.ai
// hive-basic: Basic Hive Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group

// Data: software module dependency network, one object per edge. Edges run
// from a higher layer to a lower one, so every edge crosses axes — the hive
// plot convention of never linking two nodes on the same axis.
const data = (() => {
  const layers = {
    core: ["kernel", "scheduler", "memory-mgr", "io-driver", "syscall",
      "bootloader", "filesystem", "network-stack", "process-mgr", "device-mgr"],
    utility: ["logger", "config", "string-utils", "math-utils", "json-parser",
      "compressor", "validator", "cache", "serializer", "metrics"],
    interface: ["rest-api", "grpc-service", "cli", "websocket", "auth-gateway",
      "admin-ui", "webhook", "graphql", "sdk-client", "plugin-api"],
  };
  // Fixed-seed LCG — Math.random() is not reproducible.
  let s = 42;
  const rand = () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
  const randInt = (min, max) => min + Math.floor(rand() * (max - min + 1));
  const sample = (arr, n) => {
    const pool = [...arr];
    const picked = [];
    for (let i = 0; i < n && pool.length > 0; i++) {
      picked.push(pool.splice(Math.floor(rand() * pool.length), 1)[0]);
    }
    return picked;
  };
  const withGroup = (group) => layers[group].map((name) => ({ name, group }));
  const rows = [];
  const link = (from, to) =>
    rows.push({
      [SOURCE]: from.name,
      [TARGET]: to.name,
      [SOURCE_GROUP]: from.group,
      [TARGET_GROUP]: to.group,
    });
  for (const from of withGroup("utility")) {
    for (const to of sample(withGroup("core"), randInt(1, 3))) link(from, to);
  }
  for (const from of withGroup("interface")) {
    const pool = [...withGroup("core"), ...withGroup("utility")];
    for (const to of sample(pool, randInt(2, 4))) link(from, to);
  }
  return rows;
})();

// Plot: nodes, degrees and axes are all derived from the edge records
// Edges within one group are no curves and no degrees; they are only counted.
const edges = data.filter((d) => d[SOURCE_GROUP] !== d[TARGET_GROUP]);
const withinGroup = data.length - edges.length;
const nodeGroup = new Map();
const degree = new Map();
for (const d of data) {
  nodeGroup.set(d[SOURCE], d[SOURCE_GROUP]);
  nodeGroup.set(d[TARGET], d[TARGET_GROUP]);
  degree.set(d[SOURCE], 0);
  degree.set(d[TARGET], 0);
}
for (const d of edges) {
  degree.set(d[SOURCE], degree.get(d[SOURCE]) + 1);
  degree.set(d[TARGET], degree.get(d[TARGET]) + 1);
}
const nodes = [...nodeGroup].map(([id, group]) => ({ id, group }));

// Axes ordered by how often their nodes are depended on (foundation layer first)
const incoming = d3.rollup(edges, (v) => v.length, (d) => d[TARGET_GROUP]);
const groups = [...new Set(nodes.map((n) => n.group))].sort(
  (a, b) => (incoming.get(b) || 0) - (incoming.get(a) || 0) || d3.ascending(a, b)
);

// Geometry: the first axis points up, the others follow clockwise; the center
// sits a little below the middle because the single upward axis is the longest
// stretch above it.
const cx = width / 2;
const cy = height * 0.63;
const innerR = width * 0.046;
const outerR = width * 0.483;

// Two groups keep the three-axis spacing of 120 degrees.
const axisStep = (2 * Math.PI) / Math.max(3, groups.length);
const axisAngle = (i) => -Math.PI / 2 + i * axisStep;
const axisColor = d3.scaleOrdinal().domain(groups).range(t.palette);
const radiusScale = d3.scaleSqrt().domain(d3.extent(degree.values())).range([6, 13]);

// Distance from the center is the node's degree rank on its axis
const nodePos = new Map();
groups.forEach((group, i) => {
  const angle = axisAngle(i);
  const axisNodes = nodes
    .filter((n) => n.group === group)
    .sort((a, b) => degree.get(a.id) - degree.get(b.id) || d3.ascending(a.id, b.id));
  const place = d3.scaleLinear().domain([0, Math.max(1, axisNodes.length - 1)]).range([innerR, outerR]);
  axisNodes.forEach((n, rank) => {
    const r = place(rank);
    nodePos.set(n.id, {
      x: cx + r * Math.cos(angle),
      y: cy + r * Math.sin(angle),
      r,
      angle,
      color: axisColor(group),
    });
  });
});

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Edges: quadratic curves bowing toward the center (hive-plot bundling)
svg
  .append("g")
  .attr("fill", "none")
  .selectAll("path")
  .data(edges)
  .join("path")
  .attr("d", (d) => {
    const s = nodePos.get(d[SOURCE]);
    const e = nodePos.get(d[TARGET]);
    const ux = Math.cos(s.angle) + Math.cos(e.angle);
    const uy = Math.sin(s.angle) + Math.sin(e.angle);
    const len = Math.hypot(ux, uy) || 1;
    const controlR = ((s.r + e.r) / 2) * 0.25;
    return `M${s.x},${s.y} Q${cx + (ux / len) * controlR},${cy + (uy / len) * controlR} ${e.x},${e.y}`;
  })
  .attr("stroke", (d) => nodePos.get(d[SOURCE]).color)
  .attr("stroke-width", 1.6)
  .attr("stroke-opacity", 0.65)
  .append("title")
  .text((d) => `${d[SOURCE]} (${d[SOURCE_GROUP]}) → ${d[TARGET]} (${d[TARGET_GROUP]})`);

// Axes and their labels
const axisLayer = svg.append("g");
groups.forEach((group, i) => {
  const angle = axisAngle(i);
  axisLayer
    .append("line")
    .attr("x1", cx + innerR * Math.cos(angle)).attr("y1", cy + innerR * Math.sin(angle))
    .attr("x2", cx + outerR * Math.cos(angle)).attr("y2", cy + outerR * Math.sin(angle))
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5);
  axisLayer
    .append("text")
    .attr("x", cx + (outerR + 34) * Math.cos(angle))
    .attr("y", cy + (outerR + 34) * Math.sin(angle))
    .attr("text-anchor", "middle")
    .attr("dominant-baseline", "middle")
    .attr("fill", axisColor(group))
    .style("font-size", "18px")
    .style("font-weight", "600")
    .text(group);
});

// Nodes
svg
  .append("g")
  .selectAll("circle")
  .data(nodes)
  .join("circle")
  .attr("cx", (n) => nodePos.get(n.id).x)
  .attr("cy", (n) => nodePos.get(n.id).y)
  .attr("r", (n) => radiusScale(degree.get(n.id)))
  .attr("fill", (n) => nodePos.get(n.id).color)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((n) => `${n.id} (${n.group}): degree ${degree.get(n.id)}`);

// Title and caption
svg
  .append("text")
  .attr("x", width / 2).attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("hive-basic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2).attr("y", 88)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Software module dependency network — distance from center: rank by degree, highest outermost; node size: degree");

if (withinGroup > 0) {
  svg
    .append("text")
    .attr("x", width / 2).attr("y", 112)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(`${withinGroup} edges within one group are not drawn`);
}
