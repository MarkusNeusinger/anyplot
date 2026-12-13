// anyplot.ai
// network-basic: Basic Network Graph
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 70, bottom: 60, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your edge list's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group

// Data: replace this block with your own edge list, one object per edge
const data = [
  { [SOURCE]: "Ava", [TARGET]: "Liam", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "College Friends" },
  { [SOURCE]: "Ava", [TARGET]: "Maya", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "College Friends" },
  { [SOURCE]: "Liam", [TARGET]: "Noah", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "College Friends" },
  { [SOURCE]: "Maya", [TARGET]: "Noah", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "College Friends" },
  { [SOURCE]: "Maya", [TARGET]: "Zoe", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "College Friends" },
  { [SOURCE]: "Noah", [TARGET]: "Kai", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "College Friends" },
  { [SOURCE]: "Zoe", [TARGET]: "Kai", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "College Friends" },
  { [SOURCE]: "Ava", [TARGET]: "Zoe", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "College Friends" },
  { [SOURCE]: "Mia", [TARGET]: "Leo", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Mia", [TARGET]: "Ivy", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Leo", [TARGET]: "Finn", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Ivy", [TARGET]: "Finn", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Ivy", [TARGET]: "Luna", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Finn", [TARGET]: "Owen", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Luna", [TARGET]: "Owen", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Mia", [TARGET]: "Luna", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Emma", [TARGET]: "Jack", [SOURCE_GROUP]: "Neighbors", [TARGET_GROUP]: "Neighbors" },
  { [SOURCE]: "Emma", [TARGET]: "Nora", [SOURCE_GROUP]: "Neighbors", [TARGET_GROUP]: "Neighbors" },
  { [SOURCE]: "Jack", [TARGET]: "Theo", [SOURCE_GROUP]: "Neighbors", [TARGET_GROUP]: "Neighbors" },
  { [SOURCE]: "Nora", [TARGET]: "Theo", [SOURCE_GROUP]: "Neighbors", [TARGET_GROUP]: "Neighbors" },
  { [SOURCE]: "Nora", [TARGET]: "Lily", [SOURCE_GROUP]: "Neighbors", [TARGET_GROUP]: "Neighbors" },
  { [SOURCE]: "Theo", [TARGET]: "Emma", [SOURCE_GROUP]: "Neighbors", [TARGET_GROUP]: "Neighbors" },
  { [SOURCE]: "Ella", [TARGET]: "Sam", [SOURCE_GROUP]: "Running Club", [TARGET_GROUP]: "Running Club" },
  { [SOURCE]: "Ella", [TARGET]: "Ruby", [SOURCE_GROUP]: "Running Club", [TARGET_GROUP]: "Running Club" },
  { [SOURCE]: "Sam", [TARGET]: "Max", [SOURCE_GROUP]: "Running Club", [TARGET_GROUP]: "Running Club" },
  { [SOURCE]: "Ruby", [TARGET]: "Max", [SOURCE_GROUP]: "Running Club", [TARGET_GROUP]: "Running Club" },
  { [SOURCE]: "Ruby", [TARGET]: "Iris", [SOURCE_GROUP]: "Running Club", [TARGET_GROUP]: "Running Club" },
  { [SOURCE]: "Max", [TARGET]: "Ella", [SOURCE_GROUP]: "Running Club", [TARGET_GROUP]: "Running Club" },
  { [SOURCE]: "Kai", [TARGET]: "Mia", [SOURCE_GROUP]: "College Friends", [TARGET_GROUP]: "Coworkers" },
  { [SOURCE]: "Owen", [TARGET]: "Emma", [SOURCE_GROUP]: "Coworkers", [TARGET_GROUP]: "Neighbors" },
  { [SOURCE]: "Lily", [TARGET]: "Ella", [SOURCE_GROUP]: "Neighbors", [TARGET_GROUP]: "Running Club" },
  { [SOURCE]: "Iris", [TARGET]: "Ava", [SOURCE_GROUP]: "Running Club", [TARGET_GROUP]: "College Friends" },
];

// Plot: reads only data and the constants above
// --- Nodes and groups derived from the edge list ---------------------------
const edges = data.filter((d) => d[SOURCE] != null && d[TARGET] != null);
const groups = [
  ...new Set(edges.flatMap((d) => [d[SOURCE_GROUP], d[TARGET_GROUP]]).filter((v) => v != null)),
];
const groupIndex = new Map(groups.map((name, i) => [name, i]));
const nodeById = new Map();
for (const d of edges) {
  for (const [id, grp] of [
    [d[SOURCE], d[SOURCE_GROUP]],
    [d[TARGET], d[TARGET_GROUP]],
  ]) {
    if (!nodeById.has(id)) nodeById.set(id, { id, group: null });
    if (grp != null) nodeById.get(id).group = groupIndex.get(grp);
  }
}
const nodes = [...nodeById.values()];
const links = edges.map((d) => ({ source: d[SOURCE], target: d[TARGET] }));

// --- Degree -> node radius (encodes number of connections) -----------------
const degree = new Map(nodes.map((d) => [d.id, 0]));
for (const l of links) {
  degree.set(l.source, degree.get(l.source) + 1);
  degree.set(l.target, degree.get(l.target) + 1);
}
const radiusScale = d3
  .scaleLinear()
  .domain([d3.min(degree.values()), Math.max(d3.max(degree.values()), d3.min(degree.values()) + 1)])
  .range([16, 32]);
for (const d of nodes) d.radius = radiusScale(degree.get(d.id));

// --- Layout: force simulation, ticked to convergence (no animation) --------
// Each group gets a weak anchor on a ring around the canvas centre (four groups
// land toward the four corners) so the groups spread over the square, while the
// link and charge forces decide the positions: linked nodes stay close, and the
// links between groups are longer and weaker than the links inside a group.
const nGroups = Math.max(groups.length, 1);
const groupAnchor = d3.range(nGroups).map((i) => {
  const angle = -(3 * Math.PI) / 4 + (2 * Math.PI * i) / nGroups;
  return {
    x: iw / 2 + iw * 0.3 * Math.cos(angle),
    y: ih / 2 + ih * 0.3 * Math.sin(angle),
  };
});
for (const d of nodes) if (d.group == null) d.group = 0;
const groupById = new Map(nodes.map((d) => [d.id, d.group]));
const sameGroup = (d) => {
  const s = typeof d.source === "object" ? d.source.group : groupById.get(d.source);
  const target = typeof d.target === "object" ? d.target.group : groupById.get(d.target);
  return s === target;
};
const simulation = d3
  .forceSimulation(nodes)
  .force(
    "link",
    d3
      .forceLink(links)
      .id((d) => d.id)
      .distance((d) => (sameGroup(d) ? 100 : 220))
      .strength((d) => (sameGroup(d) ? 0.6 : 0.35)),
  )
  .force("charge", d3.forceManyBody().strength(-300))
  .force("x", d3.forceX((d) => groupAnchor[d.group].x).strength(0.03))
  .force("y", d3.forceY((d) => groupAnchor[d.group].y).strength(0.03))
  .force("center", d3.forceCenter(iw / 2, ih / 2))
  .force("collide", d3.forceCollide((d) => d.radius + 16))
  .stop();
for (let i = 0; i < 400; i++) simulation.tick();

const labelPad = 50; // room for the node label drawn beneath each circle
for (const d of nodes) {
  d.x = Math.max(d.radius, Math.min(iw - d.radius, d.x));
  d.y = Math.max(d.radius, Math.min(ih - d.radius - labelPad, d.y));
}

// --- Color: one hue per group, in canonical Imprint order -------------------
const color = d3.scaleOrdinal().domain(d3.range(groups.length)).range(t.palette);

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Edges (drawn first, beneath nodes) --------------------------------------
// forceLink().id() resolves link.source/target from ids into node object
// references once the simulation runs, so they carry .x/.y directly here.
g.selectAll("line")
  .data(links)
  .join("line")
  .attr("x1", (d) => d.source.x)
  .attr("y1", (d) => d.source.y)
  .attr("x2", (d) => d.target.x)
  .attr("y2", (d) => d.target.y)
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.35)
  .attr("stroke-width", 1.75);

// --- Nodes --------------------------------------------------------------------
g.selectAll("circle")
  .data(nodes)
  .join("circle")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", (d) => d.radius)
  .attr("fill", (d) => color(d.group))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// --- Labels ---------------------------------------------------------------
g.selectAll("text.node-label")
  .data(nodes)
  .join("text")
  .attr("class", "node-label")
  .attr("x", (d) => d.x)
  .attr("y", (d) => d.y + d.radius + 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", "18px")
  .text((d) => d.id);

// --- Legend (groups) -------------------------------------------------------
const legend = svg.append("g").attr("transform", `translate(${margin.left}, 78)`);
const legendItem = legend
  .selectAll("g")
  .data(groups)
  .join("g")
  .attr("transform", (d, i) => `translate(${i * (iw / groups.length)}, 0)`);
legendItem
  .append("circle")
  .attr("r", 10)
  .attr("cy", -6)
  .attr("fill", (d, i) => color(i));
legendItem
  .append("text")
  .attr("x", 20)
  .attr("y", 0)
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text((d) => d);

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("network-basic · javascript · d3 · anyplot.ai");
