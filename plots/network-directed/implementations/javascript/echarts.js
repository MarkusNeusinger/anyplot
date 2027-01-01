// anyplot.ai
// network-directed: Directed Network Graph
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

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
// In a two-way pair the heavier direction runs nearly straight and the lighter one keeps the curve,
// so both arrowheads can be told apart.
const weightOf = new Map(data.map((d) => [`${d[SOURCE]}|${d[TARGET]}`, d[WEIGHT]]));
const edges = data.map((d) => {
  const back = weightOf.get(`${d[TARGET]}|${d[SOURCE]}`);
  const straight = back !== undefined && d[WEIGHT] > back;
  return {
    source: d[SOURCE],
    target: d[TARGET],
    value: d[WEIGHT],
    lineStyle: { width: 1 + d[WEIGHT] / 2.2, opacity: d[WEIGHT] >= maxWeight - 1 ? 0.85 : 0.5, curveness: straight ? 0 : 0.2 },
  };
});

const weights = data.map((d) => d[WEIGHT]);
const links = names.map((n) => degree[n]);
const subtitle =
  "Arrows run from importer to imported module · " +
  `thicker, stronger line: more imports (${Math.min(...weights)} to ${Math.max(...weights)}) · ` +
  `larger node: more links (${Math.min(...links)} to ${Math.max(...links)})`;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "network-directed · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
    subtext: subtitle,
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
    itemGap: 10,
  },
  tooltip: {
    trigger: "item",
    confine: true,
    formatter: (p) =>
      p.dataType === "edge"
        ? `${p.data.source} imports ${p.data.target}<br/>${p.data.value} imports`
        : `${p.name}<br/>${degree[p.name]} links · ${groupOf[p.name]}`,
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
      top: 175,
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
