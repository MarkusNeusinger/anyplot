// anyplot.ai
// tree-decision: Decision Tree Visualization with Probabilities
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NODE_ID = "node_id"; // role: node_id
const NODE_TYPE = "node_type"; // role: node_type
const PARENT_ID = "parent_id"; // role: parent_id
const BRANCH_LABEL = "branch_label"; // role: branch_label
const PROBABILITY = "probability"; // role: probability
const PAYOFF = "payoff"; // role: payoff
const EMV = "emv"; // role: emv
const PRUNED = "pruned"; // role: pruned

// Data: two-stage product-launch decision (values in $K)
// node_type: decision (square) | chance (circle) | terminal (triangle)
// pruned: true for branches rejected by EMV rollback at each decision node
const data = [
  { [NODE_ID]: "d0", [NODE_TYPE]: "decision", [PARENT_ID]: null, [BRANCH_LABEL]: null, [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 197, [PRUNED]: false },
  { [NODE_ID]: "c1", [NODE_TYPE]: "chance", [PARENT_ID]: "d0", [BRANCH_LABEL]: "Launch Full", [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 197, [PRUNED]: false },
  { [NODE_ID]: "c3", [NODE_TYPE]: "chance", [PARENT_ID]: "d0", [BRANCH_LABEL]: "Launch Regional", [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 80, [PRUNED]: true },
  { [NODE_ID]: "t7", [NODE_TYPE]: "terminal", [PARENT_ID]: "d0", [BRANCH_LABEL]: "Don't Launch", [PROBABILITY]: null, [PAYOFF]: 0, [EMV]: null, [PRUNED]: true },
  { [NODE_ID]: "d2", [NODE_TYPE]: "decision", [PARENT_ID]: "c1", [BRANCH_LABEL]: "High Demand", [PROBABILITY]: 0.6, [PAYOFF]: null, [EMV]: 395, [PRUNED]: false },
  { [NODE_ID]: "t4", [NODE_TYPE]: "terminal", [PARENT_ID]: "c1", [BRANCH_LABEL]: "Low Demand", [PROBABILITY]: 0.4, [PAYOFF]: -100, [EMV]: null, [PRUNED]: false },
  { [NODE_ID]: "c2", [NODE_TYPE]: "chance", [PARENT_ID]: "d2", [BRANCH_LABEL]: "Expand", [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 395, [PRUNED]: false },
  { [NODE_ID]: "t3", [NODE_TYPE]: "terminal", [PARENT_ID]: "d2", [BRANCH_LABEL]: "Maintain", [PROBABILITY]: null, [PAYOFF]: 300, [EMV]: null, [PRUNED]: true },
  { [NODE_ID]: "t1", [NODE_TYPE]: "terminal", [PARENT_ID]: "c2", [BRANCH_LABEL]: "Continues", [PROBABILITY]: 0.7, [PAYOFF]: 500, [EMV]: null, [PRUNED]: false },
  { [NODE_ID]: "t2", [NODE_TYPE]: "terminal", [PARENT_ID]: "c2", [BRANCH_LABEL]: "Declines", [PROBABILITY]: 0.3, [PAYOFF]: 150, [EMV]: null, [PRUNED]: false },
  { [NODE_ID]: "t5", [NODE_TYPE]: "terminal", [PARENT_ID]: "c3", [BRANCH_LABEL]: "High Demand", [PROBABILITY]: 0.5, [PAYOFF]: 120, [EMV]: null, [PRUNED]: true },
  { [NODE_ID]: "t6", [NODE_TYPE]: "terminal", [PARENT_ID]: "c3", [BRANCH_LABEL]: "Low Demand", [PROBABILITY]: 0.5, [PAYOFF]: 40, [EMV]: null, [PRUNED]: true },
];

// Plot: reads only data and the constants above
const allRows = data.filter((n) => n[NODE_ID] != null);
const root = (allRows.find((n) => n[PARENT_ID] == null) ?? allRows[0])[NODE_ID];
const childrenOf = new Map();
allRows.forEach((n) => {
  if (n[PARENT_ID] != null && n[NODE_ID] !== root) {
    if (!childrenOf.has(n[PARENT_ID])) childrenOf.set(n[PARENT_ID], []);
    childrenOf.get(n[PARENT_ID]).push(n[NODE_ID]);
  }
});

// Left-to-right tree layout: x = depth, y = post-order leaf position
const coords = {};
let leafCount = 0;
function layout(id, depth) {
  const kids = childrenOf.get(id) || [];
  if (kids.length === 0) {
    coords[id] = { x: depth, y: leafCount };
    leafCount += 1;
    return coords[id].y;
  }
  const y = kids.reduce((sum, k) => sum + layout(k, depth + 1), 0) / kids.length;
  coords[id] = { x: depth, y };
  return y;
}
layout(root, 0);
const nodes = allRows.filter((n) => coords[n[NODE_ID]]);
const isLeaf = (n) => !childrenOf.has(n[NODE_ID]);
const maxDepth = Math.max(...Object.values(coords).map((c) => c.x));

// Right-align terminal payoffs into one column (a dotted leader line bridges
// each shallower terminal's structural depth to the aligned column) so the
// tree's outcomes fill the canvas evenly instead of leaving empty pockets
// wherever a branch resolves before reaching the deepest stage.
const displayCoords = {};
const leaders = [];
nodes.forEach((n) => {
  const c = coords[n[NODE_ID]];
  if (isLeaf(n) && c.x < maxDepth) {
    displayCoords[n[NODE_ID]] = { x: maxDepth, y: c.y };
    leaders.push({ data: [c, displayCoords[n[NODE_ID]]] });
  } else {
    displayCoords[n[NODE_ID]] = c;
  }
});

const withAlpha = (hex, alpha) => {
  const h = hex.replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};
const mixWithPage = (hex, alpha) => {
  const ch = (h) => [0, 2, 4].map((i) => parseInt(h.replace("#", "").slice(i, i + 2), 16));
  const [fg, bg] = [ch(hex), ch(t.pageBg)];
  return `rgb(${fg.map((v, i) => Math.round(v * alpha + bg[i] * (1 - alpha))).join(", ")})`;
};
const fmtMoney = (v) => v == null ? "" : `${v < 0 ? "-$" : "$"}${Math.abs(v)}K`;
const edgeLabel = (child) =>
  child[PROBABILITY] != null ? `${child[BRANCH_LABEL]} (${Math.round(child[PROBABILITY] * 100)}%)` : child[BRANCH_LABEL];

// Node styling by type (Imprint palette, canonical order)
const NODE_STYLE = {
  decision: { pointStyle: "rect", color: t.palette[0], radius: 17, rotation: 0, legend: "Decision" },
  chance: { pointStyle: "circle", color: t.palette[1], radius: 17, rotation: 0, legend: "Chance" },
  terminal: { pointStyle: "triangle", color: t.palette[2], radius: 19, rotation: 90, legend: "Terminal (payoff)" },
};

const nodeDatasets = Object.entries(NODE_STYLE).map(([type, style]) => ({
  data: nodes
    .filter((n) => n[NODE_TYPE] === type)
    .map((n) => ({ x: displayCoords[n[NODE_ID]].x, y: displayCoords[n[NODE_ID]].y, node: n })),
  showLine: false,
  pointStyle: style.pointStyle,
  pointRadius: style.radius,
  pointRotation: style.rotation,
  // Pruned nodes fade by mixing into the page color, so branches never show through them
  pointBackgroundColor: (ctx) => (ctx.raw?.node?.[PRUNED] ? mixWithPage(style.color, 0.3) : style.color),
  pointBorderColor: (ctx) => withAlpha(t.ink, ctx.raw?.node?.[PRUNED] ? 0.3 : 1),
  pointBorderWidth: 2,
}));

// Branch (edge) datasets, drawn first so nodes sit on top
const edgeDatasets = nodes
  .filter((n) => n[NODE_ID] !== root)
  .map((child) => ({
    data: [coords[child[PARENT_ID]], coords[child[NODE_ID]]],
    showLine: true,
    borderColor: withAlpha(t.inkSoft, child[PRUNED] ? 0.35 : 0.9),
    borderWidth: child[PRUNED] ? 2 : 2.5,
    borderDash: child[PRUNED] ? [8, 6] : [],
    pointRadius: 0,
    fill: false,
    tension: 0,
  }));

// Leader lines: faint dotted guides from a terminal's true depth out to the
// aligned outcome column (a visual bridge, not a tree edge)
const leaderDatasets = leaders.map(({ data: pts }) => ({
  data: pts,
  showLine: true,
  borderColor: withAlpha(t.inkSoft, 0.22),
  borderWidth: 1,
  borderDash: [2, 3],
  pointRadius: 0,
  fill: false,
  tension: 0,
}));

// Custom draw: branch labels, pruned cross marks, EMV/payoff text
const annotationsPlugin = {
  id: "decisionTreeAnnotations",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();

    nodes
      .filter((n) => n[NODE_ID] !== root)
      .forEach((child) => {
        const parent = coords[child[PARENT_ID]];
        const point = coords[child[NODE_ID]];
        const midX = scales.x.getPixelForValue((parent.x + point.x) / 2);
        const midY = scales.y.getPixelForValue((parent.y + point.y) / 2);
        const alpha = child[PRUNED] ? 0.4 : 1;

        // Offset the label along the segment's upward normal so its box clears the line
        const label = edgeLabel(child);
        ctx.font = "15px sans-serif";
        const halfW = ctx.measureText(label).width / 2;
        const halfH = 9;
        const dx = scales.x.getPixelForValue(point.x) - scales.x.getPixelForValue(parent.x);
        const dy = scales.y.getPixelForValue(point.y) - scales.y.getPixelForValue(parent.y);
        const len = Math.hypot(dx, dy) || 1;
        const sign = dx >= 0 ? -1 : 1;
        const nx = (sign * -dy) / len;
        const ny = (sign * dx) / len;
        const dist = Math.abs(nx) * halfW + Math.abs(ny) * halfH + 5;
        ctx.fillStyle = withAlpha(t.inkSoft, alpha);
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(label, midX + nx * dist, midY + ny * dist);

        if (child[PRUNED]) {
          ctx.font = "bold 18px sans-serif";
          ctx.fillStyle = "#AE3030";
          ctx.textBaseline = "middle";
          ctx.fillText("✕", midX, midY);
        }
      });

    nodes.forEach((node) => {
      const p = displayCoords[node[NODE_ID]];
      const px = scales.x.getPixelForValue(p.x);
      const py = scales.y.getPixelForValue(p.y);
      ctx.fillStyle = withAlpha(t.ink, node[PRUNED] ? 0.4 : 1);
      ctx.font = "600 14px sans-serif";

      if (isLeaf(node)) {
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(fmtMoney(node[PAYOFF]), px + 26, py);
      } else {
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.fillText(`EMV ${fmtMoney(node[EMV])}`, px, py + 22);
      }
    });

    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("✕ dashed, faded branch = pruned (rejected) option", 12, chart.height - 8);

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const TITLE = "tree-decision · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "scatter",
  // Chart.js paints dataset 0 last, so nodes are listed first to sit above the branches
  data: { datasets: [...nodeDatasets, ...leaderDatasets, ...edgeDatasets] },
  plugins: [annotationsPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 60, bottom: 30, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 12, bottom: 12 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 15 },
          usePointStyle: true,
          generateLabels: () =>
            Object.values(NODE_STYLE).map((style) => ({
              text: style.legend,
              fontColor: t.ink,
              fillStyle: style.color,
              strokeStyle: style.color,
              pointStyle: style.pointStyle,
              rotation: style.rotation,
              lineWidth: 0,
            })),
        },
      },
    },
    scales: {
      x: { type: "linear", min: -0.5, max: maxDepth + 0.9, display: false },
      y: { min: -0.8, max: leafCount - 1 + 0.8, reverse: true, display: false },
    },
  },
});
