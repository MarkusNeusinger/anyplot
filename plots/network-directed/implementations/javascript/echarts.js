// anyplot.ai
// network-directed: Directed Network Graph
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "source";  // role: source
const TARGET = "target";  // role: target
const WEIGHT = "weight";  // role: weight
const SOURCE_GROUP = "source_group";  // role: source_group
const TARGET_GROUP = "target_group";  // role: target_group

// Data: internal module dependency graph, one row per edge (arrow = "imports").
// State Store <-> UI Components is a circular dependency, the kind of
// accidental cycle this graph type is meant to surface.
const data = [
  { [SOURCE]: "App Shell", [TARGET]: "Router", [WEIGHT]: 5, [SOURCE_GROUP]: "Core", [TARGET_GROUP]: "Core" },
  { [SOURCE]: "Router", [TARGET]: "Auth Service", [WEIGHT]: 6, [SOURCE_GROUP]: "Core", [TARGET_GROUP]: "Service layer" },
  { [SOURCE]: "UI Components", [TARGET]: "State Store", [WEIGHT]: 7, [SOURCE_GROUP]: "UI layer", [TARGET_GROUP]: "UI layer" },
  { [SOURCE]: "App Shell", [TARGET]: "Config", [WEIGHT]: 2, [SOURCE_GROUP]: "Core", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "Router", [TARGET]: "API Gateway", [WEIGHT]: 7, [SOURCE_GROUP]: "Core", [TARGET_GROUP]: "Service layer" },
  { [SOURCE]: "Middleware", [TARGET]: "Logger", [WEIGHT]: 3, [SOURCE_GROUP]: "Core", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "Middleware", [TARGET]: "Validator", [WEIGHT]: 4, [SOURCE_GROUP]: "Core", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "Scheduler", [TARGET]: "API Gateway", [WEIGHT]: 3, [SOURCE_GROUP]: "Core", [TARGET_GROUP]: "Service layer" },
  { [SOURCE]: "Scheduler", [TARGET]: "Logger", [WEIGHT]: 2, [SOURCE_GROUP]: "Core", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "Auth Service", [TARGET]: "Database", [WEIGHT]: 8, [SOURCE_GROUP]: "Service layer", [TARGET_GROUP]: "Service layer" },
  { [SOURCE]: "Auth Service", [TARGET]: "Logger", [WEIGHT]: 3, [SOURCE_GROUP]: "Service layer", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "API Gateway", [TARGET]: "Database", [WEIGHT]: 9, [SOURCE_GROUP]: "Service layer", [TARGET_GROUP]: "Service layer" },
  { [SOURCE]: "API Gateway", [TARGET]: "Cache", [WEIGHT]: 6, [SOURCE_GROUP]: "Service layer", [TARGET_GROUP]: "Service layer" },
  { [SOURCE]: "API Gateway", [TARGET]: "Validator", [WEIGHT]: 4, [SOURCE_GROUP]: "Service layer", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "Database", [TARGET]: "Logger", [WEIGHT]: 2, [SOURCE_GROUP]: "Service layer", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "Cache", [TARGET]: "Logger", [WEIGHT]: 2, [SOURCE_GROUP]: "Service layer", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "State Store", [TARGET]: "API Gateway", [WEIGHT]: 8, [SOURCE_GROUP]: "UI layer", [TARGET_GROUP]: "Service layer" },
  { [SOURCE]: "State Store", [TARGET]: "Auth Service", [WEIGHT]: 5, [SOURCE_GROUP]: "UI layer", [TARGET_GROUP]: "Service layer" },
  { [SOURCE]: "Validator", [TARGET]: "Utils", [WEIGHT]: 3, [SOURCE_GROUP]: "Shared utilities", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "Config", [TARGET]: "Logger", [WEIGHT]: 2, [SOURCE_GROUP]: "Shared utilities", [TARGET_GROUP]: "Shared utilities" },
  { [SOURCE]: "State Store", [TARGET]: "UI Components", [WEIGHT]: 2, [SOURCE_GROUP]: "UI layer", [TARGET_GROUP]: "UI layer" },
];

// Plot: reads only data and the constants above
const groupOf = {};
const degree = {};
data.forEach((d) => {
  groupOf[d[SOURCE]] = d[SOURCE_GROUP];
  groupOf[d[TARGET]] = d[TARGET_GROUP];
  degree[d[SOURCE]] = (degree[d[SOURCE]] ?? 0) + 1;
  degree[d[TARGET]] = (degree[d[TARGET]] ?? 0) + 1;
});
const groups = [...new Set(data.flatMap((d) => [d[SOURCE_GROUP], d[TARGET_GROUP]]))];
// Nodes sit around the circle layer by layer, in order of appearance.
const names = Object.keys(groupOf).sort((a, b) => groups.indexOf(groupOf[a]) - groups.indexOf(groupOf[b]));
const maxWeight = Math.max(...data.map((d) => d[WEIGHT]));

const nodes = names.map((name) => ({
  name,
  category: groups.indexOf(groupOf[name]),
  symbolSize: 26 + degree[name] * 5,
  label: { color: t.ink },
}));

// Heavier edges get a thicker stroke; the heaviest stand out in opacity too.
const edges = data.map((d) => ({
  source: d[SOURCE],
  target: d[TARGET],
  lineStyle: { width: 1 + d[WEIGHT] / 2.2, opacity: d[WEIGHT] >= maxWeight - 1 ? 0.85 : 0.5 },
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "network-directed · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: groups,
    bottom: 14,
    left: "center",
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  series: [
    {
      type: "graph",
      layout: "circular",
      circular: { rotateLabel: true },
      left: 190,
      right: 190,
      top: 150,
      bottom: 200,
      categories: groups.map((name) => ({ name })),
      data: nodes,
      edges,
      roam: false,
      edgeSymbol: ["none", "arrow"],
      edgeSymbolSize: [0, 14],
      label: { show: true, position: "right", fontSize: 15 },
      lineStyle: { color: t.inkSoft, curveness: 0.2 },
      emphasis: { disabled: true },
    },
  ],
});
