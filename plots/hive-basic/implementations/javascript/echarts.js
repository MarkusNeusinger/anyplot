// anyplot.ai
// hive-basic: Basic Hive Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SOURCE = "source";  // role: source
const TARGET = "target";  // role: target
const SOURCE_GROUP = "source_group";  // role: source_group
const TARGET_GROUP = "target_group";  // role: target_group
const WEIGHT = "weight";  // role: weight

// Data
// A software module dependency network, one row per edge
let seed = 20260905 % 2147483647;
if (seed <= 0) seed += 2147483646;
function rand() {
  seed = (seed * 16807) % 2147483647;
  return (seed - 1) / 2147483646;
}
const core = ["scheduler", "executor", "router", "dispatcher", "orchestrator", "planner",
  "coordinator", "allocator", "balancer", "monitor", "resolver", "validator",
  "session-mgr", "txn-mgr"].map((n) => "core-" + n);
const utility = ["logging", "caching", "config", "metrics", "retry", "serializer",
  "compression", "encryption", "pooling", "throttling", "tracing",
  "formatting", "hashing", "timing"].map((n) => "util-" + n);
const iface = ["rest-api", "graphql-api", "grpc-api", "websocket-api", "cli", "admin-ui",
  "webhook", "event-bus", "plugin-sdk", "sdk-js", "sdk-python",
  "batch-import", "export-api", "health-check"].map((n) => "iface-" + n);
const pick = (list) => list[Math.floor(rand() * list.length)];
const rows = [];
function addEdge(source, sourceGroup, target, targetGroup) {
  rows.push({
    [SOURCE]: source, [TARGET]: target,
    [SOURCE_GROUP]: sourceGroup, [TARGET_GROUP]: targetGroup,
    [WEIGHT]: 1 + Math.floor(rand() * 5),
  });
}
// Core modules depend on 1-2 utility modules and often expose an interface.
core.forEach((c) => {
  const chosen = new Set();
  const utilCount = 1 + Math.floor(rand() * 2);
  while (chosen.size < utilCount) chosen.add(pick(utility));
  chosen.forEach((u) => addEdge(c, "Core", u, "Utility"));
  if (rand() < 0.7) addEdge(c, "Core", pick(iface), "Interface");
});
// Utility modules sometimes back an interface directly.
utility.forEach((u) => {
  if (rand() < 0.55) addEdge(u, "Utility", pick(iface), "Interface");
});
const data = rows;

// Plot
// --- Nodes and radial layout: rank-order nodes on each axis by degree --------
// A node sits on the axis of its group; its distance from the center is its
// degree rank, so the same network always lands in the same place.
const groups = [...new Set(data.flatMap((d) => [d[SOURCE_GROUP], d[TARGET_GROUP]]))];
const nodeMap = new Map();
const touch = (label, group) => {
  if (!nodeMap.has(label)) nodeMap.set(label, { label, axisIdx: groups.indexOf(group), degree: 0 });
  nodeMap.get(label).degree += 1;
};
data.forEach((d) => {
  touch(d[SOURCE], d[SOURCE_GROUP]);
  touch(d[TARGET], d[TARGET_GROUP]);
});
const nodes = [...nodeMap.values()];
const nodesByAxis = groups.map((_, i) => nodes.filter((n) => n.axisIdx === i));
const edges = data.map((d) => ({
  source: nodeMap.get(d[SOURCE]),
  target: nodeMap.get(d[TARGET]),
  weight: d[WEIGHT],
}));
const maxWeight = Math.max(...edges.map((e) => e.weight));

// The axes point up and down-left/down-right, so the reach differs by side:
// size and center the layout from the actual axis geometry.
const AXES = groups.map((label, i) => ({ label, angle: -90 + (i * 360) / groups.length }));
const axisAngleRad = AXES.map((axis) => (axis.angle * Math.PI) / 180);
const sins = axisAngleRad.map(Math.sin);
const coss = axisAngleRad.map(Math.cos);
const topFactor = -Math.min(...sins, 0);
const bottomFactor = Math.max(...sins, 0);
const leftFactor = -Math.min(...coss, 0);
const rightFactor = Math.max(...coss, 0);

const titleClearance = 130;
const legendClearance = 140;
const sideMargin = 150;
const availableHeight = size.height - titleClearance - legendClearance;

const cx = size.width / 2;
const maxRadius = Math.min(
  (size.width - 2 * sideMargin) / (leftFactor + rightFactor),
  availableHeight / (topFactor + bottomFactor),
);
const apexY = titleClearance + (availableHeight - (topFactor + bottomFactor) * maxRadius) / 2;
const cy = apexY + topFactor * maxRadius;
const innerRadius = maxRadius * 0.16;

nodesByAxis.forEach((onAxis, axisIdx) => {
  const ranked = [...onAxis].sort((a, b) => a.degree - b.degree);
  ranked.forEach((node, rank) => {
    const frac = ranked.length > 1 ? rank / (ranked.length - 1) : 0;
    node.radius = innerRadius + frac * (maxRadius - innerRadius);
    node.angle = axisAngleRad[axisIdx];
  });
});

function toXY(radius, angle) {
  return [cx + radius * Math.cos(angle), cy + radius * Math.sin(angle)];
}
function circularMean(a, b) {
  const y = (Math.sin(a) + Math.sin(b)) / 2;
  const x = (Math.cos(a) + Math.cos(b)) / 2;
  return Math.atan2(y, x);
}
function nodeRadius(node) {
  return 7 + node.degree * 1.4;
}

// --- Render: axes, edges (bowed toward center), nodes ------------------------
function renderAxis(params) {
  const axis = AXES[params.dataIndex];
  const angleRad = (axis.angle * Math.PI) / 180;
  const [ex, ey] = toXY(maxRadius, angleRad);
  const [lx, ly] = toXY(maxRadius + 60, angleRad);
  const cosA = Math.cos(angleRad);
  const sinA = Math.sin(angleRad);
  return {
    type: "group",
    children: [
      {
        type: "line",
        shape: { x1: cx, y1: cy, x2: ex, y2: ey },
        style: { stroke: t.grid, lineWidth: 2.5 },
      },
      {
        type: "text",
        x: lx,
        y: ly,
        style: {
          text: axis.label,
          fill: t.ink,
          fontSize: 17,
          fontWeight: 600,
          align: cosA > 0.3 ? "left" : cosA < -0.3 ? "right" : "center",
          verticalAlign: sinA < -0.3 ? "bottom" : sinA > 0.3 ? "top" : "middle",
        },
      },
    ],
  };
}

function renderEdge(params) {
  const edge = edges[params.dataIndex];
  const source = edge.source;
  const target = edge.target;
  const [x1, y1] = toXY(source.radius, source.angle);
  const [x2, y2] = toXY(target.radius, target.angle);
  const midAngle = circularMean(source.angle, target.angle);
  const midRadius = Math.min(source.radius, target.radius) * 0.35;
  const [cpx, cpy] = toXY(midRadius, midAngle);
  return {
    type: "bezierCurve",
    shape: { x1, y1, x2, y2, cpx1: cpx, cpy1: cpy },
    style: {
      stroke: t.palette[source.axisIdx],
      fill: "none",
      lineWidth: 1 + (edge.weight / maxWeight) * 2,
      opacity: 0.2 + (edge.weight / maxWeight) * 0.35,
    },
  };
}

function renderNode(params) {
  const node = nodes[params.dataIndex];
  const [x, y] = toXY(node.radius, node.angle);
  return {
    type: "circle",
    shape: { cx: x, cy: y, r: nodeRadius(node) },
    style: { fill: t.palette[node.axisIdx], stroke: t.pageBg, lineWidth: 2 },
  };
}

// --- Legend ------------------------------------------------------------------
const legendItemWidth = 260;
const legendY = size.height - 46;
const legendStartX = cx - (AXES.length * legendItemWidth) / 2;
const legend = AXES.map((axis, i) => ({
  type: "group",
  left: legendStartX + i * legendItemWidth,
  top: legendY,
  children: [
    { type: "circle", shape: { cx: 8, cy: 8, r: 8 }, style: { fill: t.palette[i] } },
    {
      type: "text",
      x: 24,
      y: 8,
      style: { text: `${axis.label} modules`, fill: t.inkSoft, fontSize: 17, verticalAlign: "middle" },
    },
  ],
}));

// --- Init + option ------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "hive-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22 },
    subtext: "Distance from the center = number of connections (degree)",
    subtextStyle: { color: t.inkSoft, fontSize: 17 },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
  },
  graphic: legend,
  series: [
    {
      type: "custom",
      coordinateSystem: "none",
      renderItem: renderAxis,
      data: AXES.map((_, i) => i),
      silent: true,
      z: 1,
    },
    {
      type: "custom",
      coordinateSystem: "none",
      renderItem: renderEdge,
      data: edges.map((_, i) => i),
      z: 2,
      tooltip: {
        formatter: (params) => {
          const edge = edges[params.dataIndex];
          return `${edge.source.label} → ${edge.target.label}<br/>Weight: ${edge.weight}`;
        },
      },
    },
    {
      type: "custom",
      coordinateSystem: "none",
      renderItem: renderNode,
      data: nodes.map((_, i) => i),
      z: 3,
      tooltip: {
        formatter: (params) => {
          const node = nodes[params.dataIndex];
          return `${node.label}<br/>Group: ${AXES[node.axisIdx].label}<br/>Connections: ${node.degree}`;
        },
      },
    },
  ],
});
