// anyplot.ai
// network-force-directed: Force-Directed Graph
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 72, right: 185, bottom: 60, left: 60 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const SOURCE = "source";  // role: source
const TARGET = "target";  // role: target
const SOURCE_GROUP = "source_group";  // role: source_group
const TARGET_GROUP = "target_group";  // role: target_group

// Data: Tech ecosystem dependency network, one row per edge (51 edges, 35 nodes)
const data = [
  { [SOURCE]: "Python", [TARGET]: "Django", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "Django", [TARGET]: "PostgreSQL", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Go", [TARGET]: "Docker", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "Python", [TARGET]: "TensorFlow", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "Python", [TARGET]: "FastAPI", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "Python", [TARGET]: "PyTorch", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "Python", [TARGET]: "NumPy", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "Python", [TARGET]: "Pandas", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "Python", [TARGET]: "Keras", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "JavaScript", [TARGET]: "React", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "JavaScript", [TARGET]: "Angular", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "JavaScript", [TARGET]: "Vue", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "JavaScript", [TARGET]: "Express", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "JavaScript", [TARGET]: "Svelte", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "JavaScript", [TARGET]: "TypeScript", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Languages" },
  { [SOURCE]: "TypeScript", [TARGET]: "React", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "TypeScript", [TARGET]: "Angular", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "TypeScript", [TARGET]: "Next.js", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "React", [TARGET]: "Next.js", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "Java", [TARGET]: "Spring", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "Java", [TARGET]: "Elasticsearch", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Scala", [TARGET]: "Spark", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "Scala", [TARGET]: "Java", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Languages" },
  { [SOURCE]: "Go", [TARGET]: "Kubernetes", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "Ruby", [TARGET]: "Rails", [SOURCE_GROUP]: "Languages", [TARGET_GROUP]: "Frameworks" },
  { [SOURCE]: "Django", [TARGET]: "MySQL", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Django", [TARGET]: "SQLite", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Django", [TARGET]: "Redis", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "FastAPI", [TARGET]: "PostgreSQL", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "FastAPI", [TARGET]: "MongoDB", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "FastAPI", [TARGET]: "Redis", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Spring", [TARGET]: "PostgreSQL", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Spring", [TARGET]: "MySQL", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Express", [TARGET]: "MongoDB", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Express", [TARGET]: "PostgreSQL", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Rails", [TARGET]: "PostgreSQL", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Rails", [TARGET]: "MySQL", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Rails", [TARGET]: "SQLite", [SOURCE_GROUP]: "Frameworks", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Docker", [TARGET]: "Kubernetes", [SOURCE_GROUP]: "DevOps", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "Kubernetes", [TARGET]: "AWS", [SOURCE_GROUP]: "DevOps", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "Terraform", [TARGET]: "AWS", [SOURCE_GROUP]: "DevOps", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "Nginx", [TARGET]: "Docker", [SOURCE_GROUP]: "DevOps", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "Nginx", [TARGET]: "Kubernetes", [SOURCE_GROUP]: "DevOps", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "GitHub", [TARGET]: "Docker", [SOURCE_GROUP]: "DevOps", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "GitHub", [TARGET]: "Kubernetes", [SOURCE_GROUP]: "DevOps", [TARGET_GROUP]: "DevOps" },
  { [SOURCE]: "TensorFlow", [TARGET]: "Keras", [SOURCE_GROUP]: "ML / Data", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "TensorFlow", [TARGET]: "NumPy", [SOURCE_GROUP]: "ML / Data", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "PyTorch", [TARGET]: "NumPy", [SOURCE_GROUP]: "ML / Data", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "Pandas", [TARGET]: "NumPy", [SOURCE_GROUP]: "ML / Data", [TARGET_GROUP]: "ML / Data" },
  { [SOURCE]: "Pandas", [TARGET]: "PostgreSQL", [SOURCE_GROUP]: "ML / Data", [TARGET_GROUP]: "Databases" },
  { [SOURCE]: "Spark", [TARGET]: "Elasticsearch", [SOURCE_GROUP]: "ML / Data", [TARGET_GROUP]: "Databases" },
];

// Plot: reads only data and the constants above
// Nodes and groups come from the edge rows, in order of appearance
const groupOf = new Map();
data.filter((d) => d[SOURCE] != null && d[TARGET] != null).forEach((d) => {
  groupOf.set(d[SOURCE], d[SOURCE_GROUP]);
  groupOf.set(d[TARGET], d[TARGET_GROUP]);
});
const groups = [...new Set(groupOf.values())];
const degMap = d3.rollup(
  data.filter((d) => d[SOURCE] != null && d[TARGET] != null).flatMap((d) => [d[SOURCE], d[TARGET]]),
  (v) => v.length,
  (id) => id
);
const nodes = [...groupOf].map(([id, group]) => ({ id, group, degree: degMap.get(id) }));
const links = data.filter((d) => d[SOURCE] != null && d[TARGET] != null).map((d) => ({ source: d[SOURCE], target: d[TARGET] }));

const maxDeg = d3.max(nodes, (d) => d.degree);
const nodeRadius = (d) => 6 + (d.degree / maxDeg) * 13;

// Fixed-seed LCG for reproducible starting positions
let seed = 42;
const lcg = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32;
nodes.forEach((n) => {
  n.x = lcg() * iw;
  n.y = lcg() * ih;
});

// Force simulation, run synchronously for a static render
const sim = d3.forceSimulation(nodes)
  .force("link", d3.forceLink(links).id((d) => d.id).distance(95).strength(0.6))
  .force("charge", d3.forceManyBody().strength(-560))
  .force("center", d3.forceCenter(iw / 2, ih / 2))
  .force("x", d3.forceX(iw / 2).strength(0.04))
  .force("y", d3.forceY(ih / 2).strength(0.06))
  .force("collide", d3.forceCollide().radius((d) => nodeRadius(d) + (d.degree >= 4 ? 26 : 10)).iterations(2))
  .stop();

for (let i = 0; i < 400; i++) sim.tick();

// Stretch the finished layout to the plot box, leaving room for hub labels above
const [x0, x1] = d3.extent(nodes, (d) => d.x);
const [y0, y1] = d3.extent(nodes, (d) => d.y);
const padX = 40, padTop = 34, padBottom = 20;
nodes.forEach((n) => {
  n.x = padX + ((n.x - x0) / (x1 - x0)) * (iw - 2 * padX);
  n.y = padTop + ((n.y - y0) / (y1 - y0)) * (ih - padTop - padBottom);
});

const color = d3.scaleOrdinal().domain(groups).range(t.palette);

const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Edges
g.append("g")
  .selectAll("line")
  .data(links)
  .join("line")
  .attr("x1", (d) => d.source.x).attr("y1", (d) => d.source.y)
  .attr("x2", (d) => d.target.x).attr("y2", (d) => d.target.y)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1)
  .attr("stroke-opacity", 0.35);

// Nodes (hubs get a thicker outline)
g.append("g")
  .selectAll("circle")
  .data(nodes)
  .join("circle")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", (d) => nodeRadius(d))
  .attr("fill", (d) => color(d.group))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", (d) => (d.degree >= 4 ? 2.5 : 1.5))
  .attr("fill-opacity", 0.9);

// Labels for hub nodes (degree >= 4)
g.append("g")
  .selectAll("text")
  .data(nodes.filter((d) => d.degree >= 4))
  .join("text")
  .attr("x", (d) => d.x)
  .attr("y", (d) => d.y - nodeRadius(d) - 5)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text((d) => d.id);

// Legend
const lgG = svg.append("g").attr("transform", `translate(${margin.left + iw + 24},${margin.top + 20})`);

lgG.append("text")
  .attr("x", 0).attr("y", 0)
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text("Community");

groups.forEach((name, i) => {
  const row = lgG.append("g").attr("transform", `translate(0,${24 + i * 28})`);
  row.append("circle")
    .attr("cx", 8).attr("cy", 0).attr("r", 7)
    .attr("fill", color(name)).attr("fill-opacity", 0.9)
    .attr("stroke", t.pageBg).attr("stroke-width", 1.5);
  row.append("text")
    .attr("x", 22).attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(name);
});

lgG.append("text")
  .attr("x", 0)
  .attr("y", 24 + groups.length * 28 + 24)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Node size ∝ degree");

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("network-force-directed · javascript · d3 · anyplot.ai");
