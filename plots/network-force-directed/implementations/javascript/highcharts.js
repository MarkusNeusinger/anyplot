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
// Highcharts core has no networkgraph module, so the force simulation runs
// here and the result is plotted as plain scatter points + line segments.
// All geometry below is in CSS pixels of the plot area (y grows downward),
// so labels, nodes and lines can be checked against each other exactly.
const PLOT_W = 1170;
const PLOT_H = 1090;
const LABEL_FONT = 13;
const LABEL_H = 17;

const nodeIds = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const nodeCount = nodeIds.length;
const indexById = new Map(nodeIds.map((id, i) => [id, i]));
const edges = data.map((d) => [indexById.get(d[SOURCE]), indexById.get(d[TARGET])]);
const degree = new Array(nodeCount).fill(0);
edges.forEach(([a, b]) => { degree[a] += 1; degree[b] += 1; });
const maxDegree = Math.max(...degree);
const radii = degree.map((g) => 6 + 12 * Math.sqrt(g / maxDegree));

// Fruchterman-Reingold with a seeded generator; no walls, the forces alone place the nodes.
const FIELD = 100;
const spring = 0.75 * Math.sqrt((FIELD * FIELD) / nodeCount);
const simulate = (seed) => {
  let state = seed;
  const random = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const p = nodeIds.map(() => ({ x: random() * FIELD - FIELD / 2, y: random() * FIELD - FIELD / 2 }));
  let temperature = FIELD / 10;
  for (let iter = 0; iter < 400; iter += 1) {
    const disp = p.map(() => ({ x: 0, y: 0 }));
    for (let i = 0; i < nodeCount; i += 1) {
      for (let j = i + 1; j < nodeCount; j += 1) {
        const dx = p[i].x - p[j].x;
        const dy = p[i].y - p[j].y;
        const dist = Math.hypot(dx, dy) || 0.01;
        const force = (spring * spring) / dist / dist;
        disp[i].x += dx * force; disp[i].y += dy * force;
        disp[j].x -= dx * force; disp[j].y -= dy * force;
      }
    }
    edges.forEach(([a, b]) => {
      const dx = p[a].x - p[b].x;
      const dy = p[a].y - p[b].y;
      const dist = Math.hypot(dx, dy) || 0.01;
      const force = dist / spring;
      disp[a].x -= dx * force; disp[a].y -= dy * force;
      disp[b].x += dx * force; disp[b].y += dy * force;
    });
    for (let i = 0; i < nodeCount; i += 1) {
      disp[i].x -= p[i].x * 0.09;
      disp[i].y -= p[i].y * 0.09;
      const dist = Math.hypot(disp[i].x, disp[i].y) || 0.01;
      const step = Math.min(dist, temperature);
      p[i].x += (disp[i].x / dist) * step;
      p[i].y += (disp[i].y / dist) * step;
    }
    temperature *= 0.99;
  }
  return p;
};

// Scale a layout uniformly so the network fills the plot area (room kept for the names).
const PAD_X = 120;
const PAD_Y = 40;
const fit = (p) => {
  const xs = p.map((q) => q.x);
  const ys = p.map((q) => q.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const scale = Math.min(
    (PLOT_W - 2 * PAD_X) / (x1 - x0 || 1),
    (PLOT_H - 2 * PAD_Y) / (y1 - y0 || 1),
    260 / spring,
  );
  return p.map((q) => ({
    x: PLOT_W / 2 + (q.x - (x0 + x1) / 2) * scale,
    y: PLOT_H / 2 + (q.y - (y0 + y1) / 2) * scale,
  }));
};

// Distance from a point to a segment, and whether two segments cross.
const pointSegment = (q, a, b) => {
  const vx = b.x - a.x;
  const vy = b.y - a.y;
  const f = Math.max(0, Math.min(1, ((q.x - a.x) * vx + (q.y - a.y) * vy) / (vx * vx + vy * vy || 1)));
  return Math.hypot(q.x - a.x - f * vx, q.y - a.y - f * vy);
};
const turn = (a, b, c) => Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x));
const crosses = (a, b, c, d) => turn(a, b, c) !== turn(a, b, d) && turn(c, d, a) !== turn(c, d, b);

// Try several seeds; keep the layout where no line passes behind a node it does not join,
// nodes keep their distance, and the fewest lines cross.
let positions = null;
let bestScore = Infinity;
const seedCount = Math.max(4, Math.min(400, Math.floor(5e7 / (200 * nodeCount * nodeCount + edges.length ** 2))));
for (let seed = 1; seed <= seedCount; seed += 1) {
  const raw = simulate(seed);
  const p = fit(raw);
  const spanX = Math.max(...p.map((q) => q.x)) - Math.min(...p.map((q) => q.x));
  const spanY = Math.max(...p.map((q) => q.y)) - Math.min(...p.map((q) => q.y));
  // A layout as tall as it is wide fills the square canvas.
  let score = 600 * (1 - Math.min(spanX / (PLOT_W - 2 * PAD_X), spanY / (PLOT_H - 2 * PAD_Y)));
  edges.forEach(([a, b]) => {
    for (let n = 0; n < nodeCount; n += 1) {
      if (n !== a && n !== b && pointSegment(p[n], p[a], p[b]) < radii[n] + 9) score += 1000;
    }
  });
  for (let i = 0; i < nodeCount; i += 1) {
    for (let j = i + 1; j < nodeCount; j += 1) {
      if (Math.hypot(p[i].x - p[j].x, p[i].y - p[j].y) < radii[i] + radii[j] + 40) score += 1000;
    }
  }
  for (let i = 0; i < edges.length; i += 1) {
    for (let j = i + 1; j < edges.length; j += 1) {
      const [a, b] = edges[i];
      const [c, d] = edges[j];
      if (a !== c && a !== d && b !== c && b !== d && crosses(p[a], p[b], p[c], p[d])) score += 1;
    }
  }
  if (score < bestScore) { bestScore = score; positions = p; }
}

// Names: one beside every node, placed by trying positions around it and keeping the one
// that clears all nodes and the other names, stays inside the plot and crosses fewest lines.
const measure = document.createElement("canvas").getContext("2d");
measure.font = `500 ${LABEL_FONT}px ${getComputedStyle(document.body).fontFamily}`;
const boxes = nodeIds.map((id) => ({ w: measure.measureText(id).width + 6, h: LABEL_H }));
const placed = new Array(nodeCount).fill(null);
const candidates = (i) => {
  const out = [];
  [4, 10, 20, 34, 52].forEach((gap) => {
    [0, 180, 315, 45, 270, 90, 225, 135].forEach((deg, order) => {
      const ux = Math.cos((deg * Math.PI) / 180);
      const uy = Math.sin((deg * Math.PI) / 180);
      const cx = positions[i].x + ux * (radii[i] + gap) + (Math.abs(ux) > 0.35 ? Math.sign(ux) * boxes[i].w / 2 : 0);
      const cy = positions[i].y + uy * (radii[i] + gap) + (Math.abs(uy) > 0.35 ? Math.sign(uy) * boxes[i].h / 2 : 0);
      out.push({ cx, cy, penalty: gap * 1.2 + order * 0.6 });
    });
  });
  return out;
};
const rectOf = (c, i, pad) => ({
  x0: c.cx - boxes[i].w / 2 - pad, x1: c.cx + boxes[i].w / 2 + pad,
  y0: c.cy - boxes[i].h / 2 - pad, y1: c.cy + boxes[i].h / 2 + pad,
});
const hitsCircle = (r, q, radius) => {
  const nx = Math.max(r.x0, Math.min(q.x, r.x1));
  const ny = Math.max(r.y0, Math.min(q.y, r.y1));
  return Math.hypot(q.x - nx, q.y - ny) < radius;
};
const hitsRects = (r, s) => r.x0 < s.x1 && s.x0 < r.x1 && r.y0 < s.y1 && s.y0 < r.y1;
const hitsSegment = (r, a, b) => {
  let [lo, hi] = [0, 1];
  const d = [b.x - a.x, b.y - a.y];
  const checks = [[-d[0], a.x - r.x0], [d[0], r.x1 - a.x], [-d[1], a.y - r.y0], [d[1], r.y1 - a.y]];
  return checks.every(([pp, qq]) => {
    if (pp === 0) return qq >= 0;
    const f = qq / pp;
    if (pp < 0) lo = Math.max(lo, f); else hi = Math.min(hi, f);
    return lo <= hi;
  });
};
const cost = (c, i) => {
  const r = rectOf(c, i, 2);
  let total = c.penalty;
  if (r.x0 < 4 || r.y0 < 4 || r.x1 > PLOT_W - 4 || r.y1 > PLOT_H - 4) total += 5000;
  const own = Math.hypot(c.cx - positions[i].x, c.cy - positions[i].y);
  for (let n = 0; n < nodeCount; n += 1) {
    if (hitsCircle(r, positions[n], radii[n] + 3)) total += 5000;
    // A name must read as belonging to its own node: no other node may be nearer to it.
    if (n !== i && Math.hypot(c.cx - positions[n].x, c.cy - positions[n].y) - radii[n] < own - radii[i] + 6) total += 20;
    if (n !== i && placed[n] && hitsRects(rectOf(placed[n], n, 3), rectOf(c, i, 3))) total += 5000;
  }
  edges.forEach(([a, b]) => { if (hitsSegment(r, positions[a], positions[b])) total += 3; });
  return total;
};
const order = nodeIds.map((_, i) => i).sort((a, b) => degree[b] - degree[a]);
for (let pass = 0; pass < 6; pass += 1) {
  order.forEach((i) => {
    placed[i] = null;
    placed[i] = candidates(i).reduce((best, c) => (cost(c, i) < cost(best, i) ? c : best));
  });
}

// Chart -------------------------------------------------------------
const edgeSeriesData = [];
edges.forEach(([a, b]) => {
  edgeSeriesData.push({ x: positions[a].x, y: positions[a].y });
  edgeSeriesData.push({ x: positions[b].x, y: positions[b].y });
  edgeSeriesData.push(null);
});

const EDGE_COLOR = t.theme === "dark" ? "#7E7D76" : "#8A8982";

const nodeSeriesData = nodeIds.map((id, i) => ({
  x: positions[i].x,
  y: positions[i].y,
  name: id,
  degree: degree[i],
  marker: { radius: radii[i] },
}));

const labelSeriesData = nodeIds.map((id, i) => ({ x: placed[i].cx, y: placed[i].cy, name: id }));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter", backgroundColor: "transparent", animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 90, marginRight: 15, marginBottom: 15, marginLeft: 15,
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
  xAxis: { visible: false, min: 0, max: PLOT_W, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: {
    visible: false, min: 0, max: PLOT_H, reversed: true, title: { text: null },
    startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0,
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      return `${this.point.name} · ${this.point.degree} ${this.point.degree === 1 ? "link" : "links"}`;
    },
  },
  plotOptions: { series: { animation: false, states: { inactive: { enabled: false } } } },
  series: [
    {
      name: "Dependencies",
      type: "line",
      data: edgeSeriesData,
      color: EDGE_COLOR,
      lineWidth: 1.6,
      marker: { enabled: false },
      enableMouseTracking: false,
      connectNulls: false,
    },
    {
      name: "Modules",
      type: "scatter",
      data: nodeSeriesData,
      color: t.palette[0],
      marker: {
        symbol: "circle", fillColor: t.palette[0], lineWidth: 0,
        states: { hover: { radiusPlus: 0, lineWidthPlus: 0, fillColor: t.palette[0] } },
      },
      states: { hover: { halo: { size: 0 } } },
    },
    {
      name: "Names",
      type: "scatter",
      data: labelSeriesData,
      marker: { enabled: false },
      enableMouseTracking: false,
      clip: false,
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        align: "center",
        verticalAlign: "middle",
        y: 0,
        formatter() { return this.point.name; },
        style: {
          color: t.ink, fontSize: `${LABEL_FONT}px`, fontWeight: "500",
          textOutline: `3px ${t.pageBg}`,
        },
      },
    },
  ],
});
