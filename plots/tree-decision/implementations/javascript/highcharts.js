// anyplot.ai
// tree-decision: Decision Tree Visualization with Probabilities
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Core Highcharts only ships an upward triangle; register a right-pointing
// variant so terminal (payoff) nodes read as "flow exits here".
Highcharts.SVGRenderer.prototype.symbols.triangleright = (x, y, w, h) => [
  "M",
  x,
  y,
  "L",
  x,
  y + h,
  "L",
  x + w,
  y + h / 2,
  "Z",
];

const fmtMoney = (v) => `${v < 0 ? "-" : ""}$${Math.abs(v)}k`;
const hexToRgba = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r},${g},${b},${alpha})`;
};

// Columns: set these to your data's column names
const NODE_ID = "node_id"; // role: node_id
const NODE_TYPE = "node_type"; // role: node_type
const PARENT_ID = "parent_id"; // role: parent_id
const BRANCH_LABEL = "branch_label"; // role: branch_label
const PROBABILITY = "probability"; // role: probability
const PAYOFF = "payoff"; // role: payoff
const EMV = "emv"; // role: emv
const PRUNED = "pruned"; // role: pruned

// Data: two-stage R&D investment decision, values in $ thousands
const data = [
  { [NODE_ID]: "Invest in R&D?", [NODE_TYPE]: "decision", [PARENT_ID]: null, [BRANCH_LABEL]: null, [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 421, [PRUNED]: false },
  { [NODE_ID]: "Technical Success?", [NODE_TYPE]: "chance", [PARENT_ID]: "Invest in R&D?", [BRANCH_LABEL]: "Invest in R&D", [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 421, [PRUNED]: false },
  { [NODE_ID]: "No Investment", [NODE_TYPE]: "terminal", [PARENT_ID]: "Invest in R&D?", [BRANCH_LABEL]: "Don't Invest", [PROBABILITY]: null, [PAYOFF]: 0, [EMV]: 0, [PRUNED]: true },
  { [NODE_ID]: "Launch Product?", [NODE_TYPE]: "decision", [PARENT_ID]: "Technical Success?", [BRANCH_LABEL]: "Success", [PROBABILITY]: 0.7, [PAYOFF]: null, [EMV]: 730, [PRUNED]: false },
  { [NODE_ID]: "R&D Failure", [NODE_TYPE]: "terminal", [PARENT_ID]: "Technical Success?", [BRANCH_LABEL]: "Failure", [PROBABILITY]: 0.3, [PAYOFF]: -300, [EMV]: -300, [PRUNED]: false },
  { [NODE_ID]: "Market Demand", [NODE_TYPE]: "chance", [PARENT_ID]: "Launch Product?", [BRANCH_LABEL]: "Launch", [PROBABILITY]: null, [PAYOFF]: null, [EMV]: 730, [PRUNED]: false },
  { [NODE_ID]: "Shelve Product", [NODE_TYPE]: "terminal", [PARENT_ID]: "Launch Product?", [BRANCH_LABEL]: "Don't Launch", [PROBABILITY]: null, [PAYOFF]: -50, [EMV]: -50, [PRUNED]: true },
  { [NODE_ID]: "High Demand", [NODE_TYPE]: "terminal", [PARENT_ID]: "Market Demand", [BRANCH_LABEL]: "High Demand", [PROBABILITY]: 0.5, [PAYOFF]: 1200, [EMV]: 1200, [PRUNED]: false },
  { [NODE_ID]: "Medium Demand", [NODE_TYPE]: "terminal", [PARENT_ID]: "Market Demand", [BRANCH_LABEL]: "Medium Demand", [PROBABILITY]: 0.3, [PAYOFF]: 500, [EMV]: 500, [PRUNED]: false },
  { [NODE_ID]: "Low Demand", [NODE_TYPE]: "terminal", [PARENT_ID]: "Market Demand", [BRANCH_LABEL]: "Low Demand", [PROBABILITY]: 0.2, [PAYOFF]: -100, [EMV]: -100, [PRUNED]: false },
];

// Plot: reads only data and the constants above
const nodeById = Object.fromEntries(data.map((n) => [n[NODE_ID], n]));
const edges = data.filter((n) => nodeById[n[PARENT_ID]] !== undefined);
const childrenOf = (n) => edges.filter((k) => k[PARENT_ID] === n[NODE_ID]);
const isLeaf = (n) => childrenOf(n).length === 0;

// Layout from the tree: x = depth, leaves take consecutive rows from the top
// in row order, and every inner node sits at the mean row of its children.
const layout = {};
let nextRow = data.filter(isLeaf).length - 1;
const place = (n, depth) => {
  if (layout[n[NODE_ID]]) return layout[n[NODE_ID]].slot;
  layout[n[NODE_ID]] = { stage: depth, slot: 0 };
  const rows = childrenOf(n).map((k) => place(k, depth + 1));
  const row = rows.length ? rows.reduce((a, b) => a + b) / rows.length : nextRow--;
  layout[n[NODE_ID]].slot = row;
  return row;
};
data.filter((n) => nodeById[n[PARENT_ID]] === undefined).forEach((n) => place(n, 0));
const maxStage = Math.max(...Object.values(layout).map((p) => p.stage));
const maxSlot = Math.max(...Object.values(layout).map((p) => p.slot));

const DECISION_COLOR = t.palette[0]; // brand green, first series
const CHANCE_COLOR = t.palette[1];
const TERMINAL_COLOR = t.ink; // neutral anchor for terminal endpoints
const PRUNE_COLOR = t.palette[4]; // Imprint red, rejected branches

const toPoint = (n, fillColor) => ({
  x: layout[n[NODE_ID]].stage,
  y: layout[n[NODE_ID]].slot,
  marker: { fillColor, lineColor: t.pageBg },
  custom: {
    label: n[NODE_ID],
    valueLabel:
      isLeaf(n)
        ? `Payoff: ${fmtMoney(n[PAYOFF])}`
        : `EMV: ${fmtMoney(n[EMV])}`,
  },
});

// One legend series per node type, in shape and color
const nodeStyles = [
  { type: "decision", name: "Decision node (square)", symbol: "square", radius: 19, color: DECISION_COLOR, fill: () => DECISION_COLOR },
  { type: "chance", name: "Chance node (circle)", symbol: "circle", radius: 19, color: CHANCE_COLOR, fill: () => CHANCE_COLOR },
  { type: "terminal", name: "Terminal node (triangle)", symbol: "triangleright", radius: 21, color: TERMINAL_COLOR, fill: (n) => (n[PRUNED] ? hexToRgba(TERMINAL_COLOR, 0.4) : TERMINAL_COLOR) },
];

// Core Highcharts has no tree/link series: branches are SVG paths drawn in
// the render event, mapped through the axes so they align with the markers.
let customEls = [];

function drawBranches(chart) {
  customEls.forEach((el) => el.destroy());
  customEls = [];

  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];

  edges.forEach((child) => {
    const parent = nodeById[child[PARENT_ID]];
    const from = layout[parent[NODE_ID]];
    const to = layout[child[NODE_ID]];
    const x1 = xAxis.toPixels(from.stage);
    const y1 = yAxis.toPixels(from.slot);
    const x2 = xAxis.toPixels(to.stage);
    const y2 = yAxis.toPixels(to.slot);
    const pruned = child[PRUNED];

    const line = chart.renderer
      .path(["M", x1, y1, "L", x2, y2])
      .attr({
        stroke: pruned ? PRUNE_COLOR : t.inkSoft,
        "stroke-width": pruned ? 2 : 2.5,
        dashstyle: pruned ? "Dash" : "Solid",
        opacity: pruned ? 0.55 : 0.9,
        zIndex: 1,
      })
      .add();
    customEls.push(line);

    const midX = (x1 + x2) / 2;
    const midY = (y1 + y2) / 2;
    const labelText =
      child[BRANCH_LABEL] +
      (child[PROBABILITY] != null
        ? ` (p=${child[PROBABILITY].toFixed(2)})`
        : "");
    // Page-colored chip so the connector never strikes through the label
    const label = chart.renderer
      .label(labelText, 0, 0)
      .css({ color: t.inkSoft, fontSize: "13px" })
      .attr({ fill: t.pageBg, padding: 3, zIndex: 3 })
      .add();
    const box = label.getBBox();
    label.attr({ x: midX - box.width / 2, y: midY - box.height - 2 });
    customEls.push(label);

    if (pruned) {
      const cross = chart.renderer
        .text("✖", midX, midY + 22)
        .css({ color: PRUNE_COLOR, fontSize: "20px", fontWeight: "700" })
        .attr({ zIndex: 3 })
        .add();
      cross.translate(-cross.getBBox().width / 2, 0);
      customEls.push(cross);
    }
  });
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      render() {
        drawBranches(this);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "tree-decision · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Two-stage R&D investment decision · values in $ thousands · dashed red = pruned (rejected) branch",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -0.6,
    max: maxStage + 0.6,
    startOnTick: false,
    endOnTick: false,
    visible: false,
  },
  yAxis: {
    min: -0.9,
    max: maxSlot + 0.9,
    startOnTick: false,
    endOnTick: false,
    visible: false,
    title: { text: null },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 19, lineWidth: 2, symbol: "circle" },
      dataLabels: [
        {
          enabled: true,
          y: -32,
          formatter() {
            return this.point.custom.label;
          },
          style: {
            color: t.ink,
            fontSize: "14px",
            fontWeight: "600",
            textOutline: "none",
          },
        },
        {
          enabled: true,
          y: 34,
          formatter() {
            return this.point.custom.valueLabel;
          },
          style: {
            color: t.inkSoft,
            fontSize: "13px",
            fontWeight: "400",
            textOutline: "none",
          },
        },
      ],
    },
  },
  series: nodeStyles.map((st) => ({
    name: st.name,
    type: "scatter",
    color: st.color,
    marker: { symbol: st.symbol, radius: st.radius },
    data: data
      .filter((n) => n[NODE_TYPE] === st.type)
      .map((n) => toPoint(n, st.fill(n))),
  })),
});
