// anyplot.ai
// hive-basic: Basic Hive Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group
const WEIGHT = "weight"; // role: weight

// Data: replace this block with your own edges, one object per row.
// A software module dependency network: Interface modules call Utility
// modules, Utility modules call Core, and a few Interface modules call Core
// directly. Only cross-group edges are listed, because a hive plot encodes
// structure between axes.
const data = (() => {
  let seed = 42; // deterministic LCG — Math.random() is not reproducible
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const modules = (group) => Array.from({ length: 10 }, (_, i) => `${group[0]}${i + 1}`);
  const rows = [];
  const connect = (fromGroup, toGroup, count) => {
    const fromNodes = modules(fromGroup);
    const toNodes = modules(toGroup);
    for (let i = 0; i < count; i++) {
      rows.push({
        [SOURCE]: fromNodes[Math.floor(rand() * fromNodes.length)],
        [TARGET]: toNodes[Math.floor(rand() * toNodes.length)],
        [SOURCE_GROUP]: fromGroup,
        [TARGET_GROUP]: toGroup,
        [WEIGHT]: 1 + Math.floor(rand() * 3),
      });
    }
  };
  connect("Interface", "Utility", 24);
  connect("Utility", "Core", 20);
  connect("Interface", "Core", 9);
  return rows;
})();

// Plot: reads only data and the constants above
// Nodes are the distinct values of source and target; a node's degree is the
// number of edges that touch it.
const nodeMap = new Map();
const touch = (name, group) => {
  if (!nodeMap.has(name)) nodeMap.set(name, { name, group, degree: 0 });
  nodeMap.get(name).degree += 1;
};
data.forEach((d) => {
  touch(d[SOURCE], d[SOURCE_GROUP]);
  touch(d[TARGET], d[TARGET_GROUP]);
});
const nodes = [...nodeMap.values()];
const AXES = [...new Set(nodes.map((n) => n.group))].sort();
const maxDegree = Math.max(...nodes.map((n) => n.degree), 1);
const maxWeight = Math.max(...data.map((d) => d[WEIGHT]), 1);

// Edges per axis pair: the busiest pair gets lighter strokes so its
// near-parallel curves stay traceable.
const pairKey = (d) => [d[SOURCE_GROUP], d[TARGET_GROUP]].sort().join("|");
const pairCounts = {};
data.forEach((d) => {
  pairCounts[pairKey(d)] = (pairCounts[pairKey(d)] || 0) + 1;
});
const busiestPairCount = Math.max(...Object.values(pairCounts));

// Hive geometry in plot units: spokes have length 1, axes are 120° apart
// with the first one pointing up. Nodes sit by degree rank on their own axis,
// so equal-degree nodes never collapse onto one point.
const R_MIN = 0.15;
const R_MAX = 0.97;
const axisAngle = (axisIdx) => ((90 - axisIdx * (360 / AXES.length)) * Math.PI) / 180;
const pointAt = (axisIdx, radius) => ({
  x: radius * Math.cos(axisAngle(axisIdx)),
  y: radius * Math.sin(axisAngle(axisIdx)),
});
const position = {};
AXES.forEach((axis, axisIdx) => {
  const onAxis = nodes.filter((n) => n.group === axis).sort((a, b) => a.degree - b.degree || a.name.localeCompare(b.name));
  onAxis.forEach((n, rank) => {
    const radius = onAxis.length > 1 ? R_MIN + (rank / (onAxis.length - 1)) * (R_MAX - R_MIN) : R_MIN;
    position[n.name] = pointAt(axisIdx, radius);
  });
});

// Edges: quadratic curves bowed toward the hub, sampled as line series.
const curve = (p1, p2) => {
  const ctrl = { x: ((p1.x + p2.x) / 2) * 0.65, y: ((p1.y + p2.y) / 2) * 0.65 };
  return Array.from({ length: 21 }, (_, i) => {
    const s = i / 20;
    const u = 1 - s;
    return [u * u * p1.x + 2 * u * s * ctrl.x + s * s * p2.x, u * u * p1.y + 2 * u * s * ctrl.y + s * s * p2.y];
  });
};
const edgeSeries = data.map((d) => {
  const isBusiest = pairCounts[pairKey(d)] === busiestPairCount;
  return {
    type: "line",
    data: curve(position[d[SOURCE]], position[d[TARGET]]),
    color: t.inkSoft,
    lineWidth: (0.6 + 0.9 * (d[WEIGHT] / maxWeight)) * (isBusiest ? 0.8 : 1),
    opacity: isBusiest ? 0.22 : 0.32,
    zIndex: 1,
  };
});

// Axis spokes carry the axis name as a data label at their tip, colored like
// the axis's nodes so it doubles as the key.
const spokeSeries = AXES.map((name, axisIdx) => {
  const tip = pointAt(axisIdx, 1);
  const up = tip.y > 0;
  return {
    type: "line",
    data: [
      [0, 0],
      {
        x: tip.x,
        y: tip.y,
        dataLabels: {
          enabled: true,
          format: name,
          verticalAlign: up ? "bottom" : "top",
          y: up ? -4 : 8,
          style: { color: t.palette[axisIdx % t.palette.length], fontSize: "16px", fontWeight: "600", textOutline: "none" },
        },
      },
    ],
    color: t.inkSoft,
    lineWidth: 2,
    opacity: 0.5,
    zIndex: 0,
  };
});

// Nodes on top of the edges; marker radius also follows degree.
const nodeSeries = AXES.map((axis, axisIdx) => ({
  type: "scatter",
  name: axis,
  color: t.palette[axisIdx % t.palette.length],
  zIndex: 3,
  data: nodes
    .filter((n) => n.group === axis)
    .map((n) => ({
      x: position[n.name].x,
      y: position[n.name].y,
      marker: { radius: 6 + 5 * (n.degree / maxDegree) },
    })),
  marker: { symbol: "circle", lineColor: t.pageBg, lineWidth: 1.5 },
}));

const size = window.ANYPLOT_SIZE;
const margin = [100, 75, size.height - 100 - (size.width - 150), 75]; // square plot area

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin,
  },
  title: {
    text: "hive-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Distance from the center = node degree rank on its axis · line width = edge weight",
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  credits: { enabled: false },
  colors: t.palette,
  plotOptions: {
    series: {
      animation: false,
      clip: false,
      enableMouseTracking: false,
      cropThreshold: Infinity,
      marker: { enabled: false },
      states: { inactive: { enabled: false } },
    },
    scatter: { marker: { enabled: true } },
  },
  // Equal scale on both axes keeps the 120° spacing true.
  xAxis: { visible: false, min: -0.97, max: 0.97, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: -0.74, max: 1.2, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: { enabled: false },
  series: [...spokeSeries, ...edgeSeries, ...nodeSeries],
});
