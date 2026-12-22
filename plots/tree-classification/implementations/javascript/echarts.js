// anyplot.ai
// tree-classification: Fitted Classification Tree Diagram with Split Rules
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const YES = "yes"; // the branch answer drawn on the left
const MIX_FLOOR = 0.22; // tone of the least pure node: share of the class color blended over the page

// Short helpers: hex blending and the ink with the higher contrast on a fill
const hexRgb = (c) => [0, 1, 2].map((k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16));
const blend = (bg, fg, a) =>
  "#" + hexRgb(bg).map((b, k) => Math.round(b + (hexRgb(fg)[k] - b) * a).toString(16).padStart(2, "0")).join("");
const luminance = (c) =>
  hexRgb(c)
    .map((v) => v / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    .reduce((s, v, k) => s + v * [0.2126, 0.7152, 0.0722][k], 0);
const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);

// Columns: set these to your data's column names
const NODE_ID = "Node";  // role: node_id
const PARENT_ID = "Parent";  // role: parent_id
const BRANCH = "Branch";  // role: branch
const SPLIT_RULE = "Split rule";  // role: split_rule
const N_SAMPLES = "Customers";  // role: n_samples
const PREDICTION = "Predicted outcome";  // role: prediction
const CLASS_SHARE = "Class share";  // role: class_share

// Data: replace this block with your own records, one object per row
// A purchase model fitted to 1,000 invented online-shop customers
const data = [
  { [NODE_ID]: "n1", [PARENT_ID]: null, [BRANCH]: null, [SPLIT_RULE]: "recency_days <= 45", [N_SAMPLES]: 1000, [PREDICTION]: "no purchase", [CLASS_SHARE]: 0.66 },
  { [NODE_ID]: "n2", [PARENT_ID]: "n1", [BRANCH]: "yes", [SPLIT_RULE]: "visits_90d >= 3", [N_SAMPLES]: 412, [PREDICTION]: "purchase", [CLASS_SHARE]: 0.641 },
  { [NODE_ID]: "n3", [PARENT_ID]: "n1", [BRANCH]: "no", [SPLIT_RULE]: "tenure_months >= 24", [N_SAMPLES]: 588, [PREDICTION]: "no purchase", [CLASS_SHARE]: 0.871 },
  { [NODE_ID]: "n4", [PARENT_ID]: "n2", [BRANCH]: "yes", [SPLIT_RULE]: "cart_adds_30d >= 2", [N_SAMPLES]: 236, [PREDICTION]: "purchase", [CLASS_SHARE]: 0.78 },
  { [NODE_ID]: "n5", [PARENT_ID]: "n2", [BRANCH]: "no", [SPLIT_RULE]: "email_opens_30d >= 4", [N_SAMPLES]: 176, [PREDICTION]: "no purchase", [CLASS_SHARE]: 0.545 },
  { [NODE_ID]: "n6", [PARENT_ID]: "n3", [BRANCH]: "yes", [SPLIT_RULE]: "avg_order_eur >= 80", [N_SAMPLES]: 140, [PREDICTION]: "no purchase", [CLASS_SHARE]: 0.657 },
  { [NODE_ID]: "n7", [PARENT_ID]: "n3", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 448, [PREDICTION]: "no purchase", [CLASS_SHARE]: 0.9375 },
  { [NODE_ID]: "n8", [PARENT_ID]: "n4", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 150, [PREDICTION]: "purchase", [CLASS_SHARE]: 0.887 },
  { [NODE_ID]: "n9", [PARENT_ID]: "n4", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 86, [PREDICTION]: "purchase", [CLASS_SHARE]: 0.593 },
  { [NODE_ID]: "n10", [PARENT_ID]: "n5", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 64, [PREDICTION]: "purchase", [CLASS_SHARE]: 0.656 },
  { [NODE_ID]: "n11", [PARENT_ID]: "n5", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 112, [PREDICTION]: "no purchase", [CLASS_SHARE]: 0.661 },
  { [NODE_ID]: "n12", [PARENT_ID]: "n6", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 52, [PREDICTION]: "purchase", [CLASS_SHARE]: 0.615 },
  { [NODE_ID]: "n13", [PARENT_ID]: "n6", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 88, [PREDICTION]: "no purchase", [CLASS_SHARE]: 0.818 },
];

// Plot: reads only data and the constants above
// Rows are keyed by position, so a repeated node ID still draws; a parent ID points at its first row
const rowOf = new Map();
data.forEach((d, i) => {
  if (!rowOf.has(d[NODE_ID])) rowOf.set(d[NODE_ID], i);
});
const parentRow = data.map((d, i) => {
  const p = d[PARENT_ID] == null ? undefined : rowOf.get(d[PARENT_ID]);
  return p === i ? undefined : p;
});
const childrenOf = data.map(() => []);
parentRow.forEach((p, i) => {
  if (p !== undefined) childrenOf[p].push(i);
});
// The yes child goes left; the rest keep the data's order
childrenOf.forEach((kids) => kids.sort((a, b) => (data[b][BRANCH] === YES) - (data[a][BRANCH] === YES)));

// Tidy layout: leaves take successive slots left to right, a parent sits over the middle of its children;
// roots come first, then any row a parent cycle left unreached
const slot = new Map();
const depth = new Map();
let nextSlot = 0;
const starts = [...data.keys()].sort((a, b) => (parentRow[a] !== undefined) - (parentRow[b] !== undefined));
starts.forEach((start) => {
  if (depth.has(start)) return;
  const stack = [[start, 0, null]];
  while (stack.length) {
    const [row, level, placed] = stack.pop();
    if (placed) {
      slot.set(row, (slot.get(placed[0]) + slot.get(placed[placed.length - 1])) / 2);
      continue;
    }
    const kids = childrenOf[row].filter((k) => !depth.has(k));
    depth.set(row, level);
    kids.forEach((k) => depth.set(k, level + 1));
    if (!kids.length) slot.set(row, nextSlot++);
    else {
      stack.push([row, level, kids]);
      kids
        .slice()
        .reverse()
        .forEach((k) => stack.push([k, level + 1, null]));
    }
  }
});

// Classes: color by predicted class, a stronger tone for a purer node
const classes = [...new Set(data.map((d) => d[PREDICTION]).filter((c) => c != null))];
const classColor = new Map(classes.map((c, i) => [c, t.palette[i]]));
const chanceShare = 1 / Math.max(classes.length, 2);
const toneOf = (share) =>
  MIX_FLOOR + (1 - MIX_FLOOR) * Math.min(1, Math.max(0, (share - chanceShare) / (1 - chanceShare)));

// Text and box sizes derived from the canvas, the number of leaves and the longest line
const { width: W, height: H } = window.ANYPLOT_SIZE;
const leafCount = Math.max(nextSlot, 1);
const levels = Math.max(...depth.values()) + 1;
const pad = 40;
const top = 175;
const bottom = 70;
const fmtCount = (v) => (v == null ? "–" : Math.round(v).toLocaleString("en-US"));
const fmtShare = (v) => (v == null ? "–" : `${Math.round(v * 100)}%`);
const lines = (d) => [
  d[SPLIT_RULE] ?? `→ ${d[PREDICTION] ?? "–"}`,
  `n = ${fmtCount(d[N_SAMPLES])}`,
  `${d[PREDICTION] ?? "–"} · ${fmtShare(d[CLASS_SHARE])}`,
];
const ctx = document.createElement("canvas").getContext("2d");
const baseFont = 15;
ctx.font = `600 ${baseFont}px sans-serif`;
const widest = Math.max(...data.flatMap((d) => lines(d).map((s) => ctx.measureText(s).width)));
// Boxes as wide as the longest line, unless the leaves need them narrower to keep a gap between them
const boxW = Math.min(widest + 28, (W - 2 * pad) / (1 + 1.12 * (leafCount - 1)));
const fontSize = Math.max(9, Math.min(baseFont, Math.floor((baseFont * (boxW - 28)) / widest)));
const boxH = fontSize * 4.6;
const spacingX = leafCount > 1 ? (W - 2 * pad - boxW) / (leafCount - 1) : 0;
const spacingY = levels > 1 ? (H - top - bottom - boxH) / (levels - 1) : 0;
const centerX = (s) => (leafCount > 1 ? pad + boxW / 2 + s * spacingX : W / 2);
const centerY = (lv) => top + boxH / 2 + lv * spacingY;

const nodes = data.map((d, i) => {
  const base = classColor.get(d[PREDICTION]) ?? t.inkSoft;
  const fill = d[CLASS_SHARE] == null ? t.elevatedBg : blend(t.pageBg, base, toneOf(d[CLASS_SHARE]));
  const textColor = contrast(fill, t.ink) >= contrast(fill, t.pageBg) ? t.ink : t.pageBg;
  const [rule, count, pred] = lines(d);
  return {
    name: `${i}: ${d[NODE_ID]}`,
    x: centerX(slot.get(i)),
    y: centerY(depth.get(i)),
    category: Math.max(classes.indexOf(d[PREDICTION]), 0),
    itemStyle: { color: fill, borderColor: base, borderWidth: 2.5 },
    label: {
      formatter: `{rule|${rule}}\n{body|${count}}\n{body|${pred}}`,
      rich: {
        rule: { color: textColor, fontSize, fontWeight: 600, lineHeight: fontSize * 1.45 },
        body: { color: textColor, fontSize: fontSize * 0.93, lineHeight: fontSize * 1.35 },
      },
    },
  };
});

const links = data
  .map((d, i) => [d, i])
  .filter(([, i]) => parentRow[i] !== undefined)
  .map(([d, i]) => ({
    source: parentRow[i],
    target: i,
    label: { show: d[BRANCH] != null, formatter: d[BRANCH] ?? "" },
  }));

const xs = nodes.map((n) => n.x);
const ys = nodes.map((n) => n.y);
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Online-Shop Purchase Model · tree-classification · javascript · echarts · anyplot.ai",
    subtext: `Each box: split rule (leaves: predicted outcome), ${N_SAMPLES.toLowerCase()} in the node, predicted outcome and its share · stronger fill = purer node · yes branch on the left`,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
    itemGap: 10,
  },
  legend: {
    top: 96,
    left: "center",
    icon: "roundRect",
    itemWidth: 30,
    itemHeight: 18,
    itemGap: 32,
    data: classes,
    formatter: (name) => `${PREDICTION}: ${name}`,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  series: [
    {
      type: "graph",
      layout: "none",
      left: Math.min(...xs),
      top: Math.min(...ys),
      width: Math.max(Math.max(...xs) - Math.min(...xs), 1),
      height: Math.max(Math.max(...ys) - Math.min(...ys), 1),
      categories: classes.map((c) => ({ name: c, itemStyle: { color: classColor.get(c) } })),
      symbol: "roundRect",
      symbolSize: [boxW, boxH],
      label: { show: true, position: "inside", align: "center" },
      edgeSymbol: ["none", "none"],
      lineStyle: { color: t.inkSoft, width: 2.2, opacity: 0.85, curveness: 0 },
      edgeLabel: {
        position: "middle",
        color: t.ink,
        fontSize: 14,
        fontWeight: 600,
        backgroundColor: t.pageBg,
        borderColor: t.inkSoft,
        borderWidth: 1,
        borderRadius: 4,
        padding: [3, 8],
      },
      emphasis: { disabled: true },
      data: nodes,
      links,
    },
  ],
});
