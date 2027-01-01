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

// Right-align terminal payoffs into one column: a shallower terminal's branch
// bends at its structural depth and runs level along its own row to the column,
// so the outcomes fill the canvas evenly and no two branches cross.
const displayCoords = {};
nodes.forEach((n) => {
  const c = coords[n[NODE_ID]];
  displayCoords[n[NODE_ID]] = isLeaf(n) && c.x < maxDepth ? { x: maxDepth, y: c.y } : c;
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
  decision: { pointStyle: "rect", color: t.palette[0], radius: 17, rotation: 0, legend: "Decision", name: "Decision node" },
  chance: { pointStyle: "circle", color: t.palette[1], radius: 17, rotation: 0, legend: "Chance", name: "Chance node" },
  terminal: { pointStyle: "triangle", color: t.palette[2], radius: 19, rotation: 90, legend: "Terminal (payoff)", name: "Terminal" },
};
// A node type the table names differently falls back on the tree's structure
const styleKey = (n) => (NODE_STYLE[n[NODE_TYPE]] ? n[NODE_TYPE] : isLeaf(n) ? "terminal" : "chance");
const styleOf = (n) => NODE_STYLE[styleKey(n)];

const nodeDatasets = Object.entries(NODE_STYLE).map(([type, style]) => ({
  data: nodes
    .filter((n) => styleKey(n) === type)
    .map((n) => ({ x: displayCoords[n[NODE_ID]].x, y: displayCoords[n[NODE_ID]].y, node: n })),
  showLine: false,
  pointStyle: style.pointStyle,
  pointRadius: style.radius,
  pointRotation: style.rotation,
  // Pruned nodes fade by mixing into the page color, so branches never show through them
  pointBackgroundColor: (ctx) => (ctx.raw?.node?.[PRUNED] ? mixWithPage(style.color, 0.3) : style.color),
  pointBorderColor: (ctx) => withAlpha(t.ink, ctx.raw?.node?.[PRUNED] ? 0.3 : 1),
  pointBorderWidth: 2,
  // A hovered node keeps its size and look; the tooltip carries the feedback
  pointHoverRadius: style.radius,
  pointHoverBackgroundColor: (ctx) => (ctx.raw?.node?.[PRUNED] ? mixWithPage(style.color, 0.3) : style.color),
  pointHoverBorderColor: (ctx) => withAlpha(t.ink, ctx.raw?.node?.[PRUNED] ? 0.3 : 1),
  pointHoverBorderWidth: 2,
}));

// Branch (edge) datasets, drawn first so nodes sit on top. One dataset per
// branch: parent -> its own position -> (terminals) level along its row to the
// outcome column, so the dash pattern runs unbroken to the triangle.
const edgeDatasets = nodes
  .filter((n) => n[NODE_ID] !== root)
  .map((child) => {
    const bend = coords[child[NODE_ID]];
    const end = displayCoords[child[NODE_ID]];
    return {
      data: end === bend ? [coords[child[PARENT_ID]], bend] : [coords[child[PARENT_ID]], bend, end],
      showLine: true,
      borderColor: withAlpha(t.inkSoft, child[PRUNED] ? 0.35 : 0.9),
      borderWidth: child[PRUNED] ? 2 : 2.5,
      borderDash: child[PRUNED] ? [8, 6] : [],
      pointRadius: 0,
      pointHoverRadius: 0,
      pointHitRadius: 0,
      fill: false,
      tension: 0,
    };
  });

// Pixel geometry helpers for placing text clear of the branches
const distPointSeg = (px, py, a, b) => {
  const vx = b.x - a.x;
  const vy = b.y - a.y;
  const len2 = vx * vx + vy * vy || 1;
  const s = Math.max(0, Math.min(1, ((px - a.x) * vx + (py - a.y) * vy) / len2));
  return Math.hypot(px - (a.x + s * vx), py - (a.y + s * vy));
};
const segHitsRect = (a, b, r) => {
  const corners = [
    { x: r.x0, y: r.y0 },
    { x: r.x1, y: r.y0 },
    { x: r.x1, y: r.y1 },
    { x: r.x0, y: r.y1 },
  ];
  const side = (p) => (b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x);
  const signs = corners.map(side);
  const crossesLine = signs.some((s) => s > 0) && signs.some((s) => s < 0);
  const overlapsBox =
    Math.max(a.x, b.x) >= r.x0 && Math.min(a.x, b.x) <= r.x1 && Math.max(a.y, b.y) >= r.y0 && Math.min(a.y, b.y) <= r.y1;
  return crossesLine && overlapsBox;
};
const rectSegDist = (r, a, b) => {
  if (segHitsRect(a, b, r)) return 0;
  const corners = [
    { x: r.x0, y: r.y0 },
    { x: r.x1, y: r.y0 },
    { x: r.x1, y: r.y1 },
    { x: r.x0, y: r.y1 },
  ];
  const ends = [a, b].map((p) => {
    const cx = Math.max(r.x0, Math.min(p.x, r.x1));
    const cy = Math.max(r.y0, Math.min(p.y, r.y1));
    return Math.hypot(p.x - cx, p.y - cy);
  });
  return Math.min(...ends, ...corners.map((c) => distPointSeg(c.x, c.y, a, b)));
};
const rectGap = (r, q) => Math.hypot(Math.max(r.x0 - q.x1, q.x0 - r.x1, 0), Math.max(r.y0 - q.y1, q.y0 - r.y1, 0));

const CLEAR = 6; // minimum pixel gap between an EMV label and any branch
const EMV_FONT = "600 14px sans-serif";

// Custom draw: branch labels, rejected-option crosses, EMV/payoff text
const annotationsPlugin = {
  id: "decisionTreeAnnotations",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const toPx = (p) => ({ x: scales.x.getPixelForValue(p.x), y: scales.y.getPixelForValue(p.y) });
    ctx.save();

    // Every branch as pixel segments, for the clearance checks
    const branchRows = nodes.filter((n) => n[NODE_ID] !== root);
    const segments = branchRows.flatMap((child) => {
      const pts = [coords[child[PARENT_ID]], coords[child[NODE_ID]], displayCoords[child[NODE_ID]]].map(toPx);
      return [
        [pts[0], pts[1]],
        [pts[1], pts[2]],
      ];
    });
    const obstacles = [];

    branchRows.forEach((child) => {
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
      const lx = midX + nx * dist;
      const ly = midY + ny * dist;
      ctx.fillStyle = withAlpha(t.inkSoft, alpha);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, lx, ly);
      obstacles.push({ x0: lx - halfW, x1: lx + halfW, y0: ly - halfH, y1: ly + halfH });

      // The red cross marks only a rejected option of a decision node
      // (its branch carries no probability; a chance node's branches do)
      if (child[PRUNED] && child[PROBABILITY] == null) {
        ctx.font = "bold 18px sans-serif";
        ctx.fillStyle = "#AE3030";
        ctx.fillText("✕", midX, midY);
        obstacles.push({ x0: midX - 9, x1: midX + 9, y0: midY - 9, y1: midY + 9 });
      }
    });

    // Node markers count as obstacles for the EMV text, too
    const markers = nodes.map((n) => {
      const c = toPx(displayCoords[n[NODE_ID]]);
      const r = styleOf(n).radius + 1;
      return { x0: c.x - r, x1: c.x + r, y0: c.y - r, y1: c.y + r };
    });

    nodes.forEach((node) => {
      const c = toPx(displayCoords[node[NODE_ID]]);
      ctx.fillStyle = withAlpha(t.ink, node[PRUNED] ? 0.4 : 1);
      ctx.font = EMV_FONT;

      if (isLeaf(node)) {
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(fmtMoney(node[PAYOFF]), c.x + 26, c.y);
        return;
      }

      // EMV sits directly above or below its node: take the first spot (nearest
      // first, below before above) that is CLEAR px from every branch, label and marker
      const text = `EMV ${fmtMoney(node[EMV])}`;
      const halfW = ctx.measureText(text).width / 2;
      const r = styleOf(node).radius;
      let best = null;
      for (const gap of [6, 10, 16, 24, 34]) {
        for (const dir of [1, -1]) {
          const y0 = dir > 0 ? c.y + r + gap : c.y - r - gap - 16;
          const box = { x0: c.x - halfW, x1: c.x + halfW, y0, y1: y0 + 16 };
          const branchGap = Math.min(...segments.map(([a, b]) => rectSegDist(box, a, b)));
          const otherGap = Math.min(
            ...obstacles.map((o) => rectGap(box, o)),
            ...markers.map((m) => rectGap(box, m))
          );
          const score = Math.min(branchGap, otherGap + CLEAR);
          if (best === null || score > best.score) best = { score, box };
          if (branchGap >= CLEAR && otherGap >= 2) {
            best = { score: Infinity, box };
            break;
          }
        }
        if (best.score === Infinity) break;
      }
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(text, c.x, (best.box.y0 + best.box.y1) / 2);
      obstacles.push(best.box);
    });

    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("✕ rejected option · dashed, faded branch = pruned", 12, chart.height - 8);

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const TITLE = "tree-decision · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "scatter",
  // Chart.js paints dataset 0 last, so nodes are listed first to sit above the branches
  data: { datasets: [...nodeDatasets, ...edgeDatasets] },
  plugins: [annotationsPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    layout: { padding: { top: 8, right: 60, bottom: 30, left: 8 } },
    plugins: {
      tooltip: {
        // Only the node datasets answer; branch datasets are helpers
        filter: (item) => item.datasetIndex < nodeDatasets.length,
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        borderWidth: 1,
        titleColor: t.ink,
        bodyColor: t.ink,
        bodyFont: { size: 15 },
        displayColors: false,
        callbacks: {
          title: () => "",
          label: (item) => {
            const n = item.raw.node;
            if (isLeaf(n)) return `${styleOf(n).name}, payoff ${fmtMoney(n[PAYOFF])}`;
            return `${styleOf(n).name}, EMV ${fmtMoney(n[EMV])}`;
          },
        },
      },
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
        onClick: () => {},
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
