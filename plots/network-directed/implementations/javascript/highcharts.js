// anyplot.ai
// network-directed: Directed Network Graph
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Constants
const NODE_BASE_RADIUS = 14; // marker radius of a node nobody points to
const NODE_RADIUS_PER_IMPORT = 3; // extra radius per incoming edge
const ROW_GAP = 1.2; // vertical distance between nodes of one tier, in axis units
const SIDE_MARGIN = 0.42; // empty axis space left and right of the outer tiers
const NODE_CLEARANCE = 20; // gap an edge keeps from a node it passes, in px
const LABEL_CLEARANCE = 6; // gap an edge keeps from a node label, in px
const BOW_STEP = 10; // bend tried between two candidate routes of an edge, in px
const BOW_STEPS = 40; // candidate bends tried on each side of an edge
const CURVE_SAMPLES = 32; // points of an edge tested against nodes and labels

// Columns: set these to your edge list's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const WEIGHT = "weight"; // role: weight
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group

// Data: a software module import graph, one row per edge. Arrows run from the
// importing module to the module it imports; weight is the call frequency.
const data = [
  { [SOURCE]: "cli", [TARGET]: "router", [WEIGHT]: 3, [SOURCE_GROUP]: "Entry points", [TARGET_GROUP]: "Orchestration" },
  { [SOURCE]: "cli", [TARGET]: "config", [WEIGHT]: 2, [SOURCE_GROUP]: "Entry points", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "server", [TARGET]: "router", [WEIGHT]: 3, [SOURCE_GROUP]: "Entry points", [TARGET_GROUP]: "Orchestration" },
  { [SOURCE]: "server", [TARGET]: "auth", [WEIGHT]: 4, [SOURCE_GROUP]: "Entry points", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "server", [TARGET]: "api_gateway", [WEIGHT]: 3, [SOURCE_GROUP]: "Entry points", [TARGET_GROUP]: "Orchestration" },
  { [SOURCE]: "worker", [TARGET]: "scheduler", [WEIGHT]: 3, [SOURCE_GROUP]: "Entry points", [TARGET_GROUP]: "Orchestration" },
  { [SOURCE]: "worker", [TARGET]: "queue", [WEIGHT]: 4, [SOURCE_GROUP]: "Entry points", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "worker", [TARGET]: "config", [WEIGHT]: 2, [SOURCE_GROUP]: "Entry points", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "router", [TARGET]: "auth", [WEIGHT]: 4, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "router", [TARGET]: "database", [WEIGHT]: 3, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "router", [TARGET]: "logger", [WEIGHT]: 5, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "scheduler", [TARGET]: "queue", [WEIGHT]: 3, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "scheduler", [TARGET]: "database", [WEIGHT]: 3, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "scheduler", [TARGET]: "logger", [WEIGHT]: 5, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "api_gateway", [TARGET]: "auth", [WEIGHT]: 4, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "api_gateway", [TARGET]: "cache", [WEIGHT]: 3, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "api_gateway", [TARGET]: "logger", [WEIGHT]: 5, [SOURCE_GROUP]: "Orchestration", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "auth", [TARGET]: "database", [WEIGHT]: 4, [SOURCE_GROUP]: "Services", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "auth", [TARGET]: "cache", [WEIGHT]: 3, [SOURCE_GROUP]: "Services", [TARGET_GROUP]: "Services" },
  { [SOURCE]: "auth", [TARGET]: "logger", [WEIGHT]: 5, [SOURCE_GROUP]: "Services", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "database", [TARGET]: "logger", [WEIGHT]: 5, [SOURCE_GROUP]: "Services", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "database", [TARGET]: "config", [WEIGHT]: 2, [SOURCE_GROUP]: "Services", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "cache", [TARGET]: "logger", [WEIGHT]: 4, [SOURCE_GROUP]: "Services", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "queue", [TARGET]: "logger", [WEIGHT]: 4, [SOURCE_GROUP]: "Services", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "queue", [TARGET]: "utils", [WEIGHT]: 3, [SOURCE_GROUP]: "Services", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "logger", [TARGET]: "utils", [WEIGHT]: 2, [SOURCE_GROUP]: "Foundation", [TARGET_GROUP]: "Foundation" },
  { [SOURCE]: "config", [TARGET]: "utils", [WEIGHT]: 2, [SOURCE_GROUP]: "Foundation", [TARGET_GROUP]: "Foundation" },
];

// Plot: tiers are the groups in order of appearance (source groups first),
// nodes keep their order of appearance within a tier.
const groups = [...new Set([...data.map((d) => d[SOURCE_GROUP]), ...data.map((d) => d[TARGET_GROUP])])].filter((g) => g != null);
const nodeGroup = new Map();
data.forEach((d) => {
  if (!nodeGroup.has(d[SOURCE])) nodeGroup.set(d[SOURCE], d[SOURCE_GROUP]);
});
data.forEach((d) => {
  if (!nodeGroup.has(d[TARGET])) nodeGroup.set(d[TARGET], d[TARGET_GROUP]);
});
const inDegree = {};
data.forEach((d) => {
  inDegree[d[TARGET]] = (inDegree[d[TARGET]] || 0) + 1;
});
const weights = data.map((d) => d[WEIGHT]).filter((w) => w != null);
const importCounts = [...nodeGroup.keys()].map((id) => inDegree[id] || 0);
const nodeRadius = (id) => NODE_BASE_RADIUS + (inDegree[id] || 0) * NODE_RADIUS_PER_IMPORT;
const tiers = groups.map((g) => [...nodeGroup].filter(([, grp]) => grp === g).map(([id]) => id));
const tallest = Math.max(...tiers.map((ids) => ids.length));
const yMid = ((tallest - 1) * ROW_GAP) / 2;

const rowOf = {};
tiers.forEach((ids) => ids.forEach((id, row) => (rowOf[id] = row)));
// A label goes below its node when more of the node's same-tier edges leave
// upward than downward, so those edges never run through it.
const labelDir = (id) => {
  let up = 0;
  data.forEach((d) => {
    if (nodeGroup.get(d[SOURCE]) !== nodeGroup.get(d[TARGET])) return;
    const other = d[SOURCE] === id ? d[TARGET] : d[TARGET] === id ? d[SOURCE] : null;
    if (other != null) up += rowOf[other] > rowOf[id] ? 1 : -1;
  });
  return up > 0 ? 1 : -1;
};

// Distance from a marker's centre to its outline along a direction, for the
// symbols Highcharts cycles through (circle, diamond, square, triangles).
const outlineDist = (symbol, r, angle) => {
  const outlines = {
    diamond: [[0, -r], [r, 0], [0, r], [-r, 0]],
    square: [[-r, -r], [r, -r], [r, r], [-r, r]],
    triangle: [[0, -r], [r, r], [-r, r]],
    "triangle-down": [[-r, -r], [r, -r], [0, r]],
  };
  const corners = outlines[symbol];
  if (!corners) return r;
  const ux = Math.cos(angle);
  const uy = Math.sin(angle);
  let best = Infinity;
  corners.forEach(([ax, ay], i) => {
    const [bx, by] = corners[(i + 1) % corners.length];
    const ex = bx - ax;
    const ey = by - ay;
    const det = ux * -ey + uy * ex;
    if (Math.abs(det) < 1e-9) return;
    const along = (ax * -ey + ay * ex) / det;
    const across = (ux * ay - uy * ax) / det;
    if (along > 0 && across >= 0 && across <= 1) best = Math.min(best, along);
  });
  return best === Infinity ? r : best;
};

const series = tiers.map((ids, i) => ({
  name: groups[i],
  data: ids.map((id, row) => ({
    id,
    x: i,
    y: yMid + (row - (ids.length - 1) / 2) * ROW_GAP,
    name: id,
    labelDir: labelDir(id),
    marker: { radius: nodeRadius(id), lineColor: t.pageBg, lineWidth: 2 },
    dataLabels: { format: id, y: labelDir(id) > 0 ? nodeRadius(id) + 22 : -(nodeRadius(id) + 10) },
  })),
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  colors: t.palette,
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // The core bundle has no networkgraph module, so the edges are composed
      // from point coordinates with the renderer, behind the node markers.
      load() {
        const renderer = this.renderer;
        const group = renderer.g("edges").attr({ zIndex: 1 }).add();
        const nodes = this.series.flatMap((s) => s.points);
        // Shapes an edge must stay clear of: every node, and the box of each
        // node's label, both in pixel coordinates of the chart.
        const nodeShapes = nodes.map((n) => ({
          n,
          x: this.plotLeft + n.plotX,
          y: this.plotTop + n.plotY,
          r: n.marker.radius + NODE_CLEARANCE,
        }));
        const labelShapes = nodes.map((n) => {
          const box = n.dataLabel.getBBox();
          return {
            n,
            x0: this.plotLeft + box.x - LABEL_CLEARANCE,
            y0: this.plotTop + box.y - LABEL_CLEARANCE,
            x1: this.plotLeft + box.x + box.width + LABEL_CLEARANCE,
            y1: this.plotTop + box.y + box.height + LABEL_CLEARANCE,
          };
        });
        // How far a point intrudes into a shape (0 when it is clear of it).
        const intrusion = (px, py, skip) => {
          let worst = 0;
          nodeShapes.forEach((o) => {
            if (skip.includes(o.n)) return;
            worst = Math.max(worst, o.r - Math.hypot(px - o.x, py - o.y));
          });
          labelShapes.forEach((o) => {
            const dx = Math.max(o.x0 - px, 0, px - o.x1);
            const dy = Math.max(o.y0 - py, 0, py - o.y1);
            const inside = px > o.x0 && px < o.x1 && py > o.y0 && py < o.y1;
            if (inside) worst = Math.max(worst, LABEL_CLEARANCE + 1);
            else if (dx === 0 && dy === 0) worst = Math.max(worst, LABEL_CLEARANCE);
          });
          return worst;
        };
        const incomingSeen = {};

        data.forEach((d, edgeIndex) => {
          const from = this.get(d[SOURCE]);
          const to = this.get(d[TARGET]);
          if (!from || !to) return;
          const sx = this.plotLeft + from.plotX;
          const sy = this.plotTop + from.plotY;
          const tx = this.plotLeft + to.plotX;
          const ty = this.plotTop + to.plotY;

          // Fan incoming arrows around the target's outline so converging
          // edges at a hub land on different points.
          const total = inDegree[d[TARGET]];
          const seen = incomingSeen[d[TARGET]] || 0;
          incomingSeen[d[TARGET]] = seen + 1;
          const spread = Math.min(0.7, (total - 1) * 0.16);
          const fan = total > 1 ? -spread / 2 + (spread / (total - 1)) * seen : 0;
          const landing = Math.atan2(sy - ty, sx - tx) + fan;
          const leaving = Math.atan2(ty - sy, tx - sx);
          const x1 = sx + Math.cos(leaving) * (outlineDist(from.series.symbol, from.marker.radius, leaving) + 2);
          const y1 = sy + Math.sin(leaving) * (outlineDist(from.series.symbol, from.marker.radius, leaving) + 2);
          const reach = outlineDist(to.series.symbol, to.marker.radius, landing) + 3;
          const x2 = tx + Math.cos(landing) * reach;
          const y2 = ty + Math.sin(landing) * reach;

          // Choose the bow by looking at the curve itself: the smallest bend
          // (nearest a slight deterministic one that keeps parallel paths
          // traceable) for which no point of the curve comes close to a node
          // other than its two ends, or to a label.
          const cx = x2 - x1;
          const cy = y2 - y1;
          const len = Math.hypot(cx, cy) || 1;
          const nx = -cy / len;
          const ny = cx / len;
          const preferred = ((edgeIndex * 7) % 11) - 5;
          let bow = preferred;
          let bestCost = Infinity;
          for (let k = 0; k <= 2 * BOW_STEPS; k++) {
            const candidate = k === 0 ? preferred : ((k + 1) >> 1) * BOW_STEP * (k % 2 ? 1 : -1);
            const qx = (x1 + x2) / 2 + nx * candidate;
            const qy = (y1 + y2) / 2 + ny * candidate;
            let hit = 0;
            for (let i = 1; i < CURVE_SAMPLES; i++) {
              const u = i / CURVE_SAMPLES;
              const px = (1 - u) * (1 - u) * x1 + 2 * u * (1 - u) * qx + u * u * x2;
              const py = (1 - u) * (1 - u) * y1 + 2 * u * (1 - u) * qy + u * u * y2;
              hit += intrusion(px, py, [from, to]);
            }
            const cost = hit * 1000 + Math.abs(candidate - preferred);
            if (cost < bestCost) {
              bestCost = cost;
              bow = candidate;
            }
            if (hit === 0) break;
          }
          const mx = (x1 + x2) / 2 + nx * bow;
          const my = (y1 + y2) / 2 + ny * bow;

          // The tangent of the curve at its end orients the arrowhead.
          const angle = Math.atan2(y2 - my, x2 - mx);
          const head = 14;
          const stroke = { stroke: t.inkSoft, fill: "none", "stroke-linecap": "round", opacity: 0.7 };
          renderer
            .path(["M", x1, y1, "Q", mx, my, x2 - Math.cos(angle) * head * 0.6, y2 - Math.sin(angle) * head * 0.6])
            .attr({ ...stroke, "stroke-width": 1 + (d[WEIGHT] ?? 1) * 0.6 })
            .add(group);
          const wing = Math.PI / 7;
          renderer
            .path([
              "M", x2, y2,
              "L", x2 - Math.cos(angle - wing) * head, y2 - Math.sin(angle - wing) * head,
              "L", x2 - Math.cos(angle + wing) * head, y2 - Math.sin(angle + wing) * head,
              "Z",
            ])
            .attr({ fill: t.inkSoft, stroke: "none", opacity: 0.9 })
            .add(group);
        });

        this.series.forEach((s) => s.group.toFront());
        this.series.forEach((s) => s.dataLabelsGroup && s.dataLabelsGroup.toFront());
      },
    },
  },
  credits: { enabled: false },
  title: {
    text: "network-directed · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Module import graph — arrows point from importer to dependency · line width: call frequency (${Math.min(...weights)} to ${Math.max(...weights)}) · node size: number of incoming imports (${Math.min(...importCounts)} to ${Math.max(...importCounts)})`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -SIDE_MARGIN,
    max: groups.length - 1 + SIDE_MARGIN,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: -0.7,
    max: yMid * 2 + 0.7,
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.pageBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    headerFormat: "",
    formatter() {
      return `<b>${this.point.name}</b><br/>tier: ${this.series.name}<br/>incoming imports: ${inDegree[this.point.id] || 0}`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      // The edges are drawn once from the node positions, so hiding a tier
      // from the legend would leave edges dangling: the legend only names.
      events: { legendItemClick: () => false },
      dataLabels: {
        enabled: true,
        backgroundColor: t.pageBg,
        borderRadius: 3,
        padding: 2,
        style: {
          color: t.ink,
          fontSize: "14px",
          fontWeight: "normal",
          textOutline: "none",
        },
      },
    },
  },
  series,
});
