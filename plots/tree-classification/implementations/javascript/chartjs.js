// anyplot.ai
// tree-classification: Fitted Classification Tree Diagram with Split Rules
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const BOX_HALF_WIDTH = 0.46; // in leaf slots: the boxes nearly touch, never overlap
const BOX_HALF_HEIGHT = 0.23; // in tree levels
const YES = "yes"; // the branch answer drawn on the left

// Columns: set these to your data's column names
const NODE_ID = "Node";  // role: node_id
const PARENT_ID = "Parent";  // role: parent_id
const BRANCH = "Branch";  // role: branch
const SPLIT_RULE = "Split rule";  // role: split_rule
const N_SAMPLES = "Applicants";  // role: n_samples
const PREDICTION = "Predicted outcome";  // role: prediction
const CLASS_SHARE = "Class share";  // role: class_share

// Data: replace this block with your own records, one object per row
// A fitted credit scoring tree over 2,000 invented loan applicants
const data = [
  { [NODE_ID]: "n1", [PARENT_ID]: null, [BRANCH]: null, [SPLIT_RULE]: "debt_to_income <= 0.36", [N_SAMPLES]: 2000, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.71 },
  { [NODE_ID]: "n2", [PARENT_ID]: "n1", [BRANCH]: "yes", [SPLIT_RULE]: "late_payments_12m <= 1", [N_SAMPLES]: 1260, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.82 },
  { [NODE_ID]: "n3", [PARENT_ID]: "n1", [BRANCH]: "no", [SPLIT_RULE]: "income_k >= 55", [N_SAMPLES]: 740, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.51 },
  { [NODE_ID]: "n4", [PARENT_ID]: "n2", [BRANCH]: "yes", [SPLIT_RULE]: "history_years >= 3", [N_SAMPLES]: 1080, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.90 },
  { [NODE_ID]: "n5", [PARENT_ID]: "n2", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 180, [PREDICTION]: "defaulted", [CLASS_SHARE]: 0.67 },
  { [NODE_ID]: "n6", [PARENT_ID]: "n3", [BRANCH]: "yes", [SPLIT_RULE]: "savings_months >= 4", [N_SAMPLES]: 500, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.66 },
  { [NODE_ID]: "n7", [PARENT_ID]: "n3", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 240, [PREDICTION]: "defaulted", [CLASS_SHARE]: 0.79 },
  { [NODE_ID]: "n8", [PARENT_ID]: "n4", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 860, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.95 },
  { [NODE_ID]: "n9", [PARENT_ID]: "n4", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 220, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.68 },
  { [NODE_ID]: "n10", [PARENT_ID]: "n6", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 240, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.88 },
  { [NODE_ID]: "n11", [PARENT_ID]: "n6", [BRANCH]: "no", [SPLIT_RULE]: "loan_to_value <= 0.8", [N_SAMPLES]: 260, [PREDICTION]: "defaulted", [CLASS_SHARE]: 0.54 },
  { [NODE_ID]: "n12", [PARENT_ID]: "n11", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 150, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.60 },
  { [NODE_ID]: "n13", [PARENT_ID]: "n11", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 110, [PREDICTION]: "defaulted", [CLASS_SHARE]: 0.73 },
];

// Plot: reads only data and the constants above
// Tree structure: children per parent, the yes branch first so it lands on the left
const ids = new Set(data.map((d) => d[NODE_ID]));
const children = new Map(data.map((d) => [d[NODE_ID], []]));
data.forEach((d) => {
  if (d[PARENT_ID] != null && ids.has(d[PARENT_ID])) children.get(d[PARENT_ID]).push(d);
});
children.forEach((kids) => kids.sort((a, b) => (a[BRANCH] === YES ? 0 : 1) - (b[BRANCH] === YES ? 0 : 1)));
const roots = data.filter((d) => d[PARENT_ID] == null || !ids.has(d[PARENT_ID]));

// Layout: leaves take consecutive slots left to right, a parent sits centred over its children
const depth = new Map();
const xPos = new Map();
const preorder = [];
const stack = roots.slice().reverse().map((r) => [r, 0]);
while (stack.length) {
  const [node, level] = stack.pop();
  if (depth.has(node[NODE_ID])) continue;
  depth.set(node[NODE_ID], level);
  preorder.push(node);
  children.get(node[NODE_ID]).slice().reverse().forEach((kid) => stack.push([kid, level + 1]));
}
let nextSlot = 0;
preorder.forEach((node) => {
  if (children.get(node[NODE_ID]).length === 0) xPos.set(node[NODE_ID], nextSlot++);
});
preorder.slice().reverse().forEach((node) => {
  const kids = children.get(node[NODE_ID]).filter((k) => xPos.has(k[NODE_ID]));
  if (kids.length) xPos.set(node[NODE_ID], kids.reduce((s, k) => s + xPos.get(k[NODE_ID]), 0) / kids.length);
});
const maxDepth = Math.max(...depth.values());
const yOf = (node) => -depth.get(node[NODE_ID]);

// Colour: predicted class picks the Imprint hue, purity blends it from the page colour to full strength
const classes = [...new Set(preorder.map((d) => d[PREDICTION]))];
// past the eight Imprint hues a class takes the neutral ink instead of a recycled hue
const classColor = new Map(classes.map((c, i) => [c, t.palette[i] ?? t.inkSoft]));
const chan = (hex, k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
const mix = (from, to, f) =>
  "#" + [0, 1, 2].map((k) => Math.round(chan(from, k) + (chan(to, k) - chan(from, k)) * f).toString(16).padStart(2, "0")).join("");
const luminance = (hex) =>
  [0, 1, 2]
    .map((k) => chan(hex, k) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((s, c, k) => s + c * [0.2126, 0.7152, 0.0722][k], 0);
const chanceShare = 1 / Math.max(2, classes.length);
const fillOf = (node) => {
  const share = node[CLASS_SHARE];
  const purity = Number.isFinite(share) ? Math.min(1, Math.max(0, (share - chanceShare) / (1 - chanceShare))) : 0;
  return mix(t.pageBg, classColor.get(node[PREDICTION]), 0.22 + 0.78 * purity);
};
// Text on a fill takes whichever of the theme's two inks (ink, page colour) contrasts more
const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);
const textInkOf = (fill) => (contrast(fill, t.ink) >= contrast(fill, t.pageBg) ? t.ink : t.pageBg);
const fmtCount = (n) => (Number.isFinite(n) ? String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ",") : "–");
const fmtShare = (s) => (Number.isFinite(s) ? s.toFixed(2) : "–");

// Datasets: elbow edges as one gapped line, every node as a filled closed outline
const edgePoints = [];
preorder.forEach((node) => {
  children.get(node[NODE_ID]).forEach((kid) => {
    const px = xPos.get(node[NODE_ID]);
    const cx = xPos.get(kid[NODE_ID]);
    const mid = (yOf(node) + yOf(kid)) / 2;
    edgePoints.push(
      { x: px, y: yOf(node) - BOX_HALF_HEIGHT },
      { x: px, y: mid },
      { x: cx, y: mid },
      { x: cx, y: yOf(kid) + BOX_HALF_HEIGHT },
      { x: cx, y: null },
    );
  });
});
const edgeDataset = {
  label: "edges",
  data: edgePoints,
  showLine: true,
  spanGaps: false,
  borderColor: t.inkSoft,
  borderWidth: 2.5,
  pointRadius: 0,
  pointHitRadius: 0,
  fill: false,
  order: 2,
};
const nodeDatasets = preorder.map((node) => {
  const x = xPos.get(node[NODE_ID]);
  const y = yOf(node);
  return {
    label: node[NODE_ID],
    data: [
      { x: x - BOX_HALF_WIDTH, y: y + BOX_HALF_HEIGHT },
      { x: x + BOX_HALF_WIDTH, y: y + BOX_HALF_HEIGHT },
      { x: x + BOX_HALF_WIDTH, y: y - BOX_HALF_HEIGHT },
      { x: x - BOX_HALF_WIDTH, y: y - BOX_HALF_HEIGHT },
      { x: x - BOX_HALF_WIDTH, y: y + BOX_HALF_HEIGHT },
    ],
    showLine: true,
    fill: "shape",
    backgroundColor: fillOf(node),
    borderColor: classColor.get(node[PREDICTION]),
    borderWidth: 2.5,
    borderJoinStyle: "round",
    pointRadius: 0,
    pointHitRadius: 0,
    order: 1,
  };
});
// Node centres carry the hover tooltip in the interactive view
const centreDataset = {
  label: "nodes",
  data: preorder.map((node) => ({ x: xPos.get(node[NODE_ID]), y: yOf(node), node })),
  pointRadius: 0,
  pointHoverRadius: 0,
  pointHitRadius: 40,
  order: 0,
};

// Text inside the nodes and on the branches, sized to the room one leaf slot has
const nodeText = {
  id: "nodeText",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const slotPx = Math.abs(scales.x.getPixelForValue(1) - scales.x.getPixelForValue(0));
    const levelPx = Math.abs(scales.y.getPixelForValue(1) - scales.y.getPixelForValue(0));
    const size = Math.max(10, Math.min(17, slotPx / 13, levelPx / 9));
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    preorder.forEach((node) => {
      const cx = scales.x.getPixelForValue(xPos.get(node[NODE_ID]));
      const cy = scales.y.getPixelForValue(yOf(node));
      const isLeaf = children.get(node[NODE_ID]).length === 0;
      const lines = isLeaf
        ? [[node[PREDICTION], `700 ${size * 1.12}px sans-serif`], [`n = ${fmtCount(node[N_SAMPLES])}`, `${size}px sans-serif`], [`share ${fmtShare(node[CLASS_SHARE])}`, `${size}px sans-serif`]]
        : [[node[SPLIT_RULE] ?? "", `700 ${size}px sans-serif`], [`n = ${fmtCount(node[N_SAMPLES])}`, `${size}px sans-serif`], [`${node[PREDICTION]} · ${fmtShare(node[CLASS_SHARE])}`, `${size}px sans-serif`]];
      ctx.fillStyle = textInkOf(fillOf(node));
      lines.forEach(([text, font], i) => {
        ctx.font = font;
        ctx.fillText(text, cx, cy + (i - 1) * size * 1.35);
      });
    });
    ctx.font = `italic 600 ${size}px sans-serif`;
    preorder.forEach((node) => {
      children.get(node[NODE_ID]).forEach((kid) => {
        if (kid[BRANCH] == null) return;
        const lx = scales.x.getPixelForValue(xPos.get(kid[NODE_ID]));
        const ly = scales.y.getPixelForValue((yOf(node) + 3 * yOf(kid)) / 4 + BOX_HALF_HEIGHT / 2);
        const w = ctx.measureText(kid[BRANCH]).width + size * 0.8;
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(lx - w / 2, ly - size * 0.75, w, size * 1.5);
        ctx.fillStyle = t.ink;
        ctx.fillText(kid[BRANCH], lx, ly);
      });
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Loan Repayment Model · tree-classification · javascript · chartjs · anyplot.ai";
new Chart(canvas, {
  type: "scatter",
  data: { datasets: [edgeDataset, ...nodeDatasets, centreDataset] },
  plugins: [nodeText],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 16, right: 16, bottom: 12 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: Math.round(22 * Math.min(1, 67 / title.length)), weight: "600" },
        padding: { top: 10, bottom: 8 },
      },
      legend: {
        position: "top",
        onClick: null,
        title: { display: true, text: `${PREDICTION} (stronger tone = purer node)`, color: t.ink, font: { size: 15 } },
        labels: {
          color: t.ink,
          font: { size: 15 },
          boxWidth: 30,
          boxHeight: 18,
          generateLabels: () =>
            classes.map((c) => ({ text: c, fillStyle: classColor.get(c), strokeStyle: classColor.get(c), lineWidth: 0, fontColor: t.ink })),
        },
      },
      tooltip: {
        filter: (item) => item.dataset.label === "nodes",
        callbacks: {
          title: (items) => items[0].raw.node[SPLIT_RULE] ?? `Leaf: ${items[0].raw.node[PREDICTION]}`,
          label: (item) => [
            `${N_SAMPLES}: ${fmtCount(item.raw.node[N_SAMPLES])}`,
            `${PREDICTION}: ${item.raw.node[PREDICTION]}`,
            `${CLASS_SHARE}: ${fmtShare(item.raw.node[CLASS_SHARE])}`,
          ],
        },
      },
    },
    scales: {
      x: { type: "linear", display: false, min: -0.5, max: Math.max(0, nextSlot - 1) + 0.5 },
      y: { type: "linear", display: false, min: -maxDepth - BOX_HALF_HEIGHT - 0.08, max: BOX_HALF_HEIGHT + 0.08 },
    },
  },
});
