// anyplot.ai
// network-basic: Basic Network Graph
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

// Only the core Highcharts bundle is loaded (no `networkgraph` module), so node
// positions are computed here with a Fruchterman-Reingold force-directed layout
// and drawn as a `line` series (edges) plus per-community `scatter` series
// (nodes) — the same approach anyone would take without the add-on module.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your edge list's column names
const SOURCE = "Source";  // role: source
const TARGET = "Target";  // role: target
const WEIGHT = "Tie strength";  // role: weight
const SOURCE_GROUP = "Source circle";  // role: source_group
const TARGET_GROUP = "Target circle";  // role: target_group

// Data: replace this block with your own edge list, one object per connection
// (a friendship network across three circles; bridge edges are weak ties)
const data = [
  ["Ava", "Liam", 4, "Work", "Work"], ["Ava", "Mia", 5, "Work", "Work"], ["Ava", "Noah", 3, "Work", "Work"],
  ["Liam", "Mia", 4, "Work", "Work"], ["Liam", "Ivy", 2, "Work", "Work"], ["Mia", "Noah", 3, "Work", "Work"],
  ["Noah", "Ethan", 3, "Work", "Work"], ["Ivy", "Zoe", 4, "Work", "Work"], ["Ethan", "Zoe", 2, "Work", "Work"],
  ["Ava", "Ethan", 3, "Work", "Work"],
  ["Leo", "Nora", 3, "College", "College"], ["Leo", "Kai", 5, "College", "College"],
  ["Nora", "Luna", 2, "College", "College"], ["Kai", "Luna", 4, "College", "College"],
  ["Kai", "Finn", 3, "College", "College"], ["Luna", "Maya", 3, "College", "College"],
  ["Finn", "Owen", 2, "College", "College"], ["Maya", "Owen", 4, "College", "College"],
  ["Leo", "Maya", 3, "College", "College"],
  ["Ruby", "Theo", 5, "Family", "Family"], ["Ruby", "Sara", 4, "Family", "Family"],
  ["Theo", "Milo", 3, "Family", "Family"], ["Sara", "Ella", 4, "Family", "Family"],
  ["Milo", "Jack", 3, "Family", "Family"], ["Ella", "Jack", 5, "Family", "Family"],
  ["Ruby", "Jack", 4, "Family", "Family"],
  ["Ava", "Leo", 1, "Work", "College"], ["Mia", "Ruby", 2, "Work", "Family"],
  ["Kai", "Theo", 1, "College", "Family"],
].map(([s, t, w, sg, tg]) => ({
  [SOURCE]: s, [TARGET]: t, [WEIGHT]: w, [SOURCE_GROUP]: sg, [TARGET_GROUP]: tg,
}));

// Plot: nodes are the distinct endpoints, each with the group its edges name
const nodeGroup = {};
data.forEach((d) => {
  nodeGroup[d[SOURCE]] = d[SOURCE_GROUP];
  nodeGroup[d[TARGET]] = d[TARGET_GROUP];
});
const NODES = Object.keys(nodeGroup).map((id) => ({ id, group: nodeGroup[id] }));
const EDGES = data.map((d) => [d[SOURCE], d[TARGET], d[WEIGHT]]);

// Degree (connection count) drives node size.
const degree = {};
NODES.forEach((node) => { degree[node.id] = 0; });
EDGES.forEach(([a, b]) => { degree[a] += 1; degree[b] += 1; });

// --- Force-directed layout (Fruchterman-Reingold, fixed-seed LCG) ----------
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

const AREA = 100;
const idealDistance = Math.sqrt((AREA * AREA) / NODES.length);
const pos = {};
NODES.forEach((node, i) => {
  const angle = (i / NODES.length) * 2 * Math.PI;
  pos[node.id] = {
    x: 40 * Math.cos(angle) + (rand() - 0.5) * 6,
    y: 40 * Math.sin(angle) + (rand() - 0.5) * 6,
  };
});

let temperature = AREA / 10;
for (let iter = 0; iter < 300; iter += 1) {
  const disp = {};
  NODES.forEach((node) => { disp[node.id] = { x: 0, y: 0 }; });

  for (let i = 0; i < NODES.length; i += 1) {
    for (let j = i + 1; j < NODES.length; j += 1) {
      const a = NODES[i].id;
      const b = NODES[j].id;
      const dx = pos[a].x - pos[b].x;
      const dy = pos[a].y - pos[b].y;
      const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
      const force = (idealDistance * idealDistance) / dist;
      disp[a].x += (dx / dist) * force;
      disp[a].y += (dy / dist) * force;
      disp[b].x -= (dx / dist) * force;
      disp[b].y -= (dy / dist) * force;
    }
  }

  EDGES.forEach(([a, b]) => {
    const dx = pos[a].x - pos[b].x;
    const dy = pos[a].y - pos[b].y;
    const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
    const force = (dist * dist) / idealDistance;
    disp[a].x -= (dx / dist) * force;
    disp[a].y -= (dy / dist) * force;
    disp[b].x += (dx / dist) * force;
    disp[b].y += (dy / dist) * force;
  });

  NODES.forEach((node) => {
    const dx = disp[node.id].x;
    const dy = disp[node.id].y;
    const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
    const capped = Math.min(dist, temperature);
    pos[node.id].x += (dx / dist) * capped;
    pos[node.id].y += (dy / dist) * capped;
  });
  temperature *= 0.97;
}

// Normalize the free-floating layout into a fixed, centered frame — the
// repulsion/attraction forces above have no boundary, so raw coordinates can
// land anywhere; rescale to a known extent before drawing.
let minX = Infinity;
let maxX = -Infinity;
let minY = Infinity;
let maxY = -Infinity;
NODES.forEach((node) => {
  minX = Math.min(minX, pos[node.id].x);
  maxX = Math.max(maxX, pos[node.id].x);
  minY = Math.min(minY, pos[node.id].y);
  maxY = Math.max(maxY, pos[node.id].y);
});
const centerX = (minX + maxX) / 2;
const centerY = (minY + maxY) / 2;
const halfExtent = Math.max(maxX - minX, maxY - minY) / 2;
NODES.forEach((node) => {
  pos[node.id].x = ((pos[node.id].x - centerX) / halfExtent) * 50;
  pos[node.id].y = ((pos[node.id].y - centerY) / halfExtent) * 50;
});

// --- Node geometry ---------------------------------------------------------
// Node AREA (not radius) is proportional to the number of connections, whatever
// the marker shape: each shape's area is AREA_FACTOR * radius^2 for the radius
// Highcharts takes (half the symbol's width), so radius = sqrt(area / factor).
const GROUPS = [...new Set(NODES.map((node) => node.group))];
const SYMBOLS = ["diamond", "square", "triangle", "circle", "triangle-down"];
const GROUP_SYMBOL = Object.fromEntries(GROUPS.map((g, i) => [g, SYMBOLS[i % SYMBOLS.length]]));
const SHAPE = {
  diamond: { factor: 2, reach: 1 },
  square: { factor: 4, reach: Math.SQRT2 },
  triangle: { factor: 2, reach: 1.2 },
  "triangle-down": { factor: 2, reach: 1.2 },
  circle: { factor: Math.PI, reach: 1 },
};
const AREA_PER_CONNECTION = 420; // square CSS pixels per connection
const nodeRadius = (id) => Math.sqrt((AREA_PER_CONNECTION * degree[id]) / SHAPE[GROUP_SYMBOL[nodeGroup[id]]].factor);
const nodeReach = (id) => nodeRadius(id) * SHAPE[GROUP_SYMBOL[nodeGroup[id]]].reach;

// The plot area is a fixed square (1040 CSS px for 116 layout units) so layout
// distances can be checked in screen pixels.
const PLOT_PX = 1040;
const LIMIT = 58;
const PX = PLOT_PX / (2 * LIMIT);

// --- Clearance pass: push nodes off edges they do not join -------------------
function segmentDistance(p, a, b) {
  const vx = b.x - a.x;
  const vy = b.y - a.y;
  const u = Math.max(0, Math.min(1, ((p.x - a.x) * vx + (p.y - a.y) * vy) / (vx * vx + vy * vy)));
  return { cx: a.x + u * vx, cy: a.y + u * vy };
}
function countCrossings(p) {
  const orient = (a, b, c) => Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x));
  let n = 0;
  for (let i = 0; i < EDGES.length; i += 1) {
    for (let j = i + 1; j < EDGES.length; j += 1) {
      const [a, b] = EDGES[i];
      const [c, d] = EDGES[j];
      if (a === c || a === d || b === c || b === d) continue;
      if (orient(p[a], p[b], p[c]) !== orient(p[a], p[b], p[d]) && orient(p[c], p[d], p[a]) !== orient(p[c], p[d], p[b])) n += 1;
    }
  }
  return n;
}
const GAP = 16; // visible gap in px between a node and an edge it does not join
const screen = {};
NODES.forEach((node) => { screen[node.id] = { x: pos[node.id].x * PX, y: pos[node.id].y * PX }; });
const crossingsBefore = countCrossings(screen);
for (let iter = 0; iter < 400; iter += 1) {
  NODES.forEach((node) => {
    const p = screen[node.id];
    EDGES.forEach(([a, b]) => {
      if (a === node.id || b === node.id) return;
      const { cx, cy } = segmentDistance(p, screen[a], screen[b]);
      const need = nodeReach(node.id) + GAP;
      const dist = Math.hypot(p.x - cx, p.y - cy);
      if (dist < need) {
        const nx = dist > 0.01 ? (p.x - cx) / dist : 0;
        const ny = dist > 0.01 ? (p.y - cy) / dist : 1;
        p.x += nx * (need - dist) * 0.5;
        p.y += ny * (need - dist) * 0.5;
      }
    });
  });
  for (let i = 0; i < NODES.length; i += 1) {
    for (let j = i + 1; j < NODES.length; j += 1) {
      const p = screen[NODES[i].id];
      const q = screen[NODES[j].id];
      const dist = Math.max(Math.hypot(p.x - q.x, p.y - q.y), 0.01);
      const need = nodeReach(NODES[i].id) + nodeReach(NODES[j].id) + GAP;
      if (dist < need) {
        const push = (need - dist) * 0.25;
        p.x += ((p.x - q.x) / dist) * push;
        p.y += ((p.y - q.y) / dist) * push;
        q.x -= ((p.x - q.x) / dist) * push;
        q.y -= ((p.y - q.y) / dist) * push;
      }
    }
  }
}
// Keep the pass only when it adds no crossing.
if (countCrossings(screen) <= crossingsBefore) {
  NODES.forEach((node) => {
    pos[node.id].x = screen[node.id].x / PX;
    pos[node.id].y = screen[node.id].y / PX;
  });
}

// --- Label placement: one side per node that is free of edges ----------------
// Candidate boxes (screen px, y down) around each node; the first free one in
// reading preference wins, so each name sits on a side with no edge, node or
// other label in it.
const LABEL_H = 17;
const labelWidth = (name) => name.length * 7.6 + 6;
const SIDES = [
  { key: "above", align: "center", vAlign: "bottom", ox: 0, oy: -1 },
  { key: "below", align: "center", vAlign: "top", ox: 0, oy: 1 },
  { key: "right", align: "left", vAlign: "middle", ox: 1, oy: 0 },
  { key: "left", align: "right", vAlign: "middle", ox: -1, oy: 0 },
  { key: "upper-right", align: "left", vAlign: "bottom", ox: 0.75, oy: -0.75 },
  { key: "upper-left", align: "right", vAlign: "bottom", ox: -0.75, oy: -0.75 },
  { key: "lower-right", align: "left", vAlign: "top", ox: 0.75, oy: 0.75 },
  { key: "lower-left", align: "right", vAlign: "top", ox: -0.75, oy: 0.75 },
];
const LABEL_GAP = 5;
function labelBox(id, side) {
  const w = labelWidth(id);
  const d = nodeReach(id) + LABEL_GAP;
  const cx = pos[id].x * PX + side.ox * d;
  const cy = -pos[id].y * PX + side.oy * d;
  const left = side.align === "center" ? cx - w / 2 : side.align === "left" ? cx : cx - w;
  const top = side.vAlign === "middle" ? cy - LABEL_H / 2 : side.vAlign === "bottom" ? cy - LABEL_H : cy;
  return { left, top, right: left + w, bottom: top + LABEL_H, dx: side.ox * d, dy: side.oy * d };
}
function segmentHitsBox(a, b, box) {
  // Liang-Barsky clip of the segment against the box.
  let t0 = 0;
  let t1 = 1;
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const checks = [[-dx, a.x - box.left], [dx, box.right - a.x], [-dy, a.y - box.top], [dy, box.bottom - a.y]];
  for (const [p, q] of checks) {
    if (p === 0) {
      if (q < 0) return false;
    } else {
      const r = q / p;
      if (p < 0) t0 = Math.max(t0, r);
      else t1 = Math.min(t1, r);
    }
  }
  return t0 <= t1;
}
const boxesOverlap = (p, q) => p.left < q.right && q.left < p.right && p.top < q.bottom && q.top < p.bottom;
const placed = {};
const labelSide = {};
[...NODES].sort((p, q) => degree[q.id] - degree[p.id]).forEach((node) => {
  let best = null;
  SIDES.forEach((side, rank) => {
    const box = labelBox(node.id, side);
    const pad = { left: box.left - 3, right: box.right + 3, top: box.top - 3, bottom: box.bottom + 3 };
    let cost = rank;
    EDGES.forEach(([a, b]) => {
      const pa = { x: pos[a].x * PX, y: -pos[a].y * PX };
      const pb = { x: pos[b].x * PX, y: -pos[b].y * PX };
      if (segmentHitsBox(pa, pb, pad)) cost += 1000;
    });
    NODES.forEach((other) => {
      const r = nodeReach(other.id);
      const ox = pos[other.id].x * PX;
      const oy = -pos[other.id].y * PX;
      if (boxesOverlap(pad, { left: ox - r, right: ox + r, top: oy - r, bottom: oy + r })) cost += 1000;
    });
    Object.values(placed).forEach((other) => { if (boxesOverlap(pad, other)) cost += 1000; });
    const reachX = LIMIT * PX;
    if (box.left < -reachX - 40 || box.right > reachX + 40) cost += 1000;
    if (best === null || cost < best.cost) best = { cost, side, box };
  });
  placed[node.id] = best.box;
  labelSide[node.id] = best.side;
});

// --- Chart -------------------------------------------------------------------
const GROUP_COLOR = Object.fromEntries(GROUPS.map((g, i) => [g, t.palette[i]]));

// Edge colour: the ink token at a tier-specific opacity (hex -> rgba).
const inkRgba = (alpha) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(t.ink.slice(i, i + 2), 16));
  return `rgba(${r},${g},${b},${alpha})`;
};

// Tie-strength tiers (weak/medium/strong) become three separate edge series so
// lineWidth + opacity can vary by weight. Even the weakest tier keeps at least
// 2:1 contrast against the page in both themes.
const EDGE_TIERS = [
  { key: "weak", test: (w) => w <= 2, lineWidth: 1.5, alpha: 0.42 },
  { key: "medium", test: (w) => w === 3, lineWidth: 2.5, alpha: 0.5 },
  { key: "strong", test: (w) => w >= 4, lineWidth: 3.75, alpha: 0.6 },
];

const edgeSeries = EDGE_TIERS.map((tier) => {
  const data = [];
  EDGES.filter(([, , w]) => tier.test(w)).forEach(([a, b]) => {
    data.push([pos[a].x, pos[a].y]);
    data.push([pos[b].x, pos[b].y]);
    data.push(null);
  });
  return {
    type: "line",
    name: `Connections (${tier.key})`,
    data,
    color: inkRgba(tier.alpha),
    lineWidth: tier.lineWidth,
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
    zIndex: 0,
  };
});

const nodeSeries = GROUPS.map((group) => ({
  type: "scatter",
  name: group,
  color: GROUP_COLOR[group],
  marker: { symbol: GROUP_SYMBOL[group], lineColor: t.pageBg, lineWidth: 1 },
  data: NODES.filter((node) => node.group === group).map((node) => {
    const side = labelSide[node.id];
    return {
      x: pos[node.id].x,
      y: pos[node.id].y,
      name: node.id,
      connections: degree[node.id],
      marker: { radius: nodeRadius(node.id) },
      dataLabels: {
        align: side.align,
        verticalAlign: side.vAlign,
        x: labelBox(node.id, side).dx,
        y: labelBox(node.id, side).dy,
      },
    };
  }),
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: true,
    crop: false,
    overflow: "allow",
    // Page-colored halo keeps each label legible on the page in both themes.
    style: { color: t.ink, fontSize: "13px", fontWeight: "normal", textOutline: `3px ${t.pageBg}` },
  },
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    marginLeft: 80,
    marginRight: 80,
    marginTop: 90,
    marginBottom: 70,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "network-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Friendship network across ${GROUPS.length} circles — node size = number of connections, edge width = tie strength`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -LIMIT, max: LIMIT },
  yAxis: { visible: false, min: -LIMIT, max: LIMIT, title: { text: null } },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    headerFormat: "",
    pointFormat: "<b>{point.name}</b> ({series.name} circle)<br/>Connections: {point.connections}",
  },
  plotOptions: {
    series: { animation: false },
    scatter: { states: { hover: { halo: { size: 0 } } } },
  },
  series: [...edgeSeries, ...nodeSeries],
});
