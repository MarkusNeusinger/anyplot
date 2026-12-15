// anyplot.ai
// network-force-directed: Force-Directed Graph
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24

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
let lcgState = 42;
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
const gravity = 0.09; // pull-to-center so loosely-connected nodes don't drift too far
const bound = FIELD * 0.38; // hard wall — keeps a single weak leaf from stretching the frame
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

  // Apply capped displacement, cooling the temperature over time, then clamp
  // to a hard boundary so no single weakly-attached node can stretch the frame.
  for (let i = 0; i < nodeCount; i += 1) {
    const dist = Math.sqrt(disp[i].x ** 2 + disp[i].y ** 2) || 0.01;
    const capped = Math.min(dist, temperature);
    positions[i].x = Math.max(-bound, Math.min(bound, positions[i].x + (disp[i].x / dist) * capped));
    positions[i].y = Math.max(-bound, Math.min(bound, positions[i].y + (disp[i].y / dist) * capped));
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

const extent = Math.max(...positions.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y)))) * 1.08;

const maxDegree = Math.max(...degree);
const hubThreshold = 6;

// Chart -------------------------------------------------------------
const edgeSeriesData = [];
edges.forEach(([a, b]) => {
  edgeSeriesData.push({ x: positions[a].x, y: positions[a].y });
  edgeSeriesData.push({ x: positions[b].x, y: positions[b].y });
  edgeSeriesData.push(null);
});

// Radial gradient fill (light-to-brand-green) gives every node a subtle 3D
// lift; hub nodes additionally get a heavier, ink-colored stroke so degree
// reads through both size AND a second visual channel.
const nodeFill = {
  radialGradient: { cx: 0.35, cy: 0.35, r: 0.75 },
  stops: [
    [0, Highcharts.color(t.palette[0]).brighten(0.3).get()],
    [1, t.palette[0]],
  ],
};

const nodeSeriesData = nodeIds.map((id, i) => {
  const isHub = degree[i] >= hubThreshold;
  const radius = 9 + (degree[i] / maxDegree) * 12;
  return {
    x: positions[i].x,
    y: positions[i].y,
    name: id,
    degree: degree[i],
    marker: {
      symbol: "circle",
      radius,
      fillColor: nodeFill,
      lineColor: isHub ? t.ink : t.pageBg,
      lineWidth: isHub ? 2.5 : 1,
    },
    dataLabels: { enabled: isHub, y: -(radius + 6) },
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
    text: "Software module dependency graph — node size scales with degree",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -extent, max: extent },
  yAxis: { visible: false, min: -extent, max: extent, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    formatter() {
      return this.point.name
        ? `<b>${this.point.name}</b><br/>connections: ${this.point.degree}`
        : false;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    {
      name: "Dependencies",
      type: "line",
      data: edgeSeriesData,
      color: t.grid,
      lineWidth: 1.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      connectNulls: false,
    },
    {
      name: "Modules",
      type: "scatter",
      data: nodeSeriesData,
      color: t.palette[0],
      marker: { symbol: "circle", fillColor: nodeFill, lineColor: t.pageBg, lineWidth: 1 },
      dataLabels: {
        formatter() { return this.point.name; },
        style: { color: t.ink, fontSize: "13px", fontWeight: "500", textOutline: "none" },
        allowOverlap: false,
      },
    },
  ],
});
