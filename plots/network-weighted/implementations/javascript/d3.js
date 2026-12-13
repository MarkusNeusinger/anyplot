// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// --- Layout bands (title / graph / legend) ----------------------------------
const titleY = 50;
const chartTop = 100;
const chartBottom = height - 150;
const chartLeft = 75;
const chartRight = width - 75;
const iw = chartRight - chartLeft;
const ih = chartBottom - chartTop;
const legendRegionY = chartBottom + 45;
const legendEdgeY = chartBottom + 95;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const WEIGHT = "Co-authored papers"; // role: weight
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group

// Data: research-collaboration network, one row per edge (weight = papers 2023-2025)
const NA = "North America";
const EU = "Europe";
const ASIA = "Asia";
const data = [
  { [SOURCE]: "MIT", [TARGET]: "Stanford", [WEIGHT]: 28, [SOURCE_GROUP]: NA, [TARGET_GROUP]: NA },
  { [SOURCE]: "MIT", [TARGET]: "Oxford", [WEIGHT]: 15, [SOURCE_GROUP]: NA, [TARGET_GROUP]: EU },
  { [SOURCE]: "MIT", [TARGET]: "ETH Zurich", [WEIGHT]: 9, [SOURCE_GROUP]: NA, [TARGET_GROUP]: EU },
  { [SOURCE]: "MIT", [TARGET]: "Caltech", [WEIGHT]: 22, [SOURCE_GROUP]: NA, [TARGET_GROUP]: NA },
  { [SOURCE]: "MIT", [TARGET]: "Tsinghua", [WEIGHT]: 12, [SOURCE_GROUP]: NA, [TARGET_GROUP]: ASIA },
  { [SOURCE]: "Stanford", [TARGET]: "Berkeley", [WEIGHT]: 31, [SOURCE_GROUP]: NA, [TARGET_GROUP]: NA },
  { [SOURCE]: "Stanford", [TARGET]: "Cambridge", [WEIGHT]: 11, [SOURCE_GROUP]: NA, [TARGET_GROUP]: EU },
  { [SOURCE]: "Stanford", [TARGET]: "Tokyo", [WEIGHT]: 14, [SOURCE_GROUP]: NA, [TARGET_GROUP]: ASIA },
  { [SOURCE]: "Oxford", [TARGET]: "Cambridge", [WEIGHT]: 35, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "Oxford", [TARGET]: "ETH Zurich", [WEIGHT]: 19, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "Oxford", [TARGET]: "Imperial", [WEIGHT]: 24, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "ETH Zurich", [TARGET]: "Max Planck", [WEIGHT]: 27, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "ETH Zurich", [TARGET]: "EPFL", [WEIGHT]: 33, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "Cambridge", [TARGET]: "Imperial", [WEIGHT]: 18, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "Cambridge", [TARGET]: "Max Planck", [WEIGHT]: 8, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "Caltech", [TARGET]: "Berkeley", [WEIGHT]: 16, [SOURCE_GROUP]: NA, [TARGET_GROUP]: NA },
  { [SOURCE]: "Caltech", [TARGET]: "Toronto", [WEIGHT]: 7, [SOURCE_GROUP]: NA, [TARGET_GROUP]: NA },
  { [SOURCE]: "Berkeley", [TARGET]: "Toronto", [WEIGHT]: 13, [SOURCE_GROUP]: NA, [TARGET_GROUP]: NA },
  { [SOURCE]: "Tokyo", [TARGET]: "NUS", [WEIGHT]: 21, [SOURCE_GROUP]: ASIA, [TARGET_GROUP]: ASIA },
  { [SOURCE]: "Tokyo", [TARGET]: "Tsinghua", [WEIGHT]: 17, [SOURCE_GROUP]: ASIA, [TARGET_GROUP]: ASIA },
  { [SOURCE]: "NUS", [TARGET]: "Tsinghua", [WEIGHT]: 25, [SOURCE_GROUP]: ASIA, [TARGET_GROUP]: ASIA },
  { [SOURCE]: "TU Munich", [TARGET]: "Max Planck", [WEIGHT]: 29, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "TU Munich", [TARGET]: "EPFL", [WEIGHT]: 14, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "EPFL", [TARGET]: "Imperial", [WEIGHT]: 10, [SOURCE_GROUP]: EU, [TARGET_GROUP]: EU },
  { [SOURCE]: "Toronto", [TARGET]: "MIT", [WEIGHT]: 6, [SOURCE_GROUP]: NA, [TARGET_GROUP]: NA },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[WEIGHT] != null);

// Nodes = distinct values of source and target, in order of appearance.
const nodeMap = new Map();
rows.forEach((d) => {
  if (!nodeMap.has(d[SOURCE])) nodeMap.set(d[SOURCE], { id: d[SOURCE], group: d[SOURCE_GROUP], weightedDegree: 0 });
  if (!nodeMap.has(d[TARGET])) nodeMap.set(d[TARGET], { id: d[TARGET], group: d[TARGET_GROUP], weightedDegree: 0 });
});
const nodes = [...nodeMap.values()];
const links = rows.map((d) => ({ source: d[SOURCE], target: d[TARGET], weight: d[WEIGHT] }));

// Weighted degree (sum of incident edge weights) drives node size.
links.forEach((l) => {
  nodeMap.get(l.source).weightedDegree += l.weight;
  nodeMap.get(l.target).weightedDegree += l.weight;
});

// --- Scales -------------------------------------------------------------
const [minWeight, maxWeight] = d3.extent(links, (d) => d.weight);
const radius = d3
  .scaleSqrt()
  .domain(d3.extent(nodes, (d) => d.weightedDegree))
  .range([16, 42]);
const edgeWidth = d3.scaleLinear().domain([minWeight, maxWeight]).range([1.5, 9]);
const edgeOpacity = d3.scaleLinear().domain([minWeight, maxWeight]).range([0.3, 0.85]);
// Heavier pairs sit closer, but the floor keeps them far enough apart that
// their edges do not run across neighboring nodes and labels.
const linkDistance = d3.scaleLinear().domain([minWeight, maxWeight]).range([380, 170]);
const groups = [...new Set(nodes.map((d) => d.group))];
const groupColor = d3
  .scaleOrdinal()
  .domain(groups)
  .range(groups.map((_, i) => t.palette[i % t.palette.length]));

// Two hub nodes (by weighted degree) get a bolder stroke and render above the
// rest of the nodes/edges to sharpen the visual focal point.
const hubIds = new Set(
  [...nodes].sort((a, b) => b.weightedDegree - a.weightedDegree).slice(0, 2).map((d) => d.id),
);

// --- Force layout, advanced synchronously (no animation in the static PNG) --
const simulation = d3
  .forceSimulation(nodes)
  .force(
    "link",
    d3
      .forceLink(links)
      .id((d) => d.id)
      .distance((d) => linkDistance(d.weight))
      .strength(0.55),
  )
  .force("charge", d3.forceManyBody().strength(-1500))
  .force("center", d3.forceCenter(chartLeft + iw / 2, chartTop + ih / 2))
  .force(
    "collide",
    d3.forceCollide().radius((d) => radius(d.weightedDegree) + 22),
  )
  .stop();

for (let i = 0; i < 600; i += 1) simulation.tick();

// Keep every node (and its label) inside the graph band.
nodes.forEach((d) => {
  const r = radius(d.weightedDegree);
  d.x = Math.max(chartLeft + r, Math.min(chartRight - r, d.x));
  d.y = Math.max(chartTop + r, Math.min(chartBottom - r, d.y));
});

// Label side: below the node, or above it when the incident edges leave mostly
// downward, so a heavy edge does not run through the label.
nodes.forEach((d) => {
  const below = links.filter((l) => (l.source === d || l.target === d) && (l.source === d ? l.target : l.source).y > d.y);
  const weightBelow = d3.sum(below, (l) => l.weight);
  d.labelAbove = weightBelow > d.weightedDegree / 2 && d.y - radius(d.weightedDegree) - 24 > chartTop - 40;
});

// --- SVG mount ----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Edges ----------------------------------------------------------------
svg
  .append("g")
  .selectAll("line")
  .data(links)
  .join("line")
  .attr("x1", (d) => d.source.x)
  .attr("y1", (d) => d.source.y)
  .attr("x2", (d) => d.target.x)
  .attr("y2", (d) => d.target.y)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", (d) => edgeWidth(d.weight))
  .attr("stroke-opacity", (d) => edgeOpacity(d.weight))
  .attr("stroke-linecap", "round");

// --- Nodes + labels ---------------------------------------------------------
// Draw ascending by weighted degree so the two hub nodes render last (on top
// of every crossing edge and neighboring node) for a sharper focal point.
const drawOrder = [...nodes].sort((a, b) => a.weightedDegree - b.weightedDegree);
const nodeGroups = svg
  .append("g")
  .selectAll("g")
  .data(drawOrder)
  .join("g")
  .attr("transform", (d) => `translate(${d.x},${d.y})`);

nodeGroups
  .append("circle")
  .attr("r", (d) => radius(d.weightedDegree))
  .attr("fill", (d) => groupColor(d.group))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", (d) => (hubIds.has(d.id) ? 4 : 2.5));

// A page-colored halo keeps any edge that still passes a label from cutting it.
nodeGroups
  .append("text")
  .attr("y", (d) => (d.labelAbove ? -(radius(d.weightedDegree) + 10) : radius(d.weightedDegree) + 18))
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", "15px")
  .style("font-weight", 500)
  .text((d) => d.id);

// --- Legend: region colors ---------------------------------------------
const regionSpacing = 230;
const regionLegendG = svg.append("g");
groups.forEach((label, i) => {
  const g = regionLegendG
    .append("g")
    .attr("transform", `translate(${chartLeft + i * regionSpacing},${legendRegionY})`);
  g.append("circle").attr("r", 9).attr("fill", groupColor(label));
  g.append("text")
    .attr("x", 20)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(label);
});

// --- Legend: edge-weight scale --------------------------------------------
const edgeLegendG = svg.append("g").attr("transform", `translate(${chartLeft},${legendEdgeY})`);
edgeLegendG
  .append("line")
  .attr("x1", 0)
  .attr("x2", 50)
  .attr("y1", 0)
  .attr("y2", 0)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", edgeWidth(minWeight))
  .attr("stroke-linecap", "round");
edgeLegendG
  .append("text")
  .attr("x", 60)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(`${minWeight} papers`);
edgeLegendG
  .append("line")
  .attr("x1", 180)
  .attr("x2", 230)
  .attr("y1", 0)
  .attr("y2", 0)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", edgeWidth(maxWeight))
  .attr("stroke-linecap", "round");
edgeLegendG
  .append("text")
  .attr("x", 240)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(`${maxWeight} papers`);
edgeLegendG
  .append("text")
  .attr("x", 340)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`${WEIGHT} (edge weight)`);

// --- Title ------------------------------------------------------------------
const titleText = "network-weighted · javascript · d3 · anyplot.ai";
const titleDefaultSize = 22;
const titleFloor = 15;
const titleRatio = titleText.length > 67 ? 67 / titleText.length : 1;
const titleFontSize = Math.max(titleFloor, Math.round(titleDefaultSize * titleRatio));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", titleY)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-weight", 600)
  .style("font-size", `${titleFontSize}px`)
  .text(titleText);
