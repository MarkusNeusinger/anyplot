// anyplot.ai
// tree-decision: Decision Tree Visualization with Probabilities
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;

// Columns: set these to your data's column names
const NODE_ID = "node_id"; // role: node_id
const NODE_TYPE = "node_type"; // role: node_type
const PARENT_ID = "parent_id"; // role: parent_id
const BRANCH = "branch_label"; // role: branch_label
const PROBABILITY = "probability"; // role: probability
const PAYOFF = "payoff"; // role: payoff
const EMV = "emv"; // role: emv
const PRUNED = "pruned"; // role: pruned
const NODE_NAME = "name"; // role: extra

// Data: a two-stage product-launch investment decision, values in $ thousands.
// EMV is rolled back from the terminal payoffs: at a chance node it is the
// probability-weighted average of its children, at a decision node the best
// option's EMV (the losing option is pruned).
const data = [
  { [NODE_ID]: "d1", [NODE_TYPE]: "decision", [PARENT_ID]: null, [NODE_NAME]: "Launch investment?", [BRANCH]: null, [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 352, [PRUNED]: false },
  { [NODE_ID]: "t_hold", [NODE_TYPE]: "terminal", [PARENT_ID]: "d1", [NODE_NAME]: "Hold — no investment", [BRANCH]: "Don't invest", [PROBABILITY]: null, [PAYOFF]: 0, [EMV]: null, [PRUNED]: true },
  { [NODE_ID]: "c1", [NODE_TYPE]: "chance", [PARENT_ID]: "d1", [NODE_NAME]: "Market demand", [BRANCH]: "Invest", [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 352, [PRUNED]: false },
  { [NODE_ID]: "t_low", [NODE_TYPE]: "terminal", [PARENT_ID]: "c1", [NODE_NAME]: "Low demand", [BRANCH]: "Low demand", [PROBABILITY]: 0.4, [PAYOFF]: -80, [EMV]: null, [PRUNED]: false },
  { [NODE_ID]: "d2", [NODE_TYPE]: "decision", [PARENT_ID]: "c1", [NODE_NAME]: "Expand capacity?", [BRANCH]: "High demand", [PROBABILITY]: 0.6, [PAYOFF]: null, [EMV]: 640, [PRUNED]: false },
  { [NODE_ID]: "t_noexp", [NODE_TYPE]: "terminal", [PARENT_ID]: "d2", [NODE_NAME]: "Hold capacity", [BRANCH]: "Don't expand", [PROBABILITY]: null, [PAYOFF]: 300, [EMV]: null, [PRUNED]: true },
  { [NODE_ID]: "c2", [NODE_TYPE]: "chance", [PARENT_ID]: "d2", [NODE_NAME]: "Demand sustained?", [BRANCH]: "Expand", [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 640, [PRUNED]: false },
  { [NODE_ID]: "t_decline", [NODE_TYPE]: "terminal", [PARENT_ID]: "c2", [NODE_NAME]: "Demand declines", [BRANCH]: "Declines", [PROBABILITY]: 0.3, [PAYOFF]: 150, [EMV]: null, [PRUNED]: false },
  { [NODE_ID]: "t_sustain", [NODE_TYPE]: "terminal", [PARENT_ID]: "c2", [NODE_NAME]: "Demand sustained", [BRANCH]: "Sustained", [PROBABILITY]: 0.7, [PAYOFF]: 850, [EMV]: null, [PRUNED]: false },
];

// Plot: reads only data and the constants above
const money = (v) => `${v < 0 ? "-" : ""}$${Math.abs(v)}k`;

// Layout from the tree: depth sets the column, leaves are spread evenly down the
// canvas (last child on top), a parent sits at the mean height of its children.
const childrenOf = (id) => data.filter((d) => d[PARENT_ID] === id).reverse();
const depth = {};
const row = {};
let leafCount = 0;
const place = (id, level) => {
  if (id in depth) return; // a malformed table must not loop
  depth[id] = level;
  const kids = childrenOf(id);
  if (kids.length === 0) {
    row[id] = leafCount++;
    return;
  }
  kids.forEach((k) => place(k[NODE_ID], level + 1));
  row[id] = kids.reduce((sum, k) => sum + row[k[NODE_ID]], 0) / kids.length;
};
const ids = new Set(data.map((d) => d[NODE_ID]));
const roots = data.filter((d) => d[PARENT_ID] == null || !ids.has(d[PARENT_ID]));
roots.forEach((d) => place(d[NODE_ID], 0));
data.forEach((d) => place(d[NODE_ID], 0));
const isLeaf = (d) => childrenOf(d[NODE_ID]).length === 0;
const maxDepth = Math.max(...Object.values(depth));
const px = (id) => (0.08 + (0.79 * depth[id]) / maxDepth) * W;
const py = (id) => (0.2 + (0.64 * row[id]) / Math.max(1, leafCount - 1)) * H;

const SYMBOL = { decision: "rect", chance: "circle", terminal: "triangle" };
const SIZE = { decision: 52, chance: 52, terminal: [40, 40] };
const CATEGORY = { decision: 0, chance: 1, terminal: 2 };
const CATEGORY_NAMES = ["Decision node", "Chance node", "Terminal node"];
// Legend glyphs match the node shapes: square, circle, right-pointing triangle
const LEGEND_ICON = ["rect", "circle", "path://M0,0L10,5L0,10Z"];

const nodes = data.filter((d, i) => data.findIndex((e) => e[NODE_ID] === d[NODE_ID]) === i).map((d) => ({
  id: d[NODE_ID],
  name: d[NODE_NAME],
  x: px(d[NODE_ID]),
  y: py(d[NODE_ID]),
  symbol: SYMBOL[d[NODE_TYPE]] ?? "circle",
  symbolSize: SIZE[d[NODE_TYPE]] ?? 40,
  symbolRotate: isLeaf(d) ? -90 : 0, // right-pointing triangle
  category: (CATEGORY[d[NODE_TYPE]] ?? 1),
  itemStyle: { color: t.palette[(CATEGORY[d[NODE_TYPE]] ?? 1)], opacity: d[PRUNED] ? 0.4 : 1 },
  label: {
    show: true,
    position: "top",
    distance: isLeaf(d) ? 12 : 14,
    formatter:
      isLeaf(d)
        ? `{name|${d[NODE_NAME]}}\n{val|${money(d[PAYOFF])}}`
        : `{name|${d[NODE_NAME]}}\n{val|EMV ${money(d[EMV])}}`,
    rich: {
      name: { color: t.ink, fontSize: 14, fontWeight: 600, lineHeight: 18, align: "center" },
      val: { color: t.inkSoft, fontSize: 14, lineHeight: 16, align: "center" },
    },
  },
}));

const known = new Set(nodes.map((n) => n.id));
const branches = data.filter((d) => known.has(d[PARENT_ID]) && known.has(d[NODE_ID]) && d[PARENT_ID] !== d[NODE_ID]);
const links = branches.map((d) => {
  const branchText = d[PROBABILITY] !== null ? `${d[BRANCH]}\np = ${d[PROBABILITY].toFixed(2)}` : d[BRANCH];
  return {
    source: d[PARENT_ID],
    target: d[NODE_ID],
    lineStyle: {
      color: d[PRUNED] ? t.inkSoft : t.ink,
      width: d[PRUNED] ? 2 : 2.5,
      type: d[PRUNED] ? "dashed" : "solid",
      opacity: d[PRUNED] ? 0.45 : 0.85,
      curveness: 0,
    },
    label: {
      show: true,
      formatter: branchText,
      fontSize: 14,
      color: d[PRUNED] ? t.inkSoft : t.ink,
      opacity: d[PRUNED] ? 0.6 : 1,
    },
  };
});

// Double-strike on every pruned branch: two short slashes across the edge,
// placed past the branch label, three quarters of the way to the child.
const STRIKE_AT = 0.72;
const STRIKE_HALF = 15;
const STRIKE_GAP = 6;
const strikesFor = (toPixel) =>
  branches
  .filter((d) => d[PRUNED])
  .flatMap((d) => {
    const [x0, y0] = toPixel(d[PARENT_ID]);
    const [x1, y1] = toPixel(d[NODE_ID]);
    const len = Math.hypot(x1 - x0, y1 - y0);
    const [ux, uy] = [(x1 - x0) / len, (y1 - y0) / len];
    const [nx, ny] = [-uy, ux];
    return [-STRIKE_GAP, STRIKE_GAP].map((shift) => {
      const cx = x0 + (x1 - x0) * STRIKE_AT + ux * shift;
      const cy = y0 + (y1 - y0) * STRIKE_AT + uy * shift;
      // tilt the slash 35° off the edge's normal so it reads as a strike, not a tick
      const [sx, sy] = [nx * Math.cos(0.6) + ux * Math.sin(0.6), ny * Math.cos(0.6) + uy * Math.sin(0.6)];
      return {
        type: "line",
        shape: { x1: cx - sx * STRIKE_HALF, y1: cy - sy * STRIKE_HALF, x2: cx + sx * STRIKE_HALF, y2: cy + sy * STRIKE_HALF },
        style: { stroke: t.inkSoft, lineWidth: 3, lineCap: "round" },
        silent: true,
      };
    });
  });

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "tree-decision · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => (p.dataType === "edge" ? p.data.label.formatter.replace("\n", "<br/>") : p.name),
  },
  legend: {
    data: CATEGORY_NAMES.map((name, i) => ({ name, icon: LEGEND_ICON[i] })),
    top: 70,
    left: "center",
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemWidth: 16,
    itemHeight: 16,
  },
  series: [
    {
      type: "graph",
      layout: "none",
      roam: false,
      data: nodes,
      links: links,
      categories: CATEGORY_NAMES.map((name, i) => ({ name, itemStyle: { color: t.palette[i] } })),
      edgeSymbol: ["none", "arrow"],
      edgeSymbolSize: [0, 10],
      label: { show: true },
      emphasis: { disabled: true },
    },
  ],
});

// The graph series maps its x/y into the canvas itself, so the strike marks take
// their endpoints from the series' own pixel mapping.
const nodeById = Object.fromEntries(nodes.map((n) => [n.id, n]));
chart.setOption({
  graphic: [
    ...strikesFor((id) => chart.convertToPixel({ seriesIndex: 0 }, [nodeById[id].x, nodeById[id].y])),
    {
      type: "text",
      left: 40,
      bottom: 24,
      style: {
        text: "Dashed, faded, struck-through branches = rejected alternative (not on the optimal path)",
        fill: t.inkSoft,
        fontSize: 14,
      },
    },
  ],
});
chart.on("finished", () => {
  window.__anyplotReady = true;
});
