// anyplot.ai
// network-basic: Basic Network Graph
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group

// Data: replace this block with your own edge list, one object per connection
// (microservice dependency graph, in-memory and deterministic)
const GROUP_OF = {
  WebApp: "Frontend",
  MobileApp: "Frontend",
  AdminUI: "Frontend",
  APIGateway: "Backend",
  AuthService: "Backend",
  OrderService: "Backend",
  PaymentService: "Backend",
  SearchService: "Backend",
  UserService: "Backend",
  PrimaryDB: "Data",
  CacheStore: "Data",
  SearchIndex: "Data",
  MessageQueue: "Data",
  DataWarehouse: "Data",
  LoadBalancer: "Infra",
  CDN: "Infra",
  ConfigServer: "Infra",
  MetricsCollector: "Infra",
};
const data = [
  ["WebApp", "APIGateway"],
  ["WebApp", "AuthService"],
  ["MobileApp", "APIGateway"],
  ["MobileApp", "AuthService"],
  ["AdminUI", "APIGateway"],
  ["AdminUI", "UserService"],
  ["APIGateway", "AuthService"],
  ["APIGateway", "OrderService"],
  ["APIGateway", "PaymentService"],
  ["APIGateway", "SearchService"],
  ["APIGateway", "UserService"],
  ["OrderService", "PaymentService"],
  ["UserService", "AuthService"],
  ["AuthService", "PrimaryDB"],
  ["AuthService", "CacheStore"],
  ["OrderService", "PrimaryDB"],
  ["OrderService", "MessageQueue"],
  ["PaymentService", "PrimaryDB"],
  ["PaymentService", "MessageQueue"],
  ["SearchService", "SearchIndex"],
  ["UserService", "PrimaryDB"],
  ["UserService", "CacheStore"],
  ["MessageQueue", "DataWarehouse"],
  ["PrimaryDB", "DataWarehouse"],
  ["LoadBalancer", "APIGateway"],
  ["LoadBalancer", "WebApp"],
  ["CDN", "WebApp"],
  ["ConfigServer", "APIGateway"],
  ["MetricsCollector", "APIGateway"],
  ["MetricsCollector", "PrimaryDB"],
].map(([source, target]) => ({
  [SOURCE]: source,
  [TARGET]: target,
  [SOURCE_GROUP]: GROUP_OF[source],
  [TARGET_GROUP]: GROUP_OF[target],
}));

// Plot: reads only data and the constants above
// Nodes are the distinct endpoints, groups the distinct group values, both in
// order of appearance; a missing group value falls into "Other".
const groupOf = (d, groupKey) => d[groupKey] ?? "Other";
const nodeGroup = {};
data.forEach((d) => {
  nodeGroup[d[SOURCE]] ??= groupOf(d, SOURCE_GROUP);
  nodeGroup[d[TARGET]] ??= groupOf(d, TARGET_GROUP);
});
const GROUP_NAMES = [...new Set(Object.values(nodeGroup))];
const NODES = Object.keys(nodeGroup).map((name) => ({
  name,
  group: GROUP_NAMES.indexOf(nodeGroup[name]),
}));
const EDGES = data.map((d) => [d[SOURCE], d[TARGET]]);

// Degree = number of connections per node (drives node size below).
const degree = Object.fromEntries(NODES.map((n) => [n.name, 0]));
EDGES.forEach(([a, b]) => {
  degree[a] += 1;
  degree[b] += 1;
});

// --- Deterministic force-directed layout (Fruchterman-Reingold, fixed-seed) -
// echarts' own layout:'force' runs a live physics simulation that keeps
// nudging positions frame to frame — not reproducible and not guaranteed to
// have settled by screenshot time. Precomputing a fixed-seed layout here
// keeps both themes pixel-identical and renders instantly.
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}
const rand = lcg(34);

const LAYOUT_W = 1200;
const LAYOUT_H = 750;
const positions = {};
NODES.forEach((n) => {
  positions[n.name] = { x: rand() * LAYOUT_W, y: rand() * LAYOUT_H };
});

const k = Math.sqrt((LAYOUT_W * LAYOUT_H) / NODES.length);
let temperature = LAYOUT_W / 10;

for (let iter = 0; iter < 400; iter++) {
  const disp = Object.fromEntries(NODES.map((n) => [n.name, { x: 0, y: 0 }]));

  for (let i = 0; i < NODES.length; i++) {
    for (let j = i + 1; j < NODES.length; j++) {
      const a = NODES[i].name;
      const b = NODES[j].name;
      let dx = positions[a].x - positions[b].x;
      let dy = positions[a].y - positions[b].y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
      const repulsion = (k * k) / dist;
      dx = (dx / dist) * repulsion;
      dy = (dy / dist) * repulsion;
      disp[a].x += dx;
      disp[a].y += dy;
      disp[b].x -= dx;
      disp[b].y -= dy;
    }
  }

  EDGES.forEach(([a, b]) => {
    let dx = positions[a].x - positions[b].x;
    let dy = positions[a].y - positions[b].y;
    const dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
    const attraction = (dist * dist) / k;
    dx = (dx / dist) * attraction;
    dy = (dy / dist) * attraction;
    disp[a].x -= dx;
    disp[a].y -= dy;
    disp[b].x += dx;
    disp[b].y += dy;
  });

  NODES.forEach((n) => {
    const d = disp[n.name];
    const len = Math.sqrt(d.x * d.x + d.y * d.y) || 0.01;
    const capped = Math.min(len, temperature);
    const p = positions[n.name];
    p.x = Math.min(LAYOUT_W, Math.max(0, p.x + (d.x / len) * capped));
    p.y = Math.min(LAYOUT_H, Math.max(0, p.y + (d.y / len) * capped));
  });

  temperature *= 0.995;
}

// Rescale the settled layout inward so the outermost nodes never sit flush
// against the drawable-area edge — leaves room for their node radius and
// (for the rightmost nodes) their label text.
const EDGE_PAD = 90;
let minX = Infinity;
let maxX = -Infinity;
let minY = Infinity;
let maxY = -Infinity;
NODES.forEach((n) => {
  const p = positions[n.name];
  minX = Math.min(minX, p.x);
  maxX = Math.max(maxX, p.x);
  minY = Math.min(minY, p.y);
  maxY = Math.max(maxY, p.y);
});
NODES.forEach((n) => {
  const p = positions[n.name];
  p.x = EDGE_PAD + ((p.x - minX) / (maxX - minX)) * (LAYOUT_W - 2 * EDGE_PAD);
  p.y = EDGE_PAD + ((p.y - minY) / (maxY - minY)) * (LAYOUT_H - 2 * EDGE_PAD);
});

// Node size encodes degree (number of connections).
const degrees = Object.values(degree);
const minDeg = Math.min(...degrees);
const maxDeg = Math.max(...degrees);
const MIN_SIZE = 26;
const MAX_SIZE = 78;
function sizeForDegree(d) {
  if (maxDeg === minDeg) return (MIN_SIZE + MAX_SIZE) / 2;
  return MIN_SIZE + ((d - minDeg) / (maxDeg - minDeg)) * (MAX_SIZE - MIN_SIZE);
}

// Label placement: each node tries right, left, top and bottom and takes the
// side whose chip crosses none of its own edges, no other label and no other
// node, and stays inside the canvas. echarts' graph "view" stretches the
// layout-space x/y independently to fill the series box, so the check works
// in real screen pixels derived the same way.
const GRID_LEFT = 70;
const GRID_RIGHT = 110;
const GRID_TOP = 165;
const GRID_BOTTOM = 60;
const DATA_W = LAYOUT_W - 2 * EDGE_PAD;
const DATA_H = LAYOUT_H - 2 * EDGE_PAD;
const drawW = window.ANYPLOT_SIZE.width - GRID_LEFT - GRID_RIGHT;
const drawH = window.ANYPLOT_SIZE.height - GRID_TOP - GRID_BOTTOM;
function screenX(x) {
  return GRID_LEFT + (x - EDGE_PAD) * (drawW / DATA_W);
}
function screenY(y) {
  return GRID_TOP + (y - EDGE_PAD) * (drawH / DATA_H);
}

const LABEL_DISTANCE = 6;
const LABEL_CHAR_W = 7.6;
const LABEL_PAD_X = 12;
const LABEL_H = 24;
const LABEL_GAP = 6;
// Candidates: the four sides, the diagonals (a side shifted up or down) and
// the same a little farther out; the cheapest free one wins.
const CANDIDATES = [];
[0, 16, 34].forEach((extra) => {
  ["right", "left"].forEach((side) => CANDIDATES.push({ side, extra, dyK: 0 }));
  ["top", "bottom"].forEach((side) => CANDIDATES.push({ side, extra, dyK: 0 }));
  ["right", "left"].forEach((side) => {
    CANDIDATES.push({ side, extra, dyK: -1 });
    CANDIDATES.push({ side, extra, dyK: 1 });
  });
});
const screen = {};
NODES.forEach((n) => {
  screen[n.name] = {
    x: screenX(positions[n.name].x),
    y: screenY(positions[n.name].y),
    r: sizeForDegree(degree[n.name]) / 2,
  };
});
function labelRect(name, cand) {
  const { x, y, r } = screen[name];
  const w = name.length * LABEL_CHAR_W + LABEL_PAD_X;
  const reach = r + LABEL_DISTANCE + cand.extra;
  const dy = cand.dyK * (r * 0.7 + LABEL_H / 2);
  let rect;
  if (cand.side === "right")
    rect = { x0: x + reach, y0: y - LABEL_H / 2 + dy, w };
  else if (cand.side === "left")
    rect = { x0: x - reach - w, y0: y - LABEL_H / 2 + dy, w };
  else if (cand.side === "top")
    rect = { x0: x - w / 2, y0: y - reach - LABEL_H, w };
  else rect = { x0: x - w / 2, y0: y + reach, w };
  return rect;
}
function rectsOverlap(a, b) {
  return (
    a.x0 < b.x0 + b.w + LABEL_GAP &&
    b.x0 < a.x0 + a.w + LABEL_GAP &&
    a.y0 < b.y0 + LABEL_H + LABEL_GAP &&
    b.y0 < a.y0 + LABEL_H + LABEL_GAP
  );
}
function segmentHitsRect(p, q, rect) {
  const steps = Math.ceil(Math.hypot(q.x - p.x, q.y - p.y) / 3);
  for (let i = 0; i <= steps; i++) {
    const x = p.x + ((q.x - p.x) * i) / steps;
    const y = p.y + ((q.y - p.y) * i) / steps;
    if (
      x > rect.x0 - 2 &&
      x < rect.x0 + rect.w + 2 &&
      y > rect.y0 - 2 &&
      y < rect.y0 + LABEL_H + 2
    )
      return true;
  }
  return false;
}
function circleHitsRect(c, rect) {
  const nx = Math.min(Math.max(c.x, rect.x0), rect.x0 + rect.w);
  const ny = Math.min(Math.max(c.y, rect.y0), rect.y0 + LABEL_H);
  return Math.hypot(c.x - nx, c.y - ny) < c.r + 2;
}
const labelSide = {};
const placed = [];
[...NODES]
  .sort((a, b) => degree[b.name] - degree[a.name])
  .forEach((n) => {
    let best = null;
    CANDIDATES.forEach((cand, order) => {
      const rect = labelRect(n.name, cand);
      let cost = order * 0.1 + cand.extra * 2;
      if (
        rect.x0 < 8 ||
        rect.x0 + rect.w > window.ANYPLOT_SIZE.width - 8 ||
        rect.y0 < GRID_TOP - 62 ||
        rect.y0 + LABEL_H > window.ANYPLOT_SIZE.height - 8
      )
        cost += 10000;
      EDGES.forEach(([a, b]) => {
        if (segmentHitsRect(screen[a], screen[b], rect)) cost += 1000;
      });
      placed.forEach((p) => {
        if (rectsOverlap(rect, p)) cost += 1000;
      });
      NODES.forEach((m) => {
        if (m.name !== n.name && circleHitsRect(screen[m.name], rect))
          cost += 500;
      });
      if (best === null || cost < best.cost) best = { cand, rect, cost };
    });
    labelSide[n.name] = best.cand;
    placed.push(best.rect);
  });

const graphNodes = NODES.map((n) => ({
  name: n.name,
  category: n.group,
  x: positions[n.name].x,
  y: positions[n.name].y,
  symbolSize: sizeForDegree(degree[n.name]),
  value: degree[n.name],
  label: {
    position: labelSide[n.name].side,
    distance: LABEL_DISTANCE + labelSide[n.name].extra,
    offset: [
      0,
      labelSide[n.name].dyK *
        (sizeForDegree(degree[n.name]) * 0.35 + LABEL_H / 2),
    ],
  },
}));

const graphEdges = EDGES.map(([source, target]) => ({ source, target }));
const categories = GROUP_NAMES.map((name) => ({ name }));

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));
chart.on("finished", () => {
  window.__anyplotReady = true;
});

// --- Option --------------------------------------------------------------------
const title =
  "Microservice Dependency Graph · network-basic · javascript · echarts · anyplot.ai";
const titleFontSize =
  title.length > 67 ? Math.round(22 * (67 / title.length)) : 22;

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: [
    {
      text: title,
      left: "center",
      top: 24,
      textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    },
    {
      text: "Node size = number of connections",
      left: "center",
      top: 66,
      textStyle: { color: t.inkSoft, fontSize: 16, fontWeight: 400 },
    },
  ],
  legend: {
    data: GROUP_NAMES,
    orient: "horizontal",
    left: "center",
    top: 104,
    icon: "circle",
    itemWidth: 12,
    itemHeight: 12,
    itemGap: 32,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  tooltip: {
    formatter: (params) =>
      params.dataType === "edge"
        ? `${params.data.source} → ${params.data.target}`
        : `${params.data.name}<br/>connections: ${params.data.value}`,
  },
  series: [
    {
      type: "graph",
      layout: "none",
      left: GRID_LEFT,
      right: GRID_RIGHT,
      top: GRID_TOP,
      bottom: GRID_BOTTOM,
      roam: false,
      draggable: false,
      symbol: "circle",
      categories,
      label: {
        show: true,
        distance: LABEL_DISTANCE,
        color: t.inkSoft,
        fontSize: 14,
        // No chip: labels are placed where no edge runs behind the text.
        padding: [2, 5],
      },
      edgeSymbol: ["none", "none"],
      lineStyle: {
        color: t.inkSoft,
        opacity: 0.35,
        width: 1.6,
        curveness: 0,
      },
      itemStyle: {
        borderColor: t.pageBg,
        borderWidth: 2,
      },
      emphasis: { disabled: true },
      data: graphNodes,
      links: graphEdges,
    },
  ],
});
