// anyplot.ai
// network-directed: Directed Network Graph
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Importing module"; // role: source
const TARGET = "Imported-by module"; // role: target
const WEIGHT = "Coupling strength"; // role: weight

// Data: replace this block with your own edge list, one object per edge. An
// edge means "SOURCE is imported by TARGET", so the arrow flows from the
// dependency toward the dependent module.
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

// Plot: reads only data and the constants above
// Layered layout: a node's column is the longest path of imports leading to
// it (a cycle stops the relaxation after one pass per node); rows inside a
// column follow the mean row of their sources, so edges stay short.
const ids = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const nodes = ids.map((id) => ({ id, x: 0, y: 0, degree: 0 }));
const nodeById = Object.fromEntries(nodes.map((n) => [n.id, n]));
for (let pass = 0; pass < ids.length; pass++) {
  data.forEach((d) => {
    nodeById[d[TARGET]].x = Math.min(ids.length - 1, Math.max(nodeById[d[TARGET]].x, nodeById[d[SOURCE]].x + 1));
  });
}
const ROW_GAP = 1.3; // vertical spacing between rows, in layout units
const columns = [...new Set(nodes.map((n) => n.x))].sort((a, b) => a - b);
const maxRows = Math.max(...columns.map((c) => nodes.filter((n) => n.x === c).length));
columns.forEach((c) => {
  const members = nodes.filter((n) => n.x === c);
  const meanSourceY = (n) => {
    const src = data.filter((d) => d[TARGET] === n.id).map((d) => nodeById[d[SOURCE]].y);
    return src.length ? src.reduce((a, b) => a + b, 0) / src.length : null;
  };
  members.forEach((n) => (n.key = meanSourceY(n)));
  members.sort((a, b) => (a.key ?? 0) - (b.key ?? 0));
  members.forEach((n, i) => (n.y = ((maxRows - 1) / 2 + (i - (members.length - 1) / 2)) * ROW_GAP));
});

// Node radius scales with total degree (in + out): hub modules read as larger.
data.forEach((d) => {
  nodeById[d[SOURCE]].degree += 1;
  nodeById[d[TARGET]].degree += 1;
});
nodes.forEach((n) => (n.radius = 22 + n.degree * 4));

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Arrowhead helper ---------------------------------------------------------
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

// --- Directed-edge plugin: arrows + node labels around the scatter dataset ---
const directedEdgesPlugin = {
  id: "directedEdges",
  beforeDatasetsDraw(chart) {
    const {
      ctx,
      scales: { x: xScale, y: yScale },
    } = chart;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.fillStyle = t.inkSoft;
    ctx.globalAlpha = 0.65;
    const arrowSpread = Math.PI / 7;

    const px = (n) => [xScale.getPixelForValue(n.x), yScale.getPixelForValue(n.y)];
    data.forEach((row) => {
      const s = nodeById[row[SOURCE]];
      const d = nodeById[row[TARGET]];
      const weight = row[WEIGHT];
      const [x1, y1] = px(s);
      const [x2, y2] = px(d);
      // Bow the edge only when the straight line would pass close to another
      // node: take the smallest bend (either side) that clears every node.
      const clearance = (c) => {
        const len = Math.hypot(x2 - x1, y2 - y1);
        const cx = (x1 + x2) / 2 - ((y2 - y1) / len) * len * c;
        const cy = (y1 + y2) / 2 + ((x2 - x1) / len) * len * c;
        let worst = Infinity;
        for (let k = 1; k < 24; k++) {
          const u = k / 24;
          const bx = (1 - u) ** 2 * x1 + 2 * u * (1 - u) * cx + u * u * x2;
          const by = (1 - u) ** 2 * y1 + 2 * u * (1 - u) * cy + u * u * y2;
          nodes.forEach((n) => {
            if (n === s || n === d) return;
            const [nx, ny] = px(n);
            worst = Math.min(worst, Math.hypot(bx - nx, by - ny) - n.radius);
            // the label sits just below or above the node: keep the edge off both
            worst = Math.min(worst, Math.hypot(bx - nx, by - ny - n.radius - 18) - 30, Math.hypot(bx - nx, by - ny + n.radius + 18) - 30);
          });
        }
        return worst;
      };
      const bends = [0, 0.12, -0.12, 0.2, -0.2, 0.28, -0.28, 0.36, -0.36, 0.45, -0.45, 0.55, -0.55];
      const curve = bends.find((c) => clearance(c) > 24) ?? bends.reduce((a, b) => (clearance(b) > clearance(a) ? b : a));
      const lineWidth = 1.2 + weight * 0.7;
      const arrowLength = 12 + weight;
      ctx.lineWidth = lineWidth;

      if (curve === 0) {
        const angle = Math.atan2(y2 - y1, x2 - x1);
        const startX = x1 + Math.cos(angle) * s.radius;
        const startY = y1 + Math.sin(angle) * s.radius;
        const endX = x2 - Math.cos(angle) * (d.radius + 10);
        const endY = y2 - Math.sin(angle) * (d.radius + 10);

        ctx.beginPath();
        ctx.moveTo(startX, startY);
        ctx.lineTo(endX, endY);
        ctx.stroke();
        drawArrowhead(ctx, endX, endY, angle, arrowLength, arrowSpread);
        return;
      }

      // Quadratic bezier: control point offset perpendicular to the
      // straight source->target line, bowing the edge clear of nodes it
      // would otherwise pass close to.
      const dx = x2 - x1;
      const dy = y2 - y1;
      const len = Math.hypot(dx, dy);
      const midX = (x1 + x2) / 2;
      const midY = (y1 + y2) / 2;
      const perpX = -dy / len;
      const perpY = dx / len;
      const ctrlX = midX + perpX * len * curve;
      const ctrlY = midY + perpY * len * curve;

      // Tangent at t=0 points from the node center toward the control
      // point; tangent at t=1 points from the control point toward the
      // target center -- exact for a quadratic bezier, so trimming and the
      // arrowhead angle both stay aligned with the drawn curve.
      const startAngle = Math.atan2(ctrlY - y1, ctrlX - x1);
      const endAngle = Math.atan2(y2 - ctrlY, x2 - ctrlX);
      const startX = x1 + Math.cos(startAngle) * s.radius;
      const startY = y1 + Math.sin(startAngle) * s.radius;
      const endX = x2 - Math.cos(endAngle) * (d.radius + 10);
      const endY = y2 - Math.sin(endAngle) * (d.radius + 10);

      ctx.beginPath();
      ctx.moveTo(startX, startY);
      ctx.quadraticCurveTo(ctrlX, ctrlY, endX, endY);
      ctx.stroke();
      drawArrowhead(ctx, endX, endY, endAngle, arrowLength, arrowSpread);
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const {
      ctx,
      scales: { x: xScale, y: yScale },
    } = chart;
    ctx.save();
    ctx.font = "700 19px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    nodes.forEach((n) => {
      const nx = xScale.getPixelForValue(n.x);
      const ny = yScale.getPixelForValue(n.y);
      // Put the label on the side (below or above) where fewer edges attach
      // within 55 degrees of the vertical, so arrows stay out of the text.
      const crowd = [0, 0];
      data.forEach((row) => {
        const other = row[SOURCE] === n.id ? nodeById[row[TARGET]] : row[TARGET] === n.id ? nodeById[row[SOURCE]] : null;
        if (!other) return;
        const dy = yScale.getPixelForValue(other.y) - ny;
        const dx = xScale.getPixelForValue(other.x) - nx;
        if (Math.abs(Math.atan2(Math.abs(dx), Math.abs(dy))) < (55 * Math.PI) / 180) crowd[dy > 0 ? 0 : 1] += 1;
      });
      const above = crowd[1] < crowd[0];
      ctx.textBaseline = above ? "bottom" : "top";
      ctx.fillText(n.id, nx, above ? ny - n.radius - 8 : ny + n.radius + 8);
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
      x: { display: false, min: -0.6, max: columns[columns.length - 1] + 0.6 },
      y: { display: false, min: -0.8, max: (maxRows - 1) * ROW_GAP + 0.7 },
    },
  },
  plugins: [directedEdgesPlugin],
});
