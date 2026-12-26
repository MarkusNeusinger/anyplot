// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// --- Layout bands (title / graph / legend) ----------------------------------
const titleY = 50;
const chartTop = 95;
const chartBottom = height - 150;
const chartLeft = 50;
const chartRight = width - 50;
const legendRegionY = chartBottom + 45;
const legendEdgeY = chartBottom + 95;
const LABEL_SIZE = 16;

// Columns: set these to your data's column names
const SOURCE = "Gene A"; // role: source
const TARGET = "Gene B"; // role: target
const WEIGHT = "Expression correlation"; // role: weight
const SOURCE_GROUP = "Process A"; // role: source_group
const TARGET_GROUP = "Process B"; // role: target_group

// Data: invented expression correlations between 15 genes, one row per pair
const CC = "Cell cycle";
const IM = "Immune response";
const EM = "Energy metabolism";
const pair = (a, ga, b, gb, w) => ({ [SOURCE]: a, [SOURCE_GROUP]: ga, [TARGET]: b, [TARGET_GROUP]: gb, [WEIGHT]: w });
const data = [
  pair("CDK1", CC, "CCNB1", CC, 0.95),
  pair("CDK1", CC, "PLK1", CC, 0.88),
  pair("CCNB1", CC, "PLK1", CC, 0.84),
  pair("PLK1", CC, "AURKB", CC, 0.81),
  pair("CDK1", CC, "AURKB", CC, 0.76),
  pair("CDK1", CC, "MCM2", CC, 0.68),
  pair("AURKB", CC, "MCM2", CC, 0.62),
  pair("IL6", IM, "TNF", IM, 0.91),
  pair("TNF", IM, "CXCL8", IM, 0.86),
  pair("IL6", IM, "CXCL8", IM, 0.79),
  pair("STAT1", IM, "IRF1", IM, 0.89),
  pair("TNF", IM, "STAT1", IM, 0.72),
  pair("IL6", IM, "IRF1", IM, 0.65),
  pair("CXCL8", IM, "IRF1", IM, 0.6),
  pair("HK2", EM, "PKM", EM, 0.87),
  pair("PKM", EM, "LDHA", EM, 0.93),
  pair("HK2", EM, "LDHA", EM, 0.82),
  pair("CS", EM, "SDHA", EM, 0.85),
  pair("PKM", EM, "CS", EM, 0.7),
  pair("LDHA", EM, "SDHA", EM, 0.63),
  pair("HK2", EM, "CS", EM, 0.58),
  pair("PLK1", CC, "STAT1", IM, 0.5),
  pair("MCM2", CC, "HK2", EM, 0.55),
  pair("AURKB", CC, "TNF", IM, 0.52),
  pair("TNF", IM, "LDHA", EM, 0.5),
  pair("IRF1", IM, "CS", EM, 0.53),
  pair("IL6", IM, "PKM", EM, 0.55),
];

// Plot: reads only data and the constants above
// One edge per pair of genes: rows in either order are summed.
const edgeMap = new Map();
data
  .filter((d) => d[WEIGHT] != null)
  .forEach((d) => {
    const key = [d[SOURCE], d[TARGET]].sort().join("\u0000");
    if (edgeMap.has(key)) edgeMap.get(key).weight += d[WEIGHT];
    else edgeMap.set(key, { source: d[SOURCE], target: d[TARGET], weight: d[WEIGHT], sg: d[SOURCE_GROUP], tg: d[TARGET_GROUP] });
  });
const links = [...edgeMap.values()];

// Nodes = distinct values of source and target, in order of appearance.
const nodeMap = new Map();
links.forEach((l) => {
  if (!nodeMap.has(l.source)) nodeMap.set(l.source, { id: l.source, group: l.sg, weightedDegree: 0 });
  if (!nodeMap.has(l.target)) nodeMap.set(l.target, { id: l.target, group: l.tg, weightedDegree: 0 });
});
const nodes = [...nodeMap.values()];

// Weighted degree (sum of incident correlations) drives node size.
links.forEach((l) => {
  nodeMap.get(l.source).weightedDegree += l.weight;
  nodeMap.get(l.target).weightedDegree += l.weight;
});

// --- Scales -------------------------------------------------------------
const [minWeight, maxWeight] = d3.extent(links, (d) => d.weight);
const radius = d3
  .scaleSqrt()
  .domain(d3.extent(nodes, (d) => d.weightedDegree))
  .range([16, 38]);
const edgeWidth = d3.scaleLinear().domain([minWeight, maxWeight]).range([2, 11]);
const edgeOpacity = d3.scaleLinear().domain([minWeight, maxWeight]).range([0.3, 0.9]);
// Heavier pairs sit closer: strong pairs a short link, weak ones a long link.
const linkDistance = d3.scaleLinear().domain([minWeight, maxWeight]).range([300, 100]);
const groups = [...new Set(nodes.map((d) => d.group))];
const groupColor = d3
  .scaleOrdinal()
  .domain(groups)
  .range(groups.map((_, i) => t.palette[i % t.palette.length]));

// Pushes every node off the edges it does not join.
const clearEdges = () => {
  links.forEach((l) => {
    const dx = l.target.x - l.source.x;
    const dy = l.target.y - l.source.y;
    const len2 = dx * dx + dy * dy || 1;
    nodes.forEach((n) => {
      if (n === l.source || n === l.target) return;
      const s = ((n.x - l.source.x) * dx + (n.y - l.source.y) * dy) / len2;
      if (s < 0 || s > 1) return;
      const px = l.source.x + s * dx;
      const py = l.source.y + s * dy;
      const dist = Math.hypot(n.x - px, n.y - py) || 0.01;
      const need = radius(n.weightedDegree) + edgeWidth(l.weight) / 2 + 40;
      if (dist >= need) return;
      const push = (need - dist) * 0.5;
      n.x += ((n.x - px) / dist) * push;
      n.y += ((n.y - py) / dist) * push;
    });
  });
};

// --- Force layout, advanced synchronously (no animation in the static PNG) --
// The "clear" force pushes a node off every edge it does not join.
const simulation = d3
  .forceSimulation(nodes)
  .force(
    "link",
    d3
      .forceLink(links)
      .id((d) => d.id)
      .distance((d) => linkDistance(d.weight))
      .strength(0.8),
  )
  .force("charge", d3.forceManyBody().strength(-900))
  .force("center", d3.forceCenter((chartLeft + chartRight) / 2, (chartTop + chartBottom) / 2))
  .force(
    "collide",
    d3.forceCollide().radius((d) => radius(d.weightedDegree) + 16),
  )
  .force("clear", clearEdges)
  .stop();

for (let i = 0; i < 700; i += 1) simulation.tick();

// Fill the graph band: stretch the layout to the free area, leaving room at the
// sides for the names that sit beside their nodes.
const padX = 110;
const padY = 45;
const xs = d3.extent(nodes, (d) => d.x);
const ys = d3.extent(nodes, (d) => d.y);
const fitX = Math.min(3, (chartRight - chartLeft - 2 * padX) / (xs[1] - xs[0] || 1));
const fitY = Math.min(3, (chartBottom - chartTop - 2 * padY) / (ys[1] - ys[0] || 1));
nodes.forEach((d) => {
  d.x = (chartLeft + chartRight) / 2 + (d.x - (xs[0] + xs[1]) / 2) * fitX;
  d.y = (chartTop + chartBottom) / 2 + (d.y - (ys[0] + ys[1]) / 2) * fitY;
});

// Stretching moves nodes relative to edges, so clear them again.
for (let i = 0; i < 60; i += 1) clearEdges();

// --- Label placement: beside the node, on the side with the fewest edges ----
// Points along every edge; a label box that holds many of them sits on an edge.
const edgePoints = links.flatMap((l) => {
  const n = Math.max(2, Math.ceil(Math.hypot(l.target.x - l.source.x, l.target.y - l.source.y) / 5));
  return d3.range(n + 1).map((i) => ({
    x: l.source.x + ((l.target.x - l.source.x) * i) / n,
    y: l.source.y + ((l.target.y - l.source.y) * i) / n,
    half: edgeWidth(l.weight) / 2,
  }));
});
const boxHit = (a, b, pad) => a.x0 < b.x1 + pad && a.x1 > b.x0 - pad && a.y0 < b.y1 + pad && a.y1 > b.y0 - pad;
const placed = [];
[...nodes]
  .sort((a, b) => b.weightedDegree - a.weightedDegree)
  .forEach((d) => {
    const r = radius(d.weightedDegree);
    const w = d.id.length * LABEL_SIZE * 0.6 + 6;
    const h = LABEL_SIZE + 4;
    const gap = 8;
    const options = [
      { anchor: "start", dx: r + gap, dy: 0, x0: d.x + r + gap, y0: d.y - h / 2 },
      { anchor: "end", dx: -(r + gap), dy: 0, x0: d.x - r - gap - w, y0: d.y - h / 2 },
      { anchor: "middle", dx: 0, dy: -(r + gap + h / 2), x0: d.x - w / 2, y0: d.y - r - gap - h },
      { anchor: "middle", dx: 0, dy: r + gap + h / 2, x0: d.x - w / 2, y0: d.y + r + gap },
      { anchor: "start", dx: r * 0.75 + gap, dy: -(r * 0.75 + gap), x0: d.x + r * 0.75 + gap, y0: d.y - r * 0.75 - gap - h },
      { anchor: "end", dx: -(r * 0.75 + gap), dy: -(r * 0.75 + gap), x0: d.x - r * 0.75 - gap - w, y0: d.y - r * 0.75 - gap - h },
      { anchor: "start", dx: r * 0.75 + gap, dy: r * 0.75 + gap + h / 2, x0: d.x + r * 0.75 + gap, y0: d.y + r * 0.75 + gap },
      { anchor: "end", dx: -(r * 0.75 + gap), dy: r * 0.75 + gap + h / 2, x0: d.x - r * 0.75 - gap - w, y0: d.y + r * 0.75 + gap },
    ].map((o) => ({ ...o, x1: o.x0 + w, y1: o.y0 + h }));
    const cost = (o) =>
      edgePoints.filter((p) => boxHit(o, { x0: p.x - p.half, x1: p.x + p.half, y0: p.y - p.half, y1: p.y + p.half }, 3)).length * 10 +
      placed.filter((p) => boxHit(o, p, 4)).length * 400 +
      nodes.filter((n) => n !== d && boxHit(o, { x0: n.x - radius(n.weightedDegree), x1: n.x + radius(n.weightedDegree), y0: n.y - radius(n.weightedDegree), y1: n.y + radius(n.weightedDegree) }, 4)).length * 400 +
      (o.x0 < 8 || o.x1 > width - 8 || o.y0 < titleY + 12 || o.y1 > chartBottom + 10 ? 2000 : 0);
    const best = d3.least(options, cost);
    Object.assign(d, { label: best });
    placed.push(best);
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
const nodeGroups = svg
  .append("g")
  .selectAll("g")
  .data(nodes)
  .join("g")
  .attr("transform", (d) => `translate(${d.x},${d.y})`);

nodeGroups
  .append("circle")
  .attr("r", (d) => radius(d.weightedDegree))
  .attr("fill", (d) => groupColor(d.group))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// A page-colored halo keeps the name readable if an edge still passes it.
nodeGroups
  .append("text")
  .attr("x", (d) => d.label.dx)
  .attr("y", (d) => d.label.dy + LABEL_SIZE * 0.33)
  .attr("text-anchor", (d) => d.label.anchor)
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", `${LABEL_SIZE}px`)
  .style("font-weight", 500)
  .text((d) => d.id);

// --- Legend: process colors ---------------------------------------------
const regionSpacing = 260;
const regionLegendG = svg.append("g");
groups.forEach((label, i) => {
  const g = regionLegendG
    .append("g")
    .attr("transform", `translate(${chartLeft + 25 + i * regionSpacing},${legendRegionY})`);
  g.append("circle").attr("r", 9).attr("fill", groupColor(label));
  g.append("text")
    .attr("x", 20)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(label);
});

// --- Legend: correlation samples, as thick and dark as the edges they show --
const sampleValues = [...new Set([minWeight, Math.floor(((minWeight + maxWeight) / 2) * 20) / 20, maxWeight])].sort(
  (a, b) => a - b,
);
const sampleStep = 140;
const edgeLegendG = svg.append("g").attr("transform", `translate(${chartLeft + 25},${legendEdgeY})`);
sampleValues.forEach((v, i) => {
  edgeLegendG
    .append("line")
    .attr("x1", i * sampleStep)
    .attr("x2", i * sampleStep + 50)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", edgeWidth(v))
    .attr("stroke-opacity", edgeOpacity(v))
    .attr("stroke-linecap", "round");
  edgeLegendG
    .append("text")
    .attr("x", i * sampleStep + 62)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(v.toFixed(2));
});
edgeLegendG
  .append("text")
  .attr("x", sampleValues.length * sampleStep + 10)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`${WEIGHT} · node size = sum of a gene's correlations shown`);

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
