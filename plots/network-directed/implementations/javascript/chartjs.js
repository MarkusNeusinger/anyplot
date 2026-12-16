// anyplot.ai
// network-directed: Directed Network Graph
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const WEIGHT = "weight"; // role: weight

// Data: software module import graph, one row per edge. An edge (source, target)
// means "source is imported by target", so the arrow flows from the dependency
// toward the dependent module; weight is the coupling strength.
const data = [
  { [SOURCE]: "utils", [TARGET]: "logger", [WEIGHT]: 2 },
  { [SOURCE]: "utils", [TARGET]: "validator", [WEIGHT]: 3 },
  { [SOURCE]: "config", [TARGET]: "db", [WEIGHT]: 4 },
  { [SOURCE]: "config", [TARGET]: "cache", [WEIGHT]: 2 },
  { [SOURCE]: "logger", [TARGET]: "db", [WEIGHT]: 3 },
  { [SOURCE]: "logger", [TARGET]: "middleware", [WEIGHT]: 2 },
  { [SOURCE]: "validator", [TARGET]: "auth", [WEIGHT]: 4 },
  { [SOURCE]: "db", [TARGET]: "auth", [WEIGHT]: 3 },
  { [SOURCE]: "cache", [TARGET]: "middleware", [WEIGHT]: 2 },
  { [SOURCE]: "auth", [TARGET]: "api", [WEIGHT]: 5 },
  { [SOURCE]: "middleware", [TARGET]: "api", [WEIGHT]: 4 },
  { [SOURCE]: "api", [TARGET]: "router", [WEIGHT]: 3 },
  { [SOURCE]: "api", [TARGET]: "ui", [WEIGHT]: 3 },
];

// Plot: nodes, layered layout and degree come from the edge rows
const nodes = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))].map((id) => ({ id, layer: 0, degree: 0 }));
const nodeById = Object.fromEntries(nodes.map((n) => [n.id, n]));
data.forEach((d) => {
  nodeById[d[SOURCE]].degree += 1;
  nodeById[d[TARGET]].degree += 1;
});
nodes.forEach((n) => (n.radius = 22 + n.degree * 4));

// Layer = longest dependency chain leading to the node (build order, left to right)
for (let pass = 0; pass < nodes.length; pass++) {
  data.forEach((d) => {
    nodeById[d[TARGET]].layer = Math.max(nodeById[d[TARGET]].layer, nodeById[d[SOURCE]].layer + 1);
  });
}
const layerCount = Math.max(...nodes.map((n) => n.layer)) + 1;
const layers = Array.from({ length: layerCount }, (_, l) => nodes.filter((n) => n.layer === l));
const rows = Math.max(...layers.map((l) => l.length));

// Vertical order inside each layer: barycenter sweeps reduce edge crossings
const spread = () =>
  layers.forEach((members) =>
    members.forEach((n, i) => (n.y = ((rows - members.length) / 2 + i) * (rows > 1 ? 1 : 0))),
  );
spread();
for (let sweep = 0; sweep < 6; sweep++) {
  layers.forEach((members) => {
    const bary = (n) => {
      const nb = data
        .filter((d) => d[SOURCE] === n.id || d[TARGET] === n.id)
        .map((d) => nodeById[d[SOURCE] === n.id ? d[TARGET] : d[SOURCE]])
        .filter((m) => m.layer !== n.layer);
      return nb.length ? nb.reduce((s, m) => s + m.y, 0) / nb.length : n.y;
    };
    members.sort((a, b) => bary(a) - bary(b));
  });
  spread();
}
nodes.forEach((n) => (n.x = n.layer));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Filled arrowhead whose tip sits `reach` px beyond (endX, endY)
function drawArrowhead(ctx, endX, endY, angle, arrowLength, arrowSpread) {
  const tipX = endX + Math.cos(angle) * 10;
  const tipY = endY + Math.sin(angle) * 10;
  ctx.beginPath();
  ctx.moveTo(tipX, tipY);
  ctx.lineTo(
    tipX - arrowLength * Math.cos(angle - arrowSpread),
    tipY - arrowLength * Math.sin(angle - arrowSpread),
  );
  ctx.lineTo(
    tipX - arrowLength * Math.cos(angle + arrowSpread),
    tipY - arrowLength * Math.sin(angle + arrowSpread),
  );
  ctx.closePath();
  ctx.fill();
}

// Edge geometry and label side, derived from pixel positions once per draw.
// An edge that would pass through another node bows away from it; each label
// goes above or below its node, on the side farther from the incident edges.
function planGeometry(xScale, yScale) {
  const px = (n) => xScale.getPixelForValue(n.x);
  const py = (n) => yScale.getPixelForValue(n.y);
  const edges = data.map((d) => {
    const s = nodeById[d[SOURCE]];
    const e = nodeById[d[TARGET]];
    const [x1, y1, x2, y2] = [px(s), py(s), px(e), py(e)];
    const len = Math.hypot(x2 - x1, y2 - y1);
    let curve = 0;
    let worst = 0;
    nodes.forEach((n) => {
      if (n === s || n === e) return;
      const u = ((px(n) - x1) * (x2 - x1) + (py(n) - y1) * (y2 - y1)) / (len * len);
      if (u <= 0 || u >= 1) return;
      const cross = ((px(n) - x1) * (y2 - y1) - (py(n) - y1) * (x2 - x1)) / len;
      const need = n.radius + 34 - Math.abs(cross);
      if (need > worst) {
        worst = need;
        curve = (-Math.sign(cross) * 2 * need) / len;
      }
    });
    return { d, s, e, x1, y1, x2, y2, len, curve };
  });
  const below = {};
  nodes.forEach((n) => {
    const angles = [];
    edges.forEach((g) => {
      if (g.s === n || g.e === n) {
        const o = g.s === n ? g.e : g.s;
        angles.push(Math.atan2(py(o) - py(n), px(o) - px(n)));
      }
    });
    const clear = (dir) => Math.min(...angles.map((a) => Math.abs(Math.atan2(Math.sin(a - dir), Math.cos(a - dir)))));
    // Points of every edge (bezier sampled) that fall inside a label box on one side
    const hits = (sign) => {
      const cy = py(n) + sign * (n.radius + 18);
      const half = n.id.length * 5 + 6;
      let count = 0;
      edges.forEach((g) => {
        const cx = (g.x1 + g.x2) / 2 - ((g.y2 - g.y1) / g.len) * g.len * g.curve;
        const cyc = (g.y1 + g.y2) / 2 + ((g.x2 - g.x1) / g.len) * g.len * g.curve;
        for (let k = 0; k <= 40; k++) {
          const u = k / 40;
          const bx = (1 - u) ** 2 * g.x1 + 2 * (1 - u) * u * cx + u * u * g.x2;
          const by = (1 - u) ** 2 * g.y1 + 2 * (1 - u) * u * cyc + u * u * g.y2;
          if (Math.abs(bx - px(n)) < half && Math.abs(by - cy) < 18) count += 1;
        }
      });
      return count;
    };
    const [hBelow, hAbove] = [hits(1), hits(-1)];
    below[n.id] = hBelow !== hAbove ? hBelow < hAbove : clear(Math.PI / 2) >= clear(-Math.PI / 2);
  });
  return { edges, below, px, py };
}

let plan = null;

// --- Directed-edge plugin: arrows + node labels around the scatter dataset ---
const directedEdgesPlugin = {
  id: "directedEdges",
  beforeDatasetsDraw(chart) {
    const {
      ctx,
      scales: { x: xScale, y: yScale },
    } = chart;
    plan = planGeometry(xScale, yScale);
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.fillStyle = t.inkSoft;
    ctx.globalAlpha = 0.65;
    const arrowSpread = Math.PI / 7;

    plan.edges.forEach(({ d, s, e, x1, y1, x2, y2, len, curve }) => {
      const weight = d[WEIGHT];
      ctx.lineWidth = 1.2 + weight * 0.7;
      const arrowLength = 12 + weight;

      if (curve === 0) {
        const angle = Math.atan2(y2 - y1, x2 - x1);
        const startX = x1 + Math.cos(angle) * s.radius;
        const startY = y1 + Math.sin(angle) * s.radius;
        const endX = x2 - Math.cos(angle) * (e.radius + 10);
        const endY = y2 - Math.sin(angle) * (e.radius + 10);

        ctx.beginPath();
        ctx.moveTo(startX, startY);
        ctx.lineTo(endX, endY);
        ctx.stroke();
        drawArrowhead(ctx, endX, endY, angle, arrowLength, arrowSpread);
        return;
      }

      // Quadratic bezier with its control point perpendicular to the straight line
      const ctrlX = (x1 + x2) / 2 + (-(y2 - y1) / len) * len * curve;
      const ctrlY = (y1 + y2) / 2 + ((x2 - x1) / len) * len * curve;
      const startAngle = Math.atan2(ctrlY - y1, ctrlX - x1);
      const endAngle = Math.atan2(y2 - ctrlY, x2 - ctrlX);
      const startX = x1 + Math.cos(startAngle) * s.radius;
      const startY = y1 + Math.sin(startAngle) * s.radius;
      const endX = x2 - Math.cos(endAngle) * (e.radius + 10);
      const endY = y2 - Math.sin(endAngle) * (e.radius + 10);

      ctx.beginPath();
      ctx.moveTo(startX, startY);
      ctx.quadraticCurveTo(ctrlX, ctrlY, endX, endY);
      ctx.stroke();
      drawArrowhead(ctx, endX, endY, endAngle, arrowLength, arrowSpread);
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = "600 16px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = plan ? "middle" : "top";
    nodes.forEach((n) => {
      const sign = plan.below[n.id] ? 1 : -1;
      ctx.fillText(n.id, plan.px(n), plan.py(n) + sign * (n.radius + 18));
    });
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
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
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { display: false, min: -0.6, max: layerCount - 1 + 0.6 },
      y: { display: false, min: -0.8, max: rows - 1 + 0.8 },
    },
  },
  plugins: [directedEdgesPlugin],
});
