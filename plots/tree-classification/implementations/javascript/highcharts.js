// anyplot.ai
// tree-classification: Fitted Classification Tree Diagram with Split Rules
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const MIN_TONE = 0.22; // fill strength of a node whose class share is no better than a uniform guess
const FONT_PX = 15;
const NO_BRANCH = "no"; // the branch answer that goes to the right // node text size; box sizes are derived from it

// Columns: set these to your data's column names
const NODE = "Node"; // role: node_id
const PARENT = "Parent node"; // role: parent_id
const BRANCH = "Branch"; // role: branch
const RULE = "Split rule"; // role: split_rule
const SAMPLES = "Samples"; // role: n_samples
const PREDICTION = "Predicted class"; // role: prediction
const SHARE = "Class share"; // role: class_share

// Data: replace this block with your own records, one object per row
// A credit scoring tree fitted on 2,000 past loan applications (invented)
const data = [
  { [NODE]: "n1", [PARENT]: null, [BRANCH]: null, [RULE]: "debt_to_income <= 0.36", [SAMPLES]: 2000, [PREDICTION]: "approve", [SHARE]: 0.55 },
  { [NODE]: "n2", [PARENT]: "n1", [BRANCH]: "yes", [RULE]: "credit_score >= 680", [SAMPLES]: 1240, [PREDICTION]: "approve", [SHARE]: 0.758 },
  { [NODE]: "n3", [PARENT]: "n1", [BRANCH]: "no", [RULE]: "missed_payments_12m <= 1", [SAMPLES]: 760, [PREDICTION]: "manual review", [SHARE]: 0.421 },
  { [NODE]: "n4", [PARENT]: "n2", [BRANCH]: "yes", [RULE]: "loan_amount <= 25000", [SAMPLES]: 880, [PREDICTION]: "approve", [SHARE]: 0.898 },
  { [NODE]: "n5", [PARENT]: "n2", [BRANCH]: "no", [RULE]: null, [SAMPLES]: 360, [PREDICTION]: "approve", [SHARE]: 0.417 },
  { [NODE]: "n6", [PARENT]: "n3", [BRANCH]: "yes", [RULE]: "employment_years >= 2", [SAMPLES]: 430, [PREDICTION]: "manual review", [SHARE]: 0.512 },
  { [NODE]: "n7", [PARENT]: "n3", [BRANCH]: "no", [RULE]: null, [SAMPLES]: 330, [PREDICTION]: "decline", [SHARE]: 0.636 },
  { [NODE]: "n8", [PARENT]: "n4", [BRANCH]: "yes", [RULE]: null, [SAMPLES]: 610, [PREDICTION]: "approve", [SHARE]: 0.951 },
  { [NODE]: "n9", [PARENT]: "n4", [BRANCH]: "no", [RULE]: null, [SAMPLES]: 270, [PREDICTION]: "approve", [SHARE]: 0.778 },
  { [NODE]: "n10", [PARENT]: "n6", [BRANCH]: "yes", [RULE]: null, [SAMPLES]: 260, [PREDICTION]: "manual review", [SHARE]: 0.538 },
  { [NODE]: "n11", [PARENT]: "n6", [BRANCH]: "no", [RULE]: null, [SAMPLES]: 170, [PREDICTION]: "manual review", [SHARE]: 0.471 },
];

// Plot: reads only data and the constants above
const ids = new Set(data.map((d) => d[NODE]));
const byId = new Map(data.map((d) => [d[NODE], d]));
const children = new Map(data.map((d) => [d[NODE], []]));
data.forEach((d) => {
  if (d[PARENT] != null && ids.has(d[PARENT])) children.get(d[PARENT]).push(d[NODE]);
});
// the yes child sits on the left
children.forEach((list) =>
  list.sort((a, b) => (byId.get(a)[BRANCH] === NO_BRANCH) - (byId.get(b)[BRANCH] === NO_BRANCH)),
);
const roots = data.filter((d) => d[PARENT] == null || !ids.has(d[PARENT])).map((d) => d[NODE]);

// Tree layout: leaves take consecutive slots left to right, a parent sits centred over its children
const pos = new Map();
let nextSlot = 0;
const place = (id, depth) => {
  const kids = children.get(id);
  kids.forEach((k) => place(k, depth + 1));
  const x = kids.length ? (pos.get(kids[0]).x + pos.get(kids[kids.length - 1]).x) / 2 : nextSlot++;
  pos.set(id, { x, depth });
};
roots.forEach((r) => place(r, 0));
const maxDepth = Math.max(...[...pos.values()].map((p) => p.depth));

// Node text and box size
const classes = [...new Set(data.map((d) => d[PREDICTION]).filter((v) => v != null))];
const classColor = new Map(classes.map((c, i) => [c, t.palette[i % t.palette.length]]));
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const fmtShare = (v) => (v == null ? "–" : v.toFixed(2));
const lines = data.map((d) => [
  ...(d[RULE] != null ? [d[RULE]] : []),
  `n = ${d[SAMPLES] == null ? "–" : d[SAMPLES].toLocaleString("en-US")}`,
  `${d[PREDICTION] ?? "–"} · share ${fmtShare(d[SHARE])}`,
]);
const margin = { top: 128, bottom: 24, side: 24 };
const plotW = SIZE.width - 2 * margin.side;
const plotH = SIZE.height - margin.top - margin.bottom;
const slotPx = plotW / nextSlot;
const longest = Math.max(...lines.flat().map((s) => s.length));
const boxW = Math.min(longest * FONT_PX * 0.58 + 28, slotPx * 0.92);
const lineH = FONT_PX * 1.3;
const boxH = Math.max(...lines.map((l) => l.length)) * lineH + 20;
const levelPx = plotH / (maxDepth + 1);
const halfBox = boxH / 2 / levelPx; // half box height in depth units

// Wide rounded box as a marker symbol: Highcharts sizes it by its height, the width comes from boxW
Highcharts.SVGRenderer.prototype.symbols.nodeBox = (x, y, w, h) =>
  Highcharts.SVGRenderer.prototype.symbols.roundedRect(x + w / 2 - boxW / 2, y, boxW, h, { r: 8 });

const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const mix = (base, top, w) =>
  `rgb(${hexRgb(base).map((b, i) => Math.round(b + (hexRgb(top)[i] - b) * w)).join(",")})`;
const luminance = (rgb) => {
  const [r, g, b] = rgb.match(/\d+/g).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const floorShare = 1 / Math.max(classes.length, 2);

const nodeSeries = classes.map((cls) => ({
  type: "scatter",
  name: cls,
  color: classColor.get(cls),
  legendSymbol: "rectangle",
  zIndex: 3,
  marker: { symbol: "nodeBox", radius: boxH / 2, lineWidth: 2.5, lineColor: classColor.get(cls) },
  data: data
    .map((d, i) => ({ d, i }))
    .filter(({ d }) => d[PREDICTION] === cls)
    .map(({ d, i }) => {
      const purity = d[SHARE] == null ? 0 : Math.min(Math.max((d[SHARE] - floorShare) / (1 - floorShare), 0), 1);
      const fill = mix(t.pageBg, classColor.get(cls), MIN_TONE + (1 - MIN_TONE) * purity);
      const textColor = luminance(fill) > 0.2 ? "#1A1A17" : "#F0EFE8";
      const [first, ...rest] = lines[i].map(esc);
      const text = d[RULE] != null ? [`<b>${first}</b>`, ...rest].join("<br>") : [first, ...rest].join("<br>");
      return {
        x: pos.get(d[NODE]).x,
        y: pos.get(d[NODE]).depth,
        name: d[NODE],
        marker: { fillColor: fill },
        dataLabels: { format: text, style: { color: textColor } },
      };
    }),
}));

const edgePath = [];
const edgeLabels = [];
data.forEach((d) => {
  if (d[PARENT] == null || !ids.has(d[PARENT])) return;
  const p = pos.get(d[PARENT]);
  const c = pos.get(d[NODE]);
  const elbow = p.depth + 0.5;
  edgePath.push([p.x, p.depth + halfBox], [p.x, elbow], [c.x, elbow], [c.x, c.depth - halfBox], null);
  if (d[BRANCH] != null) edgeLabels.push({ x: c.x, y: (elbow + c.depth - halfBox) / 2, name: d[BRANCH] });
});

const title = "tree-classification · javascript · highcharts · anyplot.ai";
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    marginTop: margin.top,
    marginBottom: margin.bottom,
    marginLeft: margin.side,
    marginRight: margin.side,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: title, style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: {
    text: `Credit scoring model · each box: ${RULE.toLowerCase()}, ${SAMPLES.toLowerCase()}, ${PREDICTION.toLowerCase()} and ${SHARE.toLowerCase()} · stronger tone = purer node`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  legend: {
    align: "center",
    verticalAlign: "top",
    y: 6,
    title: { text: `${PREDICTION}:`, style: { color: t.inkSoft, fontSize: "15px", fontWeight: "600" } },
    layout: "horizontal",
    symbolWidth: 22,
    symbolHeight: 14,
    symbolRadius: 3,
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink },
    pointFormatter() {
      const d = byId.get(this.name);
      return `${d[RULE] ?? "leaf"}<br>${SAMPLES}: ${d[SAMPLES]}<br>${PREDICTION}: ${d[PREDICTION]} (${fmtShare(d[SHARE])})`;
    },
    headerFormat: "",
  },
  xAxis: { visible: false, min: -0.5, max: nextSlot - 0.5 },
  yAxis: { visible: false, reversed: true, min: -0.5, max: maxDepth + 0.5, startOnTick: false, endOnTick: false },
  plotOptions: {
    series: { animation: false, clip: false, cropThreshold: Infinity, states: { inactive: { opacity: 1 } } },
    scatter: {
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        align: "center",
        verticalAlign: "middle",
        distance: 0,
        y: 0,
        style: { fontSize: `${FONT_PX}px`, fontWeight: "normal", textOutline: "none", textAlign: "center" },
      },
    },
  },
  series: [
    {
      type: "line",
      name: "edges",
      data: edgePath,
      color: t.inkSoft,
      lineWidth: 2,
      zIndex: 1,
      showInLegend: false,
      enableMouseTracking: false,
      marker: { enabled: false },
    },
    ...nodeSeries,
    {
      type: "scatter",
      name: BRANCH,
      data: edgeLabels,
      zIndex: 4,
      showInLegend: false,
      enableMouseTracking: false,
      marker: { enabled: false },
      dataLabels: {
        format: "{point.name}",
        backgroundColor: t.pageBg,
        padding: 3,
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", fontStyle: "italic" },
      },
    },
  ],
});
