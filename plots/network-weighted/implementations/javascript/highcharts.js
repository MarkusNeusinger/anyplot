// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

// Only the core Highcharts bundle is loaded (no `networkgraph` module), so
// node positions are computed here with a Fruchterman-Reingold force-directed
// layout — edge weight feeds directly into the attractive force so heavily
// traded pairs are pulled closer together, not just drawn thicker. Every edge
// is its own two-point `line` series so width and opacity can scale
// continuously with weight (a single series can't vary per-segment).
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source"; // role: source
const TARGET = "Target"; // role: target
const WEIGHT = "Trade volume (USD billions)"; // role: weight
const SOURCE_GROUP = "Source region"; // role: source_group
const TARGET_GROUP = "Target region"; // role: target_group

// Data: bilateral goods-trade volume among 15 major economies (USD billions, approx.)
// One row per edge; nodes are the distinct values of Source and Target.
const data = [
  { [SOURCE]: "USA", [TARGET]: "Canada", [WEIGHT]: 770, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "North America" },
  { [SOURCE]: "USA", [TARGET]: "Mexico", [WEIGHT]: 780, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "North America" },
  { [SOURCE]: "USA", [TARGET]: "Brazil", [WEIGHT]: 90, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "South America" },
  { [SOURCE]: "USA", [TARGET]: "Germany", [WEIGHT]: 200, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "Germany", [TARGET]: "France", [WEIGHT]: 170, [SOURCE_GROUP]: "Europe", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "USA", [TARGET]: "UK", [WEIGHT]: 140, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "Germany", [TARGET]: "Netherlands", [WEIGHT]: 190, [SOURCE_GROUP]: "Europe", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "Germany", [TARGET]: "Italy", [WEIGHT]: 130, [SOURCE_GROUP]: "Europe", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "USA", [TARGET]: "China", [WEIGHT]: 575, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "USA", [TARGET]: "Japan", [WEIGHT]: 220, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "USA", [TARGET]: "South Korea", [WEIGHT]: 130, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "USA", [TARGET]: "India", [WEIGHT]: 120, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "USA", [TARGET]: "Singapore", [WEIGHT]: 50, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "China", [TARGET]: "Australia", [WEIGHT]: 220, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Oceania" },
  { [SOURCE]: "Canada", [TARGET]: "China", [WEIGHT]: 100, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "Mexico", [TARGET]: "China", [WEIGHT]: 100, [SOURCE_GROUP]: "North America", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "China", [TARGET]: "Germany", [WEIGHT]: 260, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "China", [TARGET]: "Japan", [WEIGHT]: 210, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "China", [TARGET]: "South Korea", [WEIGHT]: 300, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "China", [TARGET]: "Netherlands", [WEIGHT]: 100, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "China", [TARGET]: "Brazil", [WEIGHT]: 150, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "South America" },
  { [SOURCE]: "China", [TARGET]: "India", [WEIGHT]: 115, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "China", [TARGET]: "Singapore", [WEIGHT]: 90, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "Germany", [TARGET]: "UK", [WEIGHT]: 130, [SOURCE_GROUP]: "Europe", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "France", [TARGET]: "UK", [WEIGHT]: 90, [SOURCE_GROUP]: "Europe", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "France", [TARGET]: "Italy", [WEIGHT]: 80, [SOURCE_GROUP]: "Europe", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "Netherlands", [TARGET]: "UK", [WEIGHT]: 70, [SOURCE_GROUP]: "Europe", [TARGET_GROUP]: "Europe" },
  { [SOURCE]: "Japan", [TARGET]: "South Korea", [WEIGHT]: 80, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Asia" },
  { [SOURCE]: "Japan", [TARGET]: "Australia", [WEIGHT]: 60, [SOURCE_GROUP]: "Asia", [TARGET_GROUP]: "Oceania" },
];

// Plot: reads only data and the constants above
// Rows without a weight draw no edge; nodes come from the remaining rows in
// order of first appearance, each with the group its first row names.
const edges = data.filter((d) => d[WEIGHT] != null);
const NODES = [];
const nodeGroup = {};
edges.forEach((d) => {
  [[d[SOURCE], d[SOURCE_GROUP]], [d[TARGET], d[TARGET_GROUP]]].forEach(([id, group]) => {
    if (!(id in nodeGroup)) {
      nodeGroup[id] = group;
      NODES.push({ id, region: group });
    }
  });
});
const EDGES = edges.map((d) => [d[SOURCE], d[TARGET], d[WEIGHT]]);

// Weighted degree (sum of incident trade volume) drives node size — a hub
// with many small links can rank below a pair with one dominant trade lane.
const weightedDegree = {};
NODES.forEach((node) => { weightedDegree[node.id] = 0; });
EDGES.forEach(([a, b, w]) => {
  weightedDegree[a] += w;
  weightedDegree[b] += w;
});
const degreeValues = Object.values(weightedDegree);
const minDegree = Math.min(...degreeValues);
const maxDegree = Math.max(...degreeValues);
function nodeRadius(id) {
  const norm = maxDegree > minDegree ? (weightedDegree[id] - minDegree) / (maxDegree - minDegree) : 0.5;
  return 14 + Math.sqrt(norm) * (34 - 14);
}
// All country labels share one size — node radius alone carries the degree
// hierarchy, so the labels stay uniform and easy to scan.
const NODE_LABEL_SIZE = 13;

// Edge weight -> line width / opacity, both scaled continuously (never a
// fixed handful of tiers) so the thickness itself communicates magnitude.
const edgeWeights = EDGES.map(([, , w]) => w);
const minWeight = Math.min(...edgeWeights);
const maxWeight = Math.max(...edgeWeights);
function weightNorm(w) {
  return maxWeight > minWeight ? (w - minWeight) / (maxWeight - minWeight) : 0.5;
}
function edgeWidth(w) {
  return 1.25 + weightNorm(w) * (9 - 1.25);
}
function edgeAlpha(w) {
  return 0.2 + weightNorm(w) * (0.75 - 0.2);
}

// --- Force-directed layout (Fruchterman-Reingold, weight-aware attraction) --
const AREA = 100;
const idealDistance = Math.sqrt((AREA * AREA) / NODES.length);
const avgWeight = edgeWeights.reduce((sum, w) => sum + w, 0) / edgeWeights.length;
const pos = {};
NODES.forEach((node, i) => {
  const angle = (i / NODES.length) * 2 * Math.PI;
  pos[node.id] = { x: 42 * Math.cos(angle), y: 42 * Math.sin(angle) };
});

let temperature = AREA / 10;
for (let iter = 0; iter < 350; iter += 1) {
  const disp = {};
  NODES.forEach((node) => { disp[node.id] = { x: 0, y: 0 }; });

  for (let i = 0; i < NODES.length; i += 1) {
    for (let j = i + 1; j < NODES.length; j += 1) {
      const a = NODES[i].id;
      const b = NODES[j].id;
      const dx = pos[a].x - pos[b].x;
      const dy = pos[a].y - pos[b].y;
      const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
      const force = (idealDistance * idealDistance) / dist;
      disp[a].x += (dx / dist) * force;
      disp[a].y += (dy / dist) * force;
      disp[b].x -= (dx / dist) * force;
      disp[b].y -= (dy / dist) * force;
    }
  }

  // Attraction scales with edge weight relative to the network average — a
  // trade lane twice the average volume pulls its two endpoints twice as
  // hard, so heavily-linked economies cluster while thin ties stay loose.
  EDGES.forEach(([a, b, w]) => {
    const dx = pos[a].x - pos[b].x;
    const dy = pos[a].y - pos[b].y;
    const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
    const weightFactor = w / avgWeight;
    const force = ((dist * dist) / idealDistance) * weightFactor;
    disp[a].x -= (dx / dist) * force;
    disp[a].y -= (dy / dist) * force;
    disp[b].x += (dx / dist) * force;
    disp[b].y += (dy / dist) * force;
  });

  NODES.forEach((node) => {
    const dx = disp[node.id].x;
    const dy = disp[node.id].y;
    const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
    const capped = Math.min(dist, temperature);
    pos[node.id].x += (dx / dist) * capped;
    pos[node.id].y += (dy / dist) * capped;
  });
  temperature *= 0.97;
}

// Weighted-degree hubs sit close to the centroid while lightly-connected
// nodes settle far outside the core under pure repulsion. A min/max rescale
// stretches the whole canvas to fit the single farthest node, cramming the
// rest of the network into a small central patch. Apply a radial power-law
// compression (exponent < 1) around the centroid: far nodes move inward and
// near ones spread out, preserving each node's direction and relative order.
const centroid0 = { x: 0, y: 0 };
NODES.forEach((node) => {
  centroid0.x += pos[node.id].x / NODES.length;
  centroid0.y += pos[node.id].y / NODES.length;
});
const distsFromCentroid = NODES.map((node) => {
  const dx = pos[node.id].x - centroid0.x;
  const dy = pos[node.id].y - centroid0.y;
  return Math.sqrt(dx * dx + dy * dy);
}).sort((a, b) => a - b);
const medianDist = distsFromCentroid[Math.floor(distsFromCentroid.length / 2)];
const RADIAL_COMPRESSION = 0.6;
NODES.forEach((node) => {
  const dx = pos[node.id].x - centroid0.x;
  const dy = pos[node.id].y - centroid0.y;
  const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
  const newDist = medianDist * (dist / medianDist) ** RADIAL_COMPRESSION;
  const scale = newDist / dist;
  pos[node.id].x = centroid0.x + dx * scale;
  pos[node.id].y = centroid0.y + dy * scale;
});

// The layout has no fixed boundary — recenter and rescale it into a known
// frame before handing coordinates to the axes. Independent x/y scaling:
// force-directed positions only encode approximate proximity, so stretching
// each axis to fill the square canvas is safe.
const FRAME = 48;
const FRAME_LIMIT = 58;
let minX = Infinity;
let maxX = -Infinity;
let minY = Infinity;
let maxY = -Infinity;
NODES.forEach((node) => {
  minX = Math.min(minX, pos[node.id].x);
  maxX = Math.max(maxX, pos[node.id].x);
  minY = Math.min(minY, pos[node.id].y);
  maxY = Math.max(maxY, pos[node.id].y);
});
const centerX = (minX + maxX) / 2;
const centerY = (minY + maxY) / 2;
const scaleX = maxX > minX ? FRAME / ((maxX - minX) / 2) : 1;
const scaleY = maxY > minY ? FRAME / ((maxY - minY) / 2) : 1;
NODES.forEach((node) => {
  pos[node.id].x = (pos[node.id].x - centerX) * scaleX;
  pos[node.id].y = (pos[node.id].y - centerY) * scaleY;
});

// Regions and their colors/shapes come from the data, in order of appearance
const REGIONS = [...new Set(NODES.map((node) => node.region))];
const SYMBOLS = ["circle", "square", "diamond", "triangle", "triangle-down"];

const edgeSeries = EDGES.map(([a, b, w]) => ({
  type: "line",
  name: `${a} ↔ ${b}`,
  data: [[pos[a].x, pos[a].y], [pos[b].x, pos[b].y]],
  color: t.grid.replace(/[\d.]+\)$/, `${edgeAlpha(w)})`),
  lineWidth: edgeWidth(w),
  marker: { enabled: false },
  enableMouseTracking: true,
  stickyTracking: false,
  showInLegend: false,
  custom: { source: a, target: b, weight: w },
  zIndex: 0,
}));

const nodeSeries = REGIONS.map((region, i) => ({
  type: "scatter",
  name: region,
  color: t.palette[i % t.palette.length],
  marker: { symbol: SYMBOLS[i % SYMBOLS.length], lineColor: t.pageBg, lineWidth: 1.5 },
  data: NODES.filter((node) => node.region === region).map((node) => {
    const radius = nodeRadius(node.id);
    return {
      x: pos[node.id].x,
      y: pos[node.id].y,
      name: node.id,
      custom: { weightedDegree: weightedDegree[node.id] },
      marker: { radius },
      dataLabels: { y: -(radius + 8), style: { fontSize: `${NODE_LABEL_SIZE}px` } },
    };
  }),
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: false,
    // Page-colored halo keeps each label legible where an edge passes under it
    style: { color: t.ink, fontWeight: "normal", textOutline: `3px ${t.pageBg}` },
  },
  zIndex: 1,
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "network-weighted · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${WEIGHT} drives edge thickness & opacity — node size = weighted trade degree`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -FRAME_LIMIT, max: FRAME_LIMIT },
  yAxis: { visible: false, min: -FRAME_LIMIT, max: FRAME_LIMIT, title: { text: null } },
  legend: {
    enabled: true,
    title: { text: "Region", style: { color: t.inkSoft, fontSize: "13px" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    formatter: function formatTooltip() {
      const seriesCustom = this.series.userOptions.custom;
      if (seriesCustom && seriesCustom.weight !== undefined) {
        return `<b>${seriesCustom.source} ↔ ${seriesCustom.target}</b><br/>${WEIGHT}: ${seriesCustom.weight}`;
      }
      return `<b>${this.point.name}</b><br/>Weighted degree: ${this.point.custom.weightedDegree}`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: { states: { hover: { enabled: false } } },
    line: { states: { hover: { enabled: false } } },
  },
  series: [...edgeSeries, ...nodeSeries],
});
