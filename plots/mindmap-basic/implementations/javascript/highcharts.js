// anyplot.ai
// mindmap-basic: Mind Map with Colored Branches
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NODE = "Node";  // role: node
const PARENT = "Parent";  // role: parent
const LABEL = "Label";  // role: label
const ORDER = "Sibling order";  // role: sibling_order

// Data: replace this block with your own records, one object per row
const data = [
  { [NODE]: "sale", [PARENT]: null, [LABEL]: "Holiday sale plan", [ORDER]: null },
  { [NODE]: "inventory", [PARENT]: "sale", [LABEL]: "Inventory", [ORDER]: 1 },
  { [NODE]: "pricing", [PARENT]: "sale", [LABEL]: "Pricing", [ORDER]: 2 },
  { [NODE]: "marketing", [PARENT]: "sale", [LABEL]: "Marketing", [ORDER]: 3 },
  { [NODE]: "staffing", [PARENT]: "sale", [LABEL]: "Staffing", [ORDER]: 4 },
  { [NODE]: "floor", [PARENT]: "sale", [LABEL]: "Store floor", [ORDER]: 5 },
  { [NODE]: "checkout", [PARENT]: "sale", [LABEL]: "Checkout", [ORDER]: 6 },
  { [NODE]: "forecast", [PARENT]: "inventory", [LABEL]: "Demand forecast", [ORDER]: 1 },
  { [NODE]: "orders", [PARENT]: "inventory", [LABEL]: "Supplier orders", [ORDER]: 2 },
  { [NODE]: "lead_times", [PARENT]: "orders", [LABEL]: "Lead times", [ORDER]: 1 },
  { [NODE]: "bulk", [PARENT]: "orders", [LABEL]: "Bulk discounts", [ORDER]: 2 },
  { [NODE]: "returns", [PARENT]: "inventory", [LABEL]: "Overstock returns", [ORDER]: 3 },
  { [NODE]: "tiers", [PARENT]: "pricing", [LABEL]: "Discount tiers", [ORDER]: 1 },
  { [NODE]: "storewide", [PARENT]: "tiers", [LABEL]: "20% storewide", [ORDER]: 1 },
  { [NODE]: "doorbusters", [PARENT]: "tiers", [LABEL]: "Doorbusters", [ORDER]: 2 },
  { [NODE]: "match", [PARENT]: "pricing", [LABEL]: "Price-match policy", [ORDER]: 2 },
  { [NODE]: "margin", [PARENT]: "pricing", [LABEL]: "Margin check", [ORDER]: 3 },
  { [NODE]: "email", [PARENT]: "marketing", [LABEL]: "Email campaign", [ORDER]: 1 },
  { [NODE]: "social", [PARENT]: "marketing", [LABEL]: "Social posts", [ORDER]: 2 },
  { [NODE]: "reels", [PARENT]: "social", [LABEL]: "Countdown reels", [ORDER]: 1 },
  { [NODE]: "guides", [PARENT]: "social", [LABEL]: "Gift guides", [ORDER]: 2 },
  { [NODE]: "window", [PARENT]: "marketing", [LABEL]: "Window display", [ORDER]: 3 },
  { [NODE]: "shifts", [PARENT]: "staffing", [LABEL]: "Extra shifts", [ORDER]: 1 },
  { [NODE]: "hires", [PARENT]: "staffing", [LABEL]: "Seasonal hires", [ORDER]: 2 },
  { [NODE]: "interviews", [PARENT]: "hires", [LABEL]: "Interviews", [ORDER]: 1 },
  { [NODE]: "training", [PARENT]: "hires", [LABEL]: "Training day", [ORDER]: 2 },
  { [NODE]: "wrap", [PARENT]: "floor", [LABEL]: "Gift wrap station", [ORDER]: 1 },
  { [NODE]: "endcaps", [PARENT]: "floor", [LABEL]: "End-cap displays", [ORDER]: 2 },
  { [NODE]: "queues", [PARENT]: "floor", [LABEL]: "Queue lanes", [ORDER]: 3 },
  { [NODE]: "registers", [PARENT]: "checkout", [LABEL]: "Extra registers", [ORDER]: 1 },
  { [NODE]: "mobile_pos", [PARENT]: "checkout", [LABEL]: "Mobile POS", [ORDER]: 2 },
  { [NODE]: "gift_cards", [PARENT]: "checkout", [LABEL]: "Gift cards", [ORDER]: 3 },
  { [NODE]: "bonus", [PARENT]: "gift_cards", [LABEL]: "Bonus card offer", [ORDER]: 1 },
];

// Plot: reads only data and the constants above
// Tree from node and parent; children sorted by sibling order, unordered ones keep the data's order
const rows = data.filter((d) => d[NODE] != null);
const ids = new Set(rows.map((d) => String(d[NODE])));
const isRoot = (d) => d[PARENT] == null || d[PARENT] === "" || !ids.has(String(d[PARENT]));
const root = rows.find(isRoot);
const nodes = new Map(rows.map((d, i) => [String(d[NODE]), {
  id: String(d[NODE]), label: String(d[LABEL] ?? d[NODE]), order: Number.isFinite(d[ORDER]) ? d[ORDER] : Infinity,
  index: i, children: [], depth: 0,
}]));
rows.filter((d) => d !== root && !isRoot(d))
  .forEach((d) => nodes.get(String(d[PARENT])).children.push(nodes.get(String(d[NODE]))));
nodes.forEach((n) => n.children.sort((a, b) => a.order - b.order || a.index - b.index));
const center = nodes.get(String(root[NODE]));

// Branch, depth and the depth-first leaf order of every node, with an explicit stack
const branches = center.children;
const plan = [];
branches.forEach((b, bi) => {
  const stack = [[b, 1]];
  while (stack.length) {
    const [n, depth] = stack.pop();
    Object.assign(n, { depth, branch: bi });
    plan.push(n);
    [...n.children].reverse().forEach((c) => stack.push([c, depth + 1]));
  }
});
const maxDepth = Math.max(1, ...plan.map((n) => n.depth));

// Sizes in CSS px: font and line width fall with depth
const fontSize = (depth) => Math.max(14, 20 - 2 * depth);
const lineWidth = (depth) => Math.max(1.5, 9 * 0.55 ** (depth - 1));
const textWidth = (label, depth) => label.length * fontSize(depth) * (depth === 1 ? 0.58 : 0.52);

// Main branches split evenly: the first half on the right (top to bottom), the rest on the left (bottom to top), clockwise
const nRight = Math.ceil(branches.length / 2);
branches.forEach((b, bi) => { b.side = bi < nRight ? 1 : -1; });
plan.forEach((n) => { n.side = branches[n.branch].side; });

// Canvas geometry: the axes run in CSS px around the central topic
const { width: W, height: H } = window.ANYPLOT_SIZE;
const margin = [64, 24, 24, 24];
const plotW = W - margin[1] - margin[3];
const plotH = H - margin[0] - margin[2];
const centerFont = 22;
const centerHalf = (center.label.length * centerFont * 0.6) / 2 + 18;

// Columns: each depth starts where the widest label of the depth before ends, plus an even gap that fills the width
const colWidth = Array.from({ length: maxDepth + 1 }, (_, d) =>
  Math.max(0, ...plan.filter((n) => n.depth === d).map((n) => textWidth(n.label, d) + 12)));
const used = centerHalf + colWidth.reduce((a, b) => a + b, 0);
const gap = Math.max(36, Math.min(110, (plotW / 2 - used - 8) / maxDepth));
const colStart = [0];
for (let d = 1; d <= maxDepth; d += 1) colStart[d] = (d === 1 ? centerHalf : colStart[d - 1] + colWidth[d - 1]) + gap;

// Rows: leaves take one slot each in depth-first order, main branches are set apart by half a slot
[1, -1].forEach((side) => {
  const sideBranches = branches.filter((b) => b.side === side);
  const ordered = side === 1 ? sideBranches : [...sideBranches].reverse();
  const leafSlots = [];
  ordered.forEach((b, k) => {
    const offset = k * 0.6;
    plan.filter((n) => branches[n.branch] === b && n.children.length === 0)
      .forEach((n) => leafSlots.push([n, leafSlots.length + offset]));
  });
  const span = leafSlots.length ? leafSlots[leafSlots.length - 1][1] : 0;
  const slot = Math.min(64, (plotH - 40) / Math.max(1, span));
  leafSlots.forEach(([n, s]) => { n.y = (s - span / 2) * slot + 12; });
});
// A parent sits midway between its first and last child, set from the deepest level up
[...plan].sort((a, b) => b.depth - a.depth).forEach((n) => {
  if (n.children.length) n.y = (n.children[0].y + n.children[n.children.length - 1].y) / 2;
});

// Each idea: a curve from its parent's line end, then a straight line under its own label
plan.forEach((n) => {
  n.x0 = n.side * colStart[n.depth];
  const stub = n.children.length ? colWidth[n.depth] : textWidth(n.label, n.depth) + 12;
  n.x1 = n.x0 + n.side * stub;
});
const parentOf = new Map(plan.flatMap((n) => n.children.map((c) => [c, n])));
const curveSeries = plan.map((n) => {
  const p = parentOf.get(n);
  const [sx, sy] = p ? [p.x1, p.y] : [n.side * centerHalf * 0.75, 0];
  const pts = Array.from({ length: 33 }, (_, i) => {
    const s = i / 32;
    const u = 1 - s;
    const mx = (sx + n.x0) / 2;
    return [u ** 3 * sx + 3 * u * u * s * mx + 3 * u * s * s * mx + s ** 3 * n.x0,
      u ** 3 * sy + 3 * u * u * s * sy + 3 * u * s * s * n.y + s ** 3 * n.y];
  });
  return {
    type: "line", data: [...pts, [n.x1, n.y]], color: t.palette[n.branch], lineWidth: lineWidth(n.depth),
    zIndex: maxDepth - n.depth, enableMouseTracking: false, cropThreshold: Infinity,
  };
});

// Labels sit on their own line and read away from the center on each side
const labelSeries = {
  type: "scatter", name: "Ideas", marker: { enabled: false }, zIndex: maxDepth + 1,
  data: plan.map((n) => ({
    x: n.x0 + n.side * 6, y: n.y, name: n.label, branch: branches[n.branch].label,
    dataLabels: {
      align: n.side === 1 ? "left" : "right",
      style: { fontSize: `${fontSize(n.depth)}px`, fontWeight: n.depth === 1 ? "700" : "400" },
    },
  })),
  dataLabels: {
    enabled: true, format: "{point.name}", verticalAlign: "bottom", y: -3, padding: 0, crop: false,
    overflow: "allow", allowOverlap: true, style: { color: t.ink, textOutline: "none" },
  },
  tooltip: { headerFormat: "", pointFormat: "<b>{point.name}</b><br/>{point.branch}" },
};

// The central topic: a larger node in the neutral ink
const centerSeries = {
  type: "scatter", name: center.label, marker: { enabled: false }, zIndex: maxDepth + 2,
  data: [{ x: 0, y: 0, name: center.label }],
  dataLabels: {
    enabled: true, format: "{point.name}", align: "center", verticalAlign: "middle", y: 0, crop: false,
    overflow: "allow", backgroundColor: t.ink, borderRadius: 24, padding: 16,
    style: { color: t.pageBg, fontSize: `${centerFont}px`, fontWeight: "700", textOutline: "none" },
  },
  tooltip: { headerFormat: "", pointFormat: "<b>{point.name}</b>" },
};

const extentY = Math.max(plotH / 2, ...plan.map((n) => Math.abs(n.y) + 30));
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent", animation: false, margin, style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "mindmap-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  legend: { enabled: false },
  xAxis: {
    visible: false, min: -plotW / 2, max: plotW / 2, startOnTick: false, endOnTick: false,
    minPadding: 0, maxPadding: 0,
  },
  yAxis: {
    visible: false, reversed: true, min: -extentY, max: extentY, startOnTick: false, endOnTick: false,
    minPadding: 0, maxPadding: 0,
  },
  tooltip: { backgroundColor: t.elevatedBg, style: { color: t.ink, fontSize: "14px" } },
  plotOptions: {
    series: {
      animation: false, states: { inactive: { enabled: false }, hover: { lineWidthPlus: 0 } },
    },
    line: { marker: { enabled: false }, linecap: "round" },
  },
  series: [...curveSeries, labelSeries, centerSeries],
});
