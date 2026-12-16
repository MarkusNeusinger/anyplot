// anyplot.ai
// network-directed: Directed Network Graph
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const NODE_BASE_RADIUS = 14; // marker radius of a node nobody points to
const NODE_RADIUS_PER_IMPORT = 3; // extra radius per incoming edge
const ROW_GAP = 1.2; // vertical distance between nodes of one tier, in axis units
const SIDE_MARGIN = 0.42; // empty axis space left and right of the outer tiers
const CLEARANCE = 12; // gap an edge keeps from a node it passes, in px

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
        // Obstacles an edge must not cross: every node, and the label of each.
        const obstacles = nodes.flatMap((n) => [
          { n, x: n.plotX, y: n.plotY, r: n.marker.radius },
          { n, x: n.plotX, y: n.plotY + n.options.labelDir * (n.marker.radius + 12), r: 18 },
        ]);
        const incomingTotal = {};
        data.forEach((d) => {
          incomingTotal[d[TARGET]] = (incomingTotal[d[TARGET]] || 0) + 1;
        });
        const incomingSeen = {};

        data.forEach((d, edgeIndex) => {
          const from = this.get(d[SOURCE]);
          const to = this.get(d[TARGET]);
          if (!from || !to) return;
          const sx = this.plotLeft + from.plotX;
          const sy = this.plotTop + from.plotY;
          const tx = this.plotLeft + to.plotX;
          const ty = this.plotTop + to.plotY;
          const dist = Math.hypot(tx - sx, ty - sy) || 1;

          // Fan incoming arrows around the target's perimeter so converging
          // edges at a hub land on different points.
          const total = incomingTotal[d[TARGET]];
          const seen = incomingSeen[d[TARGET]] || 0;
          incomingSeen[d[TARGET]] = seen + 1;
          const spread = Math.min(0.7, (total - 1) * 0.16);
          const fan = total > 1 ? -spread / 2 + (spread / (total - 1)) * seen : 0;
          const landing = Math.atan2(sy - ty, sx - tx) + fan;
          const x1 = sx + ((tx - sx) / dist) * (from.marker.radius + 2);
          const y1 = sy + ((ty - sy) / dist) * (from.marker.radius + 2);
          const x2 = tx + Math.cos(landing) * (to.marker.radius + 4);
          const y2 = ty + Math.sin(landing) * (to.marker.radius + 4);

          // Bow the edge away from any other node its chord would cross, so an
          // edge never reads as a link to the node it passes. Otherwise a
          // slight deterministic bow keeps parallel paths traceable.
          const cx = x2 - x1;
          const cy = y2 - y1;
          const len = Math.hypot(cx, cy) || 1;
          const nx = -cy / len;
          const ny = cx / len;
          let bow = ((edgeIndex * 7) % 11) - 5;
          obstacles.forEach((o) => {
            const own = o.n === from || o.n === to;
            if (own && o.r === o.n.marker.radius) return;
            const px = this.plotLeft + o.x - x1;
            const py = this.plotTop + o.y - y1;
            const along = (px * cx + py * cy) / (len * len);
            if (along <= 0 || along >= 1) return;
            const side = px * nx + py * ny;
            const need = o.r + CLEARANCE;
            if (Math.abs(side) >= need) return;
            const push = ((side >= 0 ? side - need : side + need) / (2 * along * (1 - along)));
            if (Math.abs(push) > Math.abs(bow)) bow = push;
          });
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
    text: "Module import graph — arrows point from importer to dependency",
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
  tooltip: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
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
