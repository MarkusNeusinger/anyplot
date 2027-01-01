// anyplot.ai
// network-basic: Basic Network Graph
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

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
      .distance((d) => (sameGroup(d) ? 115 : 260))
      .strength((d) => (sameGroup(d) ? 0.6 : 0.35)),
  )
  .force("charge", d3.forceManyBody().strength(-350))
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

// --- Label sides: each name goes above, below, left or right of its node, on the
// side with the fewest edges, nodes and earlier labels under it ---------------
const labelSize = 18;
const sideBoxes = (d, w) => {
  const gap = 6;
  const h = labelSize;
  const r = d.radius + gap;
  const c = d.radius * 0.75 + gap;
  return [
    { side: "below", anchor: "middle", x: d.x, y: d.y + r + h * 0.8, box: [d.x - w / 2, d.y + r, d.x + w / 2, d.y + r + h] },
    { side: "above", anchor: "middle", x: d.x, y: d.y - r - h * 0.2, box: [d.x - w / 2, d.y - r - h, d.x + w / 2, d.y - r] },
    { side: "right", anchor: "start", x: d.x + r, y: d.y + h * 0.3, box: [d.x + r, d.y - h / 2, d.x + r + w, d.y + h / 2] },
    { side: "left", anchor: "end", x: d.x - r, y: d.y + h * 0.3, box: [d.x - r - w, d.y - h / 2, d.x - r, d.y + h / 2] },
    // diagonals, for a node whose edges leave on all four sides
    { side: "lower-right", anchor: "start", x: d.x + c, y: d.y + c + h * 0.8, box: [d.x + c, d.y + c, d.x + c + w, d.y + c + h] },
    { side: "lower-left", anchor: "end", x: d.x - c, y: d.y + c + h * 0.8, box: [d.x - c - w, d.y + c, d.x - c, d.y + c + h] },
    { side: "upper-right", anchor: "start", x: d.x + c, y: d.y - c - h * 0.2, box: [d.x + c, d.y - c - h, d.x + c + w, d.y - c] },
    { side: "upper-left", anchor: "end", x: d.x - c, y: d.y - c - h * 0.2, box: [d.x - c - w, d.y - c - h, d.x - c, d.y - c] },
  ];
};
const inBox = (p, b, pad) => p[0] > b[0] - pad && p[0] < b[2] + pad && p[1] > b[1] - pad && p[1] < b[3] + pad;
const boxesTouch = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
const placed = [];
for (const d of nodes) {
  const w = d.id.length * labelSize * 0.6;
  const options = sideBoxes(d, w).map((o, rank) => {
    let cost = rank * 0.01;
    for (const l of links) {
      for (let s = 0; s <= 1; s += 0.02) {
        const p = [l.source.x + (l.target.x - l.source.x) * s, l.source.y + (l.target.y - l.source.y) * s];
        if (inBox(p, o.box, 3)) cost += 0.1;
      }
    }
    for (const n of nodes) {
      if (n !== d && inBox([n.x, n.y], o.box, n.radius)) cost += 3;
    }
    for (const b of placed) if (boxesTouch(o.box, b)) cost += 3;
    if (o.box[0] < 0 || o.box[2] > iw || o.box[1] < 0 || o.box[3] > ih) cost += 5;
    return { ...o, cost };
  });
  d.label = d3.least(options, (o) => o.cost);
  placed.push(d.label.box);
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
  .attr("stroke-width", 2.5)
  .append("title")
  .text((d) => `${d.id}: ${degree.get(d.id)} connections, ${groups[d.group]}`);

// --- Labels ---------------------------------------------------------------
g.selectAll("text.node-label")
  .data(nodes)
  .join("text")
  .attr("class", "node-label")
  .attr("x", (d) => d.label.x)
  .attr("y", (d) => d.label.y)
  .attr("text-anchor", (d) => d.label.anchor)
  .attr("fill", t.inkSoft)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", `${labelSize}px`)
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

// --- Size caption ----------------------------------------------------------
svg
  .append("text")
  .attr("x", margin.left)
  .attr("y", 116)
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text("Node size = number of connections");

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
