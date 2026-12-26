// anyplot.ai
// network-force-directed: Force-Directed Graph
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "source";  // role: source
const TARGET = "target";  // role: target

// Data: a software module dependency graph, one row per edge
const data = [
  { [SOURCE]: "api-gateway", [TARGET]: "auth-service" },
  { [SOURCE]: "api-gateway", [TARGET]: "rate-limiter" },
  { [SOURCE]: "api-gateway", [TARGET]: "validation" },
  { [SOURCE]: "api-gateway", [TARGET]: "core-utils" },
  { [SOURCE]: "auth-service", [TARGET]: "db-client" },
  { [SOURCE]: "auth-service", [TARGET]: "cache" },
  { [SOURCE]: "auth-service", [TARGET]: "core-utils" },
  { [SOURCE]: "auth-service", [TARGET]: "logger" },
  { [SOURCE]: "rate-limiter", [TARGET]: "cache" },
  { [SOURCE]: "rate-limiter", [TARGET]: "config" },
  { [SOURCE]: "validation", [TARGET]: "core-utils" },
  { [SOURCE]: "user-service", [TARGET]: "db-client" },
  { [SOURCE]: "user-service", [TARGET]: "cache" },
  { [SOURCE]: "user-service", [TARGET]: "validation" },
  { [SOURCE]: "user-service", [TARGET]: "logger" },
  { [SOURCE]: "user-service", [TARGET]: "core-utils" },
  { [SOURCE]: "billing-service", [TARGET]: "db-client" },
  { [SOURCE]: "billing-service", [TARGET]: "payment-processor" },
  { [SOURCE]: "billing-service", [TARGET]: "notification-service" },
  { [SOURCE]: "billing-service", [TARGET]: "logger" },
  { [SOURCE]: "billing-service", [TARGET]: "core-utils" },
  { [SOURCE]: "payment-processor", [TARGET]: "db-client" },
  { [SOURCE]: "payment-processor", [TARGET]: "logger" },
  { [SOURCE]: "payment-processor", [TARGET]: "config" },
  { [SOURCE]: "order-service", [TARGET]: "db-client" },
  { [SOURCE]: "order-service", [TARGET]: "inventory-service" },
  { [SOURCE]: "order-service", [TARGET]: "notification-service" },
  { [SOURCE]: "order-service", [TARGET]: "user-service" },
  { [SOURCE]: "order-service", [TARGET]: "logger" },
  { [SOURCE]: "inventory-service", [TARGET]: "db-client" },
  { [SOURCE]: "inventory-service", [TARGET]: "cache" },
  { [SOURCE]: "inventory-service", [TARGET]: "logger" },
  { [SOURCE]: "notification-service", [TARGET]: "config" },
  { [SOURCE]: "notification-service", [TARGET]: "logger" },
  { [SOURCE]: "db-client", [TARGET]: "query-builder" },
  { [SOURCE]: "db-client", [TARGET]: "migration-runner" },
  { [SOURCE]: "db-client", [TARGET]: "config" },
  { [SOURCE]: "db-client", [TARGET]: "logger" },
  { [SOURCE]: "cache", [TARGET]: "config" },
  { [SOURCE]: "cache", [TARGET]: "logger" },
  { [SOURCE]: "query-builder", [TARGET]: "core-utils" },
  { [SOURCE]: "migration-runner", [TARGET]: "logger" },
  { [SOURCE]: "ui-components", [TARGET]: "theme-engine" },
  { [SOURCE]: "ui-components", [TARGET]: "state-store" },
  { [SOURCE]: "ui-components", [TARGET]: "logger" },
  { [SOURCE]: "theme-engine", [TARGET]: "config" },
  { [SOURCE]: "router", [TARGET]: "state-store" },
  { [SOURCE]: "router", [TARGET]: "api-gateway" },
  { [SOURCE]: "form-validator", [TARGET]: "ui-components" },
  { [SOURCE]: "form-validator", [TARGET]: "validation" },
  { [SOURCE]: "state-store", [TARGET]: "core-utils" },
  { [SOURCE]: "metrics-collector", [TARGET]: "logger" },
  { [SOURCE]: "metrics-collector", [TARGET]: "config" },
  { [SOURCE]: "health-check", [TARGET]: "logger" },
  { [SOURCE]: "health-check", [TARGET]: "db-client" },
  { [SOURCE]: "health-check", [TARGET]: "cache" },
];

// Plot: layout and chart read only data and the constants above
// --- Force-directed layout (Fruchterman-Reingold), computed in-memory ------
// Highcharts core has no networkgraph module, so the physics simulation runs
// here and the result is plotted as plain scatter points + line segments.
let lcgState = 586;
const nextRandom = () => {
  lcgState = (lcgState * 1103515245 + 12345) & 0x7fffffff;
  return lcgState / 0x7fffffff;
};

const nodeIds = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const nodeCount = nodeIds.length;
const indexById = new Map(nodeIds.map((id, i) => [id, i]));
const edges = data.map((d) => [indexById.get(d[SOURCE]), indexById.get(d[TARGET])]);
const degree = new Array(nodeCount).fill(0);
edges.forEach(([a, b]) => { degree[a] += 1; degree[b] += 1; });

const FIELD = 100;
const positions = nodeIds.map(() => ({
  x: nextRandom() * FIELD - FIELD / 2,
  y: nextRandom() * FIELD - FIELD / 2,
}));

const k = 0.75 * Math.sqrt((FIELD * FIELD) / nodeCount);
const gravity = 0.12; // pull-to-center so loosely-connected nodes don't drift too far
const iterations = 500;
let temperature = FIELD / 10;

for (let iter = 0; iter < iterations; iter += 1) {
  const disp = positions.map(() => ({ x: 0, y: 0 }));

  // Repulsive force between every pair of nodes.
  for (let i = 0; i < nodeCount; i += 1) {
    for (let j = i + 1; j < nodeCount; j += 1) {
      let dx = positions[i].x - positions[j].x;
      let dy = positions[i].y - positions[j].y;
      let dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
      const force = (k * k) / dist;
      dx = (dx / dist) * force;
      dy = (dy / dist) * force;
      disp[i].x += dx; disp[i].y += dy;
      disp[j].x -= dx; disp[j].y -= dy;
    }
  }

  // Attractive force along each edge.
  edges.forEach(([a, b]) => {
    let dx = positions[a].x - positions[b].x;
    let dy = positions[a].y - positions[b].y;
    let dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
    const force = (dist * dist) / k;
    dx = (dx / dist) * force;
    dy = (dy / dist) * force;
    disp[a].x -= dx; disp[a].y -= dy;
    disp[b].x += dx; disp[b].y += dy;
  });

  // Weak centering force keeps loosely-connected branches from drifting away.
  for (let i = 0; i < nodeCount; i += 1) {
    disp[i].x -= positions[i].x * gravity;
    disp[i].y -= positions[i].y * gravity;
  }

  // Apply capped displacement, cooling the temperature over time. Nothing but
  // the forces places a node: there is no wall that could line nodes up.
  for (let i = 0; i < nodeCount; i += 1) {
    const dist = Math.sqrt(disp[i].x ** 2 + disp[i].y ** 2) || 0.01;
    const capped = Math.min(dist, temperature);
    positions[i].x += (disp[i].x / dist) * capped;
    positions[i].y += (disp[i].y / dist) * capped;
  }
  temperature *= 0.99;
}

// Center on the bounding-box midpoint (robust to a single peripheral node —
// centering on the mean would let one outlier skew the whole frame), then
// frame both axes to the actual footprint (equal range keeps proportions).
const xs = positions.map((p) => p.x);
const ys = positions.map((p) => p.y);
const centerX = (Math.min(...xs) + Math.max(...xs)) / 2;
const centerY = (Math.min(...ys) + Math.max(...ys)) / 2;
positions.forEach((p) => { p.x -= centerX; p.y -= centerY; });

// Room beyond the outermost node for its radius and the name beside it.
const extent = Math.max(...positions.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y)))) * 1.2;

const maxDegree = Math.max(...degree);

// Chart -------------------------------------------------------------
const edgeSeriesData = [];
edges.forEach(([a, b]) => {
  edgeSeriesData.push({ x: positions[a].x, y: positions[a].y });
  edgeSeriesData.push({ x: positions[b].x, y: positions[b].y });
  edgeSeriesData.push(null);
});

// Neutral gray for the lines: the style guide's adaptive "muted" anchor.
const edgeColor = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

// Flat solid circles, no ring; the name sits beside each node, on the side
// that faces the middle of the picture so it stays inside the frame.
const nodeSeriesData = nodeIds.map((id, i) => {
  const radius = 6 + (degree[i] / maxDegree) * 10;
  // Label side: the one whose text box holds no other node; inward when both do.
  const pxPerUnit = 1100 / (2 * extent);
  const labelWidth = id.length * 7.6 + radius + 8;
  const blocked = (dir) => positions.some((p, j) => {
    if (j === i) return false;
    const dx = (p.x - positions[i].x) * pxPerUnit * dir;
    return dx > 0 && dx < labelWidth + 12 && Math.abs(p.y - positions[i].y) * pxPerUnit < 18;
  });
  const inward = blocked(1) === blocked(-1) ? positions[i].x > 0 : blocked(1);
  return {
    x: positions[i].x,
    y: positions[i].y,
    name: id,
    degree: degree[i],
    marker: { symbol: "circle", radius, fillColor: t.palette[0], lineWidth: 0 },
    dataLabels: { align: inward ? "right" : "left", verticalAlign: "middle", x: inward ? -(radius + 4) : radius + 4, y: 0 },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter", backgroundColor: "transparent", animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "network-force-directed · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Line = dependency between two software modules · node size = number of links",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -extent, max: extent },
  yAxis: { visible: false, min: -extent, max: extent, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    formatter() {
      return this.point.name
        ? `${this.point.name} · ${this.point.degree} ${this.point.degree === 1 ? "link" : "links"}`
        : false;
    },
  },
  // Hovering a node leaves every line at full strength.
  plotOptions: { series: { animation: false, states: { inactive: { opacity: 1 } } } },
  series: [
    {
      name: "Dependencies",
      type: "line",
      data: edgeSeriesData,
      color: edgeColor,
      lineWidth: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
      connectNulls: false,
    },
    {
      name: "Modules",
      type: "scatter",
      data: nodeSeriesData,
      color: t.palette[0],
      marker: { symbol: "circle", fillColor: t.palette[0], lineWidth: 0 },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        formatter() { return this.point.name; },
        style: { color: t.ink, fontSize: "14px", fontWeight: "500", textOutline: `3px ${t.pageBg}` },
      },
    },
  ],
});
