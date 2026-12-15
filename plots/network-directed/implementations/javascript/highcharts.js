// anyplot.ai
// network-directed: Directed Network Graph
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants: layout of the tiered graph
const TIER_GAP = 3.6; // horizontal distance between two tiers
const LAYOUT_HEIGHT = 4; // vertical extent the nodes of one tier are spread over

// Columns: set these to your data's column names
const SOURCE = "Importing module"; // role: source
const TARGET = "Imported module"; // role: target
const WEIGHT = "Call frequency"; // role: weight
const SOURCE_GROUP = "Importer layer"; // role: source_group
const TARGET_GROUP = "Imported layer"; // role: target_group

// Data: replace this block with your own edge list, one object per edge.
// A software module import graph; arrows run from importer to dependency.
const data = [
  { [SOURCE]: "cli", [SOURCE_GROUP]: "Entry points", [TARGET]: "router", [TARGET_GROUP]: "Orchestration", [WEIGHT]: 3 },
  { [SOURCE]: "cli", [SOURCE_GROUP]: "Entry points", [TARGET]: "config", [TARGET_GROUP]: "Foundation", [WEIGHT]: 2 },
  { [SOURCE]: "server", [SOURCE_GROUP]: "Entry points", [TARGET]: "router", [TARGET_GROUP]: "Orchestration", [WEIGHT]: 3 },
  { [SOURCE]: "server", [SOURCE_GROUP]: "Entry points", [TARGET]: "auth", [TARGET_GROUP]: "Services", [WEIGHT]: 4 },
  { [SOURCE]: "server", [SOURCE_GROUP]: "Entry points", [TARGET]: "api_gateway", [TARGET_GROUP]: "Orchestration", [WEIGHT]: 3 },
  { [SOURCE]: "worker", [SOURCE_GROUP]: "Entry points", [TARGET]: "scheduler", [TARGET_GROUP]: "Orchestration", [WEIGHT]: 3 },
  { [SOURCE]: "worker", [SOURCE_GROUP]: "Entry points", [TARGET]: "queue", [TARGET_GROUP]: "Services", [WEIGHT]: 4 },
  { [SOURCE]: "worker", [SOURCE_GROUP]: "Entry points", [TARGET]: "config", [TARGET_GROUP]: "Foundation", [WEIGHT]: 2 },
  { [SOURCE]: "router", [SOURCE_GROUP]: "Orchestration", [TARGET]: "auth", [TARGET_GROUP]: "Services", [WEIGHT]: 4 },
  { [SOURCE]: "router", [SOURCE_GROUP]: "Orchestration", [TARGET]: "database", [TARGET_GROUP]: "Services", [WEIGHT]: 3 },
  { [SOURCE]: "router", [SOURCE_GROUP]: "Orchestration", [TARGET]: "logger", [TARGET_GROUP]: "Foundation", [WEIGHT]: 5 },
  { [SOURCE]: "scheduler", [SOURCE_GROUP]: "Orchestration", [TARGET]: "queue", [TARGET_GROUP]: "Services", [WEIGHT]: 3 },
  { [SOURCE]: "scheduler", [SOURCE_GROUP]: "Orchestration", [TARGET]: "database", [TARGET_GROUP]: "Services", [WEIGHT]: 3 },
  { [SOURCE]: "scheduler", [SOURCE_GROUP]: "Orchestration", [TARGET]: "logger", [TARGET_GROUP]: "Foundation", [WEIGHT]: 5 },
  { [SOURCE]: "api_gateway", [SOURCE_GROUP]: "Orchestration", [TARGET]: "auth", [TARGET_GROUP]: "Services", [WEIGHT]: 4 },
  { [SOURCE]: "api_gateway", [SOURCE_GROUP]: "Orchestration", [TARGET]: "cache", [TARGET_GROUP]: "Services", [WEIGHT]: 3 },
  { [SOURCE]: "api_gateway", [SOURCE_GROUP]: "Orchestration", [TARGET]: "logger", [TARGET_GROUP]: "Foundation", [WEIGHT]: 5 },
  { [SOURCE]: "auth", [SOURCE_GROUP]: "Services", [TARGET]: "database", [TARGET_GROUP]: "Services", [WEIGHT]: 4 },
  { [SOURCE]: "auth", [SOURCE_GROUP]: "Services", [TARGET]: "cache", [TARGET_GROUP]: "Services", [WEIGHT]: 3 },
  { [SOURCE]: "auth", [SOURCE_GROUP]: "Services", [TARGET]: "logger", [TARGET_GROUP]: "Foundation", [WEIGHT]: 5 },
  { [SOURCE]: "database", [SOURCE_GROUP]: "Services", [TARGET]: "logger", [TARGET_GROUP]: "Foundation", [WEIGHT]: 5 },
  { [SOURCE]: "database", [SOURCE_GROUP]: "Services", [TARGET]: "config", [TARGET_GROUP]: "Foundation", [WEIGHT]: 2 },
  { [SOURCE]: "cache", [SOURCE_GROUP]: "Services", [TARGET]: "logger", [TARGET_GROUP]: "Foundation", [WEIGHT]: 4 },
  { [SOURCE]: "queue", [SOURCE_GROUP]: "Services", [TARGET]: "logger", [TARGET_GROUP]: "Foundation", [WEIGHT]: 4 },
  { [SOURCE]: "queue", [SOURCE_GROUP]: "Services", [TARGET]: "utils", [TARGET_GROUP]: "Foundation", [WEIGHT]: 3 },
  { [SOURCE]: "logger", [SOURCE_GROUP]: "Foundation", [TARGET]: "utils", [TARGET_GROUP]: "Foundation", [WEIGHT]: 2 },
  { [SOURCE]: "config", [SOURCE_GROUP]: "Foundation", [TARGET]: "utils", [TARGET_GROUP]: "Foundation", [WEIGHT]: 2 },];

// Plot: the layout is computed from the edge list
// Nodes are the distinct modules; tiers are the groups, both in order of appearance.
const groupOf = {};
data.forEach((d) => {
  groupOf[d[SOURCE]] = d[SOURCE_GROUP];
  groupOf[d[TARGET]] = d[TARGET_GROUP];
});
const nodeIds = [...new Set([...data.map((d) => d[SOURCE]), ...data.map((d) => d[TARGET])])];
const tierNames = [...new Set(nodeIds.map((id) => groupOf[id]))];

// In-degree (how many modules import a node) sizes its marker.
const inDegree = {};
data.forEach((d) => {
  inDegree[d[TARGET]] = (inDegree[d[TARGET]] || 0) + 1;
});
const nodeRadius = (id) => 14 + (inDegree[id] || 0) * 3;

const series = tierNames.map((tier, i) => {
  const members = nodeIds.filter((id) => groupOf[id] === tier);
  return {
    name: tier,
    color: t.palette[i],
    data: members.map((id, j) => ({
      id,
      x: i * TIER_GAP,
      y: ((j + 0.5) / members.length) * LAYOUT_HEIGHT,
      name: id,
      marker: { radius: nodeRadius(id), lineColor: t.pageBg, lineWidth: 2 },
      dataLabels: { format: id, y: -(nodeRadius(id) + 10) },
    })),
  };
});

// Edges are composed with the core SVGRenderer, behind the node markers: the
// core `highcharts` bundle has no networkgraph module. A deterministic
// per-edge hash bows each edge slightly and fans the arrowheads out around a
// crowded target's perimeter, so converging paths stay distinguishable.
function edgeHash(fromId, toId) {
  const key = `${fromId}>${toId}`;
  let h = 0;
  for (let i = 0; i < key.length; i++) h = (h * 31 + key.charCodeAt(i)) | 0;
  return h;
}

function drawArrow(renderer, group, x1, y1, cx, cy, x2, y2, color, lineWidth) {
  // The tangent of the quadratic curve at its end runs from the control point
  // to the endpoint; it orients the arrowhead.
  const angle = Math.atan2(y2 - cy, x2 - cx);
  const headLen = 14;
  const headAngle = Math.PI / 7;

  const shaftEndX = x2 - Math.cos(angle) * headLen * 0.6;
  const shaftEndY = y2 - Math.sin(angle) * headLen * 0.6;

  renderer
    .path(["M", x1, y1, "Q", cx, cy, shaftEndX, shaftEndY])
    .attr({ stroke: color, "stroke-width": lineWidth, "stroke-linecap": "round", fill: "none", opacity: 0.7 })
    .add(group);

  const p1x = x2 - Math.cos(angle - headAngle) * headLen;
  const p1y = y2 - Math.sin(angle - headAngle) * headLen;
  const p2x = x2 - Math.cos(angle + headAngle) * headLen;
  const p2y = y2 - Math.sin(angle + headAngle) * headLen;

  renderer
    .path(["M", x2, y2, "L", p1x, p1y, "L", p2x, p2y, "Z"])
    .attr({ fill: color, stroke: "none", opacity: 0.9 })
    .add(group);
}

Highcharts.chart("container", {
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load() {
        const c = this;
        const group = c.renderer.g("edges").attr({ zIndex: 1 }).add();
        const edgesSeen = data.filter((d) => c.get(d[SOURCE]) && c.get(d[TARGET]));
        const incomingTotal = {};
        edgesSeen.forEach((d) => {
          incomingTotal[d[TARGET]] = (incomingTotal[d[TARGET]] || 0) + 1;
        });
        const incomingSeen = {};

        edgesSeen.forEach((d) => {
          const from = c.get(d[SOURCE]);
          const to = c.get(d[TARGET]);
          const sx = c.plotLeft + from.plotX;
          const sy = c.plotTop + from.plotY;
          const tx = c.plotLeft + to.plotX;
          const ty = c.plotTop + to.plotY;

          const dist = Math.hypot(tx - sx, ty - sy) || 1;
          const ux = (tx - sx) / dist;
          const uy = (ty - sy) / dist;

          // Fan incoming arrows around the target's perimeter instead of
          // landing them all on one point.
          const total = incomingTotal[d[TARGET]];
          const seen = incomingSeen[d[TARGET]] || 0;
          incomingSeen[d[TARGET]] = seen + 1;
          const spread = Math.min(0.7, (total - 1) * 0.16);
          const fanOffset = total > 1 ? -spread / 2 + (spread / (total - 1)) * seen : 0;
          const angleAtTarget = Math.atan2(sy - ty, sx - tx) + fanOffset;

          const rFrom = from.marker.radius + 2;
          const rTo = to.marker.radius + 4;
          const x1 = sx + ux * rFrom;
          const y1 = sy + uy * rFrom;
          const x2 = tx + Math.cos(angleAtTarget) * rTo;
          const y2 = ty + Math.sin(angleAtTarget) * rTo;

          const curve = (Math.abs(edgeHash(d[SOURCE], d[TARGET])) % 14) - 7;
          const midX = (x1 + x2) / 2 - uy * curve;
          const midY = (y1 + y2) / 2 + ux * curve;

          // Edge thickness encodes the weight by one rule.
          const lineWidth = 1 + (d[WEIGHT] ?? 1) * 0.6;
          drawArrow(c.renderer, group, x1, y1, midX, midY, x2, y2, t.inkSoft, lineWidth);
        });

        c.series.forEach((s) => s.group.toFront());
        c.series.forEach((s) => s.dataLabelsGroup && s.dataLabelsGroup.toFront());
      },
    },
  },
  credits: { enabled: false },
  title: {
    text: "network-directed · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Module import graph — arrows point from importer to dependency",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -1.5,
    max: (tierNames.length - 1) * TIER_GAP + 1.5,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: -0.3,
    max: LAYOUT_HEIGHT + 0.3,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
      dataLabels: {
        enabled: true,
        style: { color: t.ink, fontSize: "14px", fontWeight: "normal", textOutline: "none" },
      },
    },
  },
  series,
});
