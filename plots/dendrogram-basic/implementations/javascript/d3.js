// anyplot.ai
// dendrogram-basic: Basic Dendrogram
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 185, bottom: 130, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const NODE = "Node";  // role: labels
const PARENT = "Parent";  // role: labels
const DISTANCE = "Merge Distance";  // role: linkage_matrix
const FAMILY = "Language family";  // role: labels

// Data: one row per tree node, depth-first so sibling order is the leaf order.
// A merge row carries its merge distance (normalized, 0 = leaf, 1 = root);
// leaves sit at 0 and carry their family.
const data = [
  { [NODE]: "root", [PARENT]: null, [DISTANCE]: 1.0, [FAMILY]: null },
  { [NODE]: "compiled", [PARENT]: "root", [DISTANCE]: 0.65, [FAMILY]: null },
  { [NODE]: "c_family", [PARENT]: "compiled", [DISTANCE]: 0.22, [FAMILY]: null },
  { [NODE]: "C", [PARENT]: "c_family", [DISTANCE]: 0, [FAMILY]: "C / Systems" },
  { [NODE]: "C++", [PARENT]: "c_family", [DISTANCE]: 0, [FAMILY]: "C / Systems" },
  { [NODE]: "Obj-C", [PARENT]: "c_family", [DISTANCE]: 0, [FAMILY]: "C / Systems" },
  { [NODE]: "jvm", [PARENT]: "compiled", [DISTANCE]: 0.38, [FAMILY]: null },
  { [NODE]: "jvm_base", [PARENT]: "jvm", [DISTANCE]: 0.18, [FAMILY]: null },
  { [NODE]: "Java", [PARENT]: "jvm_base", [DISTANCE]: 0, [FAMILY]: "JVM Languages" },
  { [NODE]: "Kotlin", [PARENT]: "jvm_base", [DISTANCE]: 0, [FAMILY]: "JVM Languages" },
  { [NODE]: "Scala", [PARENT]: "jvm", [DISTANCE]: 0, [FAMILY]: "JVM Languages" },
  { [NODE]: "dynamic", [PARENT]: "root", [DISTANCE]: 0.88, [FAMILY]: null },
  { [NODE]: "functional", [PARENT]: "dynamic", [DISTANCE]: 0.46, [FAMILY]: null },
  { [NODE]: "core_func", [PARENT]: "functional", [DISTANCE]: 0.26, [FAMILY]: null },
  { [NODE]: "Haskell", [PARENT]: "core_func", [DISTANCE]: 0, [FAMILY]: "Functional" },
  { [NODE]: "Erlang", [PARENT]: "core_func", [DISTANCE]: 0, [FAMILY]: "Functional" },
  { [NODE]: "Elixir", [PARENT]: "functional", [DISTANCE]: 0, [FAMILY]: "Functional" },
  { [NODE]: "scripting", [PARENT]: "dynamic", [DISTANCE]: 0.62, [FAMILY]: null },
  { [NODE]: "web", [PARENT]: "scripting", [DISTANCE]: 0.12, [FAMILY]: null },
  { [NODE]: "JavaScript", [PARENT]: "web", [DISTANCE]: 0, [FAMILY]: "Web" },
  { [NODE]: "TypeScript", [PARENT]: "web", [DISTANCE]: 0, [FAMILY]: "Web" },
  { [NODE]: "data_sci", [PARENT]: "scripting", [DISTANCE]: 0.44, [FAMILY]: null },
  { [NODE]: "py_r", [PARENT]: "data_sci", [DISTANCE]: 0.3, [FAMILY]: null },
  { [NODE]: "Python", [PARENT]: "py_r", [DISTANCE]: 0, [FAMILY]: "Data Science" },
  { [NODE]: "R", [PARENT]: "py_r", [DISTANCE]: 0, [FAMILY]: "Data Science" },
  { [NODE]: "Julia", [PARENT]: "data_sci", [DISTANCE]: 0, [FAMILY]: "Data Science" }
];

// Plot: reads only data and the constants above
const maxDistance = d3.max(data, d => d[DISTANCE]);

// Families in order of appearance; Imprint palette without the semantic red (position 5)
const palette = t.palette.filter((_, i) => i !== 4);
const familyNames = [...new Set(data.map(d => d[FAMILY]).filter(f => f != null))];
const familyColor = d3.scaleOrdinal()
  .domain(familyNames)
  .range(familyNames.map((_, i) => palette[i % palette.length]));

// Build hierarchy and compute x-positions via cluster layout
const root = d3.stratify().id(d => d[NODE]).parentId(d => d[PARENT])(data);
const clusterLayout = d3.cluster()
  .size([iw, ih])
  .separation(() => 1);
clusterLayout(root);

// Override y with merge-distance positions (0 → bottom, max → top)
root.descendants().forEach(d => {
  d.y = ih * (1 - d.data[DISTANCE] / maxDistance);
});

// Family of each node (null = mixed subtree)
root.descendants().forEach(d => {
  const familySet = new Set(d.leaves().map(leaf => leaf.data[FAMILY]));
  d._family = familySet.size === 1 ? [...familySet][0] : null;
});

// SVG
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Y scale for the distance axis
const yScale = d3.scaleLinear()
  .domain([0, maxDistance])
  .range([ih, 0]);

// Horizontal gridlines
g.selectAll("line.grid")
  .data(yScale.ticks(5))
  .join("line")
  .attr("class", "grid")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", d => yScale(d))
  .attr("y2", d => yScale(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Internal node horizontal bars (spanning children's x range)
const internals = root.descendants().filter(d => d.children);

g.selectAll("line.hbar")
  .data(internals)
  .join("line")
  .attr("class", "hbar")
  .attr("x1", d => d3.min(d.children, c => c.x))
  .attr("y1", d => d.y)
  .attr("x2", d => d3.max(d.children, c => c.x))
  .attr("y2", d => d.y)
  .attr("stroke", d => d._family != null ? familyColor(d._family) : t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-linecap", "round");

// Vertical bars: each node up to its parent's merge height
const nonRoot = root.descendants().filter(d => d.parent);

g.selectAll("line.vbar")
  .data(nonRoot)
  .join("line")
  .attr("class", "vbar")
  .attr("x1", d => d.x)
  .attr("y1", d => d.parent.y)
  .attr("x2", d => d.x)
  .attr("y2", d => d.y)
  .attr("stroke", d => d._family != null ? familyColor(d._family) : t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-linecap", "round");

// Leaf circles (colored by language family)
const leaves = root.leaves();

g.selectAll("circle.leaf")
  .data(leaves)
  .join("circle")
  .attr("class", "leaf")
  .attr("cx", d => d.x)
  .attr("cy", d => d.y)
  .attr("r", 5)
  .attr("fill", d => familyColor(d.data[FAMILY]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// Leaf labels (rotated -45° so they extend down-left from the leaf)
g.selectAll("text.leaf-label")
  .data(leaves)
  .join("text")
  .attr("class", "leaf-label")
  .attr("transform", d => `translate(${d.x},${d.y + 12}) rotate(-45)`)
  .attr("text-anchor", "end")
  .attr("fill", d => familyColor(d.data[FAMILY]))
  .style("font-size", "14px")
  .style("font-weight", "500")
  .text(d => d.data[NODE]);

// Left Y axis (merge distance)
const yAxisGroup = g.append("g")
  .call(
    d3.axisLeft(yScale)
      .ticks(5)
      .tickFormat(d3.format(".1f"))
  );

yAxisGroup.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px");
yAxisGroup.selectAll("line")
  .attr("stroke", t.grid);
yAxisGroup.select(".domain")
  .attr("stroke", t.inkSoft);

// Y axis label
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -65)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(DISTANCE);

// Legend (inside right margin)
const legendG = g.append("g")
  .attr("transform", `translate(${iw + 22}, 10)`);

familyNames.forEach((name, i) => {
  const row = legendG.append("g")
    .attr("transform", `translate(0, ${i * 26})`);

  row.append("circle")
    .attr("r", 6)
    .attr("cx", 6)
    .attr("fill", familyColor(name));

  row.append("text")
    .attr("x", 18)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(name);
});

// Title
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("dendrogram-basic · javascript · d3 · anyplot.ai");
