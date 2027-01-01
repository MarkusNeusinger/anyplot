// anyplot.ai
// network-directed: Directed Network Graph
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const MAX_CURVE = 0.22; // bow of an edge that skips a layer or runs back, as a fraction of its length
const ARROW_GAP = 10; // distance between the arrow tip and the border of the target node (px)

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const WEIGHT = "weight"; // role: weight

// Data: software module import graph. An edge (source, target) means the source
// module imports the target, so the arrow flows from the importing module to
// the module it imports. Weight is the number of imports. Replace this block
// with your own edge list.
const data = [
  { [SOURCE]: "router", [TARGET]: "api", [WEIGHT]: 3 },
  { [SOURCE]: "ui", [TARGET]: "api", [WEIGHT]: 3 },
  { [SOURCE]: "api", [TARGET]: "auth", [WEIGHT]: 5 },
  { [SOURCE]: "api", [TARGET]: "middleware", [WEIGHT]: 4 },
  { [SOURCE]: "auth", [TARGET]: "db", [WEIGHT]: 3 },
  { [SOURCE]: "auth", [TARGET]: "validator", [WEIGHT]: 4 },
  { [SOURCE]: "middleware", [TARGET]: "cache", [WEIGHT]: 2 },
  { [SOURCE]: "middleware", [TARGET]: "logger", [WEIGHT]: 2 },
  { [SOURCE]: "db", [TARGET]: "config", [WEIGHT]: 4 },
  { [SOURCE]: "db", [TARGET]: "logger", [WEIGHT]: 3 },
  { [SOURCE]: "cache", [TARGET]: "config", [WEIGHT]: 2 },
  { [SOURCE]: "logger", [TARGET]: "utils", [WEIGHT]: 2 },
  { [SOURCE]: "validator", [TARGET]: "utils", [WEIGHT]: 3 },
];

// Plot: reads only data and the constants above
const edges = data
  .filter((d) => d[SOURCE] !== d[TARGET])
  .map((d) => ({ from: d[SOURCE], to: d[TARGET], weight: d[WEIGHT] ?? 1 }));
const ids = [...new Set(edges.flatMap((e) => [e.from, e.to]))];
const nodeById = Object.fromEntries(ids.map((id) => [id, { id, layer: 0, degree: 0, dirs: [] }]));

// Layer = longest path from a source node, so every edge runs left to right
// (a cycle stops growing after one pass per node).
for (let pass = 0; pass < ids.length; pass++) {
  edges.forEach((e) => {
    nodeById[e.to].layer = Math.max(nodeById[e.to].layer, nodeById[e.from].layer + 1);
  });
}
const layerCount = Math.max(...ids.map((id) => nodeById[id].layer)) + 1;
const layers = Array.from({ length: layerCount }, (_, k) => ids.filter((id) => nodeById[id].layer === k));

// Order each layer by the mean position of its neighbours in the adjacent
// layer (barycentre sweeps), which untangles most crossings.
const rank = {};
const refreshRank = () => layers.forEach((ids_) => ids_.forEach((id, i) => (rank[id] = i)));
refreshRank();
for (let sweep = 0; sweep < 6; sweep++) {
  const forward = sweep % 2 === 0;
  for (let k = 0; k < layerCount; k++) {
    const li = forward ? k : layerCount - 1 - k;
    const neighbourLayer = forward ? li - 1 : li + 1;
    const score = {};
    layers[li].forEach((id) => {
      const near = edges
        .map((e) => (forward ? (e.to === id ? e.from : null) : e.from === id ? e.to : null))
        .filter((o) => o !== null && nodeById[o].layer === neighbourLayer);
      score[id] = near.length ? near.reduce((s, o) => s + rank[o], 0) / near.length : rank[id];
    });
    layers[li].sort((a, b) => score[a] - score[b]);
    refreshRank();
  }
}

// Node radius scales with total degree (in + out), so hub modules read larger.
edges.forEach((e) => {
  nodeById[e.from].degree += 1;
  nodeById[e.to].degree += 1;
});
const range = (vals) => `${Math.min(...vals)} to ${Math.max(...vals)}`;
const subtitle =
  "Arrows run from the importing module to the module it imports · " +
  `line width: number of imports (${range(edges.map((e) => e.weight))}) · ` +
  `circle size: number of links (${range(ids.map((id) => nodeById[id].degree))})`;
const maxLayerSize = Math.max(...layers.map((l) => l.length));
const nodes = ids.map((id) => {
  const n = nodeById[id];
  n.x = n.layer;
  n.y = (layers[n.layer].length - 1) / 2 - rank[id];
  n.radius = 22 + n.degree * 4;
  return n;
});
const edgeKeys = new Set(edges.map((e) => `${e.from}\u0000${e.to}`));
edges.forEach((e) => {
  const skips = nodeById[e.to].layer - nodeById[e.from].layer > 1;
  const twoWay = edgeKeys.has(`${e.to}\u0000${e.from}`);
  e.bowed = skips || twoWay;
});

// Arrowhead: a filled triangle whose tip lies ARROW_GAP past (endX, endY).
function drawArrowhead(ctx, endX, endY, angle, arrowLength, arrowSpread) {
  const tipX = endX + Math.cos(angle) * ARROW_GAP;
  const tipY = endY + Math.sin(angle) * ARROW_GAP;
  ctx.beginPath();
  ctx.moveTo(tipX, tipY);
  ctx.lineTo(tipX - arrowLength * Math.cos(angle - arrowSpread), tipY - arrowLength * Math.sin(angle - arrowSpread));
  ctx.lineTo(tipX - arrowLength * Math.cos(angle + arrowSpread), tipY - arrowLength * Math.sin(angle + arrowSpread));
  ctx.closePath();
  ctx.fill();
}

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Directed-edge plugin: arrows before the nodes, name labels after them.
const directedEdgesPlugin = {
  id: "directedEdges",
  beforeDatasetsDraw(chart) {
    const {
      ctx,
      scales: { x: xScale, y: yScale },
    } = chart;
    nodes.forEach((n) => {
      n.px = xScale.getPixelForValue(n.x);
      n.py = yScale.getPixelForValue(n.y);
      n.dirs = [];
    });
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.fillStyle = t.inkSoft;
    ctx.globalAlpha = 0.65;
    const arrowSpread = Math.PI / 7;

    edges.forEach((e) => {
      const s = nodeById[e.from];
      const d = nodeById[e.to];
      const lineWidth = 1.2 + e.weight * 0.7;
      const arrowLength = 12 + e.weight;
      ctx.lineWidth = lineWidth;

      // Control point of a quadratic bezier, offset perpendicular to the chord;
      // a straight edge keeps it on the chord's midpoint.
      const dx = d.px - s.px;
      const dy = d.py - s.py;
      const len = Math.hypot(dx, dy);
      let bow = 0;
      if (e.bowed) {
        // Bow away from the nodes of the layers the edge jumps over.
        let side = 0;
        nodes.forEach((n) => {
          if (n.layer > s.layer && n.layer < d.layer) side += (dx * (n.py - s.py) - dy * (n.px - s.px)) / len;
        });
        bow = side > 0 ? -MAX_CURVE : MAX_CURVE;
      }
      const ctrlX = (s.px + d.px) / 2 + (-dy / len) * len * bow;
      const ctrlY = (s.py + d.py) / 2 + (dx / len) * len * bow;

      // Tangents at both ends of the curve keep the trimming and the arrowhead
      // aligned with what is drawn.
      const startAngle = Math.atan2(ctrlY - s.py, ctrlX - s.px);
      const endAngle = Math.atan2(d.py - ctrlY, d.px - ctrlX);
      const startX = s.px + Math.cos(startAngle) * s.radius;
      const startY = s.py + Math.sin(startAngle) * s.radius;
      const endX = d.px - Math.cos(endAngle) * (d.radius + ARROW_GAP);
      const endY = d.py - Math.sin(endAngle) * (d.radius + ARROW_GAP);

      ctx.beginPath();
      ctx.moveTo(startX, startY);
      ctx.quadraticCurveTo(ctrlX, ctrlY, endX, endY);
      ctx.stroke();
      drawArrowhead(ctx, endX, endY, endAngle, arrowLength, arrowSpread);

      s.dirs.push(startAngle);
      d.dirs.push(endAngle + Math.PI);
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = "600 16px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    nodes.forEach((n) => {
      // The label goes on the side of the node (below or above) where fewer
      // edges attach, so no edge or arrowhead runs into the text.
      const below = n.dirs.filter((a) => Math.sin(a) > 0.34).length;
      const above = n.dirs.filter((a) => Math.sin(a) < -0.34).length;
      const labelAbove = above < below;
      ctx.textBaseline = labelAbove ? "bottom" : "top";
      ctx.fillText(n.id, n.px, n.py + (labelAbove ? -(n.radius + 8) : n.radius + 8));
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Module",
        data: nodes.map((n) => ({ x: n.x, y: n.y })),
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 3,
        pointRadius: nodes.map((n) => n.radius),
        pointHoverRadius: nodes.map((n) => n.radius),
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 40 },
    plugins: {
      title: {
        display: true,
        text: "network-directed · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: { display: true, text: subtitle, color: t.inkSoft, font: { size: 18 }, padding: { bottom: 10 } },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (items) => nodes[items[0].dataIndex].id,
          label: (item) => {
            const n = nodes[item.dataIndex];
            return `links: ${n.degree}`;
          },
        },
      },
    },
    scales: {
      x: { display: false, min: -0.6, max: layerCount - 1 + 0.6 },
      y: { display: false, min: -(maxLayerSize - 1) / 2 - 0.85, max: (maxLayerSize - 1) / 2 + 0.85 },
    },
  },
  plugins: [directedEdgesPlugin],
});
