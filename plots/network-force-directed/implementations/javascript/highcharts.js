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
// Highcharts core has no networkgraph module, so a Fruchterman-Reingold layout
// runs here and the result is plotted as one line series plus one scatter series.
const CHART_W = window.ANYPLOT_SIZE.width;
const CHART_H = window.ANYPLOT_SIZE.height;
const MARGIN = { top: 84, right: 24, bottom: 24, left: 24 };
const PLOT_W = CHART_W - MARGIN.left - MARGIN.right;
const PLOT_H = CHART_H - MARGIN.top - MARGIN.bottom;
const EDGE_GAP = 12; // free pixels between a node and a line it does not join
const MIN_SPACING = 40; // closest two node centers may come
const MAX_ROUNDS = 400;

// Seeded generator: the same layout on every run
const makeLcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};

// Nodes and links: a pair listed twice is one link, a row without both ends is skipped
const rows = data.filter((d) => d[SOURCE] != null && d[TARGET] != null && d[SOURCE] !== d[TARGET]);
const nodeIds = [...new Set(rows.flatMap((d) => [String(d[SOURCE]), String(d[TARGET])]))];
const nodeCount = nodeIds.length;
const indexById = new Map(nodeIds.map((id, i) => [id, i]));
const edges = [...new Map(rows.map((d) => {
  const [a, b] = [indexById.get(String(d[SOURCE])), indexById.get(String(d[TARGET]))].sort((p, q) => p - q);
  return [`${a}-${b}`, [a, b]];
})).values()];
const degree = new Array(nodeCount).fill(0);
edges.forEach(([a, b]) => { degree[a] += 1; degree[b] += 1; });
const maxDegree = Math.max(1, ...degree);
const radius = degree.map((g) => 8 + 14 * Math.sqrt(g / maxDegree));

// Forces only: repulsion between all pairs, springs along links, a weak pull to the middle
const forceLayout = (seed) => {
  const rand = makeLcg(seed);
  const pos = nodeIds.map(() => ({ x: rand() * 100 - 50, y: rand() * 100 - 50 }));
  const k = 0.75 * Math.sqrt(10000 / nodeCount);
  let temperature = 10;
  for (let iter = 0; iter < 400; iter += 1) {
    const disp = pos.map(() => ({ x: 0, y: 0 }));
    for (let i = 0; i < nodeCount; i += 1) {
      for (let j = i + 1; j < nodeCount; j += 1) {
        const dx = pos[i].x - pos[j].x;
        const dy = pos[i].y - pos[j].y;
        const dist = Math.hypot(dx, dy) || 0.01;
        const f = (k * k) / dist / dist;
        disp[i].x += dx * f; disp[i].y += dy * f;
        disp[j].x -= dx * f; disp[j].y -= dy * f;
      }
    }
    edges.forEach(([a, b]) => {
      const dx = pos[a].x - pos[b].x;
      const dy = pos[a].y - pos[b].y;
      const f = Math.hypot(dx, dy) / k;
      disp[a].x -= dx * f; disp[a].y -= dy * f;
      disp[b].x += dx * f; disp[b].y += dy * f;
    });
    for (let i = 0; i < nodeCount; i += 1) {
      disp[i].x -= pos[i].x * 0.08;
      disp[i].y -= pos[i].y * 0.08;
      const dist = Math.hypot(disp[i].x, disp[i].y) || 0.01;
      const step = Math.min(dist, temperature);
      pos[i].x += (disp[i].x / dist) * step;
      pos[i].y += (disp[i].y / dist) * step;
    }
    temperature *= 0.985;
  }
  return pos;
};

// Scale the layout uniformly so it fills the plot area, in pixels
const fitToCanvas = (pos) => {
  const xs = pos.map((p) => p.x);
  const ys = pos.map((p) => p.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const padX = 110;
  const padY = 70;
  const scale = Math.min((PLOT_W - 2 * padX) / (x1 - x0 || 1), (PLOT_H - 2 * padY) / (y1 - y0 || 1));
  return pos.map((p) => ({
    x: PLOT_W / 2 + (p.x - (x0 + x1) / 2) * scale,
    y: PLOT_H / 2 + (p.y - (y0 + y1) / 2) * scale,
  }));
};

// Distance from a point to a segment, and the closest point on it
const closestOnSegment = (p, a, b) => {
  const [vx, vy] = [b.x - a.x, b.y - a.y];
  const s = Math.max(0, Math.min(1, ((p.x - a.x) * vx + (p.y - a.y) * vy) / (vx * vx + vy * vy || 1)));
  const [cx, cy] = [a.x + s * vx, a.y + s * vy];
  return { cx, cy, dist: Math.hypot(p.x - cx, p.y - cy) };
};

// Nodes that a line passes too close to, and node pairs that sit too close
const countViolations = (pos) => {
  let count = 0;
  edges.forEach(([a, b]) => {
    pos.forEach((p, c) => {
      if (c !== a && c !== b && closestOnSegment(p, pos[a], pos[b]).dist < radius[c] + EDGE_GAP) count += 1;
    });
  });
  for (let i = 0; i < nodeCount; i += 1) {
    for (let j = i + 1; j < nodeCount; j += 1) {
      if (Math.hypot(pos[i].x - pos[j].x, pos[i].y - pos[j].y) < MIN_SPACING) count += 1;
    }
  }
  return count;
};

// Best of several seeds: fewest violations, then the shortest links
const candidates = Array.from({ length: nodeCount > 80 ? 6 : 30 }, (_, s) => fitToCanvas(forceLayout(s + 1)));
const edgeLength = (pos) => edges.reduce((sum, [a, b]) => sum + Math.hypot(pos[a].x - pos[b].x, pos[a].y - pos[b].y), 0);
const scored = candidates.map((pos) => ({ pos, bad: countViolations(pos), len: edgeLength(pos) }));
scored.sort((p, q) => p.bad - q.bad || p.len - q.len);
const positions = scored[0].pos.map((p) => ({ ...p }));

// Push aside every node a line passes too close to, and nodes that sit too close
for (let round = 0; round < MAX_ROUNDS; round += 1) {
  let moved = false;
  edges.forEach(([a, b]) => {
    positions.forEach((p, c) => {
      if (c === a || c === b) return;
      const hit = closestOnSegment(p, positions[a], positions[b]);
      const need = radius[c] + EDGE_GAP + 0.5 - hit.dist;
      if (need <= 0) return;
      const [ux, uy] = hit.dist > 1e-6 ? [(p.x - hit.cx) / hit.dist, (p.y - hit.cy) / hit.dist] : [0, 1];
      p.x += ux * need;
      p.y += uy * need;
      moved = true;
    });
  });
  for (let i = 0; i < nodeCount; i += 1) {
    for (let j = i + 1; j < nodeCount; j += 1) {
      const dx = positions[j].x - positions[i].x;
      const dy = positions[j].y - positions[i].y;
      const dist = Math.hypot(dx, dy);
      if (dist >= MIN_SPACING) continue;
      const [ux, uy] = dist > 1e-6 ? [dx / dist, dy / dist] : [1, 0];
      const push = (MIN_SPACING - dist) / 2 + 0.25;
      positions[i].x -= ux * push; positions[i].y -= uy * push;
      positions[j].x += ux * push; positions[j].y += uy * push;
      moved = true;
    }
  }
  positions.forEach((p, i) => {
    p.x = Math.max(radius[i] + 6, Math.min(PLOT_W - radius[i] - 6, p.x));
    p.y = Math.max(radius[i] + 6, Math.min(PLOT_H - radius[i] - 6, p.y));
  });
  if (!moved) break;
}

// Names: the best-connected quarter bold 17 px, the rest medium 13 px
const hubCount = Math.max(1, Math.round(nodeCount / 4));
const byDegree = nodeIds.map((_, i) => i).sort((p, q) => degree[q] - degree[p] || p - q);
const isHub = new Array(nodeCount).fill(false);
byDegree.slice(0, hubCount).forEach((i) => { isHub[i] = true; });
const labelFont = (i) => ({ size: isHub[i] ? 17 : 13, weight: isHub[i] ? "700" : "500" });

const measure = document.createElement("canvas").getContext("2d");
const fontFamily = getComputedStyle(document.getElementById("container")).fontFamily;
const labelSize = nodeIds.map((id, i) => {
  const { size, weight } = labelFont(i);
  measure.font = `${weight} ${size}px ${fontFamily}`;
  return { w: measure.measureText(id).width + 6, h: size * 1.3 };
});

// Does the segment p-q cross the rectangle? (Liang-Barsky)
const crossesRect = (p, q, r) => {
  let [lo, hi] = [0, 1];
  const [dx, dy] = [q.x - p.x, q.y - p.y];
  return [[-dx, p.x - r.x0], [dx, r.x1 - p.x], [-dy, p.y - r.y0], [dy, r.y1 - p.y]].every(([pp, qq]) => {
    if (pp === 0) return qq >= 0;
    const s = qq / pp;
    if (pp < 0) lo = Math.max(lo, s); else hi = Math.min(hi, s);
    return lo <= hi;
  });
};

const rectOverlap = (a, b) => Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0))
  * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));

const rectTouchesCircle = (r, c, pad) => Math.hypot(
  c.x - Math.max(r.x0, Math.min(c.x, r.x1)),
  c.y - Math.max(r.y0, Math.min(c.y, r.y1)),
) < c.r + pad;

// A label goes where it touches no node and no other name: hubs first, eight directions, then farther out
const placedRects = [];
const labelRect = nodeIds.map(() => null);
byDegree.forEach((i) => {
  const { w, h } = labelSize[i];
  const { x, y } = positions[i];
  const r = radius[i];
  let best = null;
  [4, 12, 24, 40].forEach((gap, ring) => {
    const d = r + gap;
    const diag = r * 0.72 + gap * 0.72;
    [
      { x0: x + d, y0: y - h / 2 },
      { x0: x - d - w, y0: y - h / 2 },
      { x0: x - w / 2, y0: y - d - h },
      { x0: x - w / 2, y0: y + d },
      { x0: x + diag, y0: y - diag - h },
      { x0: x - diag - w, y0: y - diag - h },
      { x0: x + diag, y0: y + diag },
      { x0: x - diag - w, y0: y + diag },
    ].forEach((c, order) => {
      const rect = { x0: c.x0, y0: c.y0, x1: c.x0 + w, y1: c.y0 + h };
      let cost = ring * 30 + order;
      if (rect.x0 < 0 || rect.y0 < 0 || rect.x1 > PLOT_W || rect.y1 > PLOT_H) cost += 1e6;
      positions.forEach((p, j) => {
        if (rectTouchesCircle(rect, { x: p.x, y: p.y, r: radius[j] }, 3)) cost += 1e5;
      });
      placedRects.forEach((o) => { cost += rectOverlap(rect, { x0: o.x0 - 3, y0: o.y0 - 1, x1: o.x1 + 3, y1: o.y1 + 1 }) > 0 ? 1e5 : 0; });
      edges.forEach(([a, b]) => { if (crossesRect(positions[a], positions[b], rect)) cost += 3; });
      if (!best || cost < best.cost) best = { cost, rect };
    });
  });
  labelRect[i] = best.rect;
  placedRects.push(best.rect);
});

// Chart -------------------------------------------------------------
const edgeSeriesData = [];
edges.forEach(([a, b]) => {
  edgeSeriesData.push({ x: positions[a].x, y: positions[a].y });
  edgeSeriesData.push({ x: positions[b].x, y: positions[b].y });
  edgeSeriesData.push(null);
});

const nodeSeriesData = nodeIds.map((id, i) => {
  const rect = labelRect[i];
  const { size, weight } = labelFont(i);
  return {
    x: positions[i].x,
    y: positions[i].y,
    name: id,
    degree: degree[i],
    marker: { radius: radius[i] },
    dataLabels: {
      x: (rect.x0 + rect.x1) / 2 - positions[i].x,
      y: (rect.y0 + rect.y1) / 2 - positions[i].y,
      style: { color: t.ink, fontSize: `${size}px`, fontWeight: weight, textOutline: `4px ${t.pageBg}` },
    },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter", backgroundColor: "transparent", animation: false,
    style: { fontFamily: "inherit" },
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "network-force-directed · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Line = dependency between two software modules · node size = number of links",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: 0, max: PLOT_W, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: 0, max: PLOT_H, reversed: true, startOnTick: false, endOnTick: false, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    formatter() {
      return `${this.point.name} · ${this.point.degree} link${this.point.degree === 1 ? "" : "s"}`;
    },
  },
  plotOptions: {
    series: { animation: false, clip: false, states: { inactive: { enabled: false } } },
  },
  series: [
    {
      name: "Dependencies",
      type: "line",
      data: edgeSeriesData,
      color: Highcharts.color(t.inkSoft).setOpacity(0.65).get(),
      lineWidth: 1.6,
      marker: { enabled: false },
      enableMouseTracking: false,
      cropThreshold: Infinity,
      connectNulls: false,
    },
    {
      name: "Modules",
      type: "scatter",
      data: nodeSeriesData,
      color: t.palette[0],
      marker: { symbol: "circle", fillColor: t.palette[0], lineWidth: 0, states: { hover: { lineWidthPlus: 0, radiusPlus: 2 } } },
      dataLabels: {
        enabled: true,
        align: "center",
        verticalAlign: "middle",
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        padding: 0,
        formatter() { return this.point.name; },
      },
    },
  ],
});
