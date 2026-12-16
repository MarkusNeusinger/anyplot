// anyplot.ai
// icicle-basic: Basic Icicle Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NAME = "name"; // role: name
const PARENT = "parent"; // role: parent
const SIZE = "File size (KB)"; // role: value

// Data: replace this block with your own records, one object per node.
// Folders carry no value; it is the sum of their children.
const data = [
  { [NAME]: "Project", [PARENT]: null, [SIZE]: null },
  { [NAME]: "Src", [PARENT]: "Project", [SIZE]: null },
  { [NAME]: "Docs", [PARENT]: "Project", [SIZE]: null },
  { [NAME]: "Tests", [PARENT]: "Project", [SIZE]: null },
  { [NAME]: "Assets", [PARENT]: "Project", [SIZE]: null },
  { [NAME]: "Components", [PARENT]: "Src", [SIZE]: null },
  { [NAME]: "Utils", [PARENT]: "Src", [SIZE]: null },
  { [NAME]: "Api", [PARENT]: "Src", [SIZE]: null },
  { [NAME]: "Styles", [PARENT]: "Src", [SIZE]: null },
  { [NAME]: "Unit", [PARENT]: "Tests", [SIZE]: null },
  { [NAME]: "Integration", [PARENT]: "Tests", [SIZE]: null },
  { [NAME]: "Fonts", [PARENT]: "Assets", [SIZE]: null },
  { [NAME]: "Header.js", [PARENT]: "Components", [SIZE]: 4.2 },
  { [NAME]: "Footer.js", [PARENT]: "Components", [SIZE]: 3.1 },
  { [NAME]: "Sidebar.js", [PARENT]: "Components", [SIZE]: 5.6 },
  { [NAME]: "Modal.js", [PARENT]: "Components", [SIZE]: 2.8 },
  { [NAME]: "format.js", [PARENT]: "Utils", [SIZE]: 1.9 },
  { [NAME]: "validate.js", [PARENT]: "Utils", [SIZE]: 2.4 },
  { [NAME]: "client.js", [PARENT]: "Api", [SIZE]: 6.7 },
  { [NAME]: "endpoints.js", [PARENT]: "Api", [SIZE]: 3.3 },
  { [NAME]: "theme.css", [PARENT]: "Styles", [SIZE]: 2.1 },
  { [NAME]: "layout.css", [PARENT]: "Styles", [SIZE]: 1.6 },
  { [NAME]: "guide.md", [PARENT]: "Docs", [SIZE]: 8.4 },
  { [NAME]: "api.md", [PARENT]: "Docs", [SIZE]: 5.9 },
  { [NAME]: "changelog.md", [PARENT]: "Docs", [SIZE]: 3.2 },
  { [NAME]: "format.test.js", [PARENT]: "Unit", [SIZE]: 2.0 },
  { [NAME]: "validate.test.js", [PARENT]: "Unit", [SIZE]: 2.2 },
  { [NAME]: "api.test.js", [PARENT]: "Integration", [SIZE]: 4.5 },
  { [NAME]: "logo.svg", [PARENT]: "Assets", [SIZE]: 1.2 },
  { [NAME]: "icons.svg", [PARENT]: "Assets", [SIZE]: 3.8 },
  { [NAME]: "Inter.woff2", [PARENT]: "Fonts", [SIZE]: 45.0 },
  { [NAME]: "Mono.woff2", [PARENT]: "Fonts", [SIZE]: 38.0 },
];

// Plot: reads only data and the constants above
// Build the tree and aggregate values bottom-up
const nodeMap = new Map();
data.forEach((d) => nodeMap.set(d[NAME], { name: d[NAME], parent: d[PARENT], value: d[SIZE], children: [] }));
nodeMap.forEach((n) => {
  if (nodeMap.has(n.parent)) nodeMap.get(n.parent).children.push(n);
});
const root = [...nodeMap.values()].find((n) => !nodeMap.has(n.parent));

const aggregate = (node) => {
  if (node.children.length === 0) return (node.value ??= 0);
  node.value = node.children.reduce((sum, child) => sum + aggregate(child), 0);
  return node.value;
};
aggregate(root);

// Partition layout: x = cumulative value, y = depth (rows)
const rows = [];
let maxDepth = 0;
const layout = (node, depth, x0, x1) => {
  maxDepth = Math.max(maxDepth, depth);
  rows.push([x0, x1, depth, node.value, node.name]);
  let x = x0;
  node.children.forEach((child) => {
    const width = (child.value / node.value) * (x1 - x0);
    layout(child, depth + 1, x, x + width);
    x += width;
  });
};
layout(root, 0, 0, root.value);

// Color by hierarchy level (Imprint palette)
const textColorFor = (hex) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  const brightness = (r * 299 + g * 587 + b * 114) / 1000;
  return brightness > 140 ? "#1A1A17" : "#FFFDF6";
};

const GAP = 4;
const LABEL_SIZE = 15;
const LABEL_PAD = 6;
const LABEL_FONT = "sans-serif";
const measure = document.createElement("canvas").getContext("2d");
measure.font = `500 ${LABEL_SIZE}px ${LABEL_FONT}`;

const renderItem = (params, api) => {
  const x0 = api.value(0);
  const x1 = api.value(1);
  const depth = api.value(2);
  const name = api.value(4);

  const corner = api.coord([x0, depth]);
  const size = api.size([x1 - x0, 1]);
  const width = Math.max(Math.abs(size[0]) - GAP, 0);
  const height = Math.max(Math.abs(size[1]) - GAP, 0);
  const fill = t.palette[depth % t.palette.length];
  // a label shows only when its whole text fits inside its own cell
  const showLabel = measure.measureText(name).width + 2 * LABEL_PAD <= width && height > 22;

  return {
    type: "rect",
    shape: { x: corner[0] + GAP / 2, y: corner[1] + GAP / 2, width, height },
    style: { fill },
    textConfig: { position: "insideLeft", distance: LABEL_PAD },
    textContent: {
      style: {
        text: showLabel ? name : "",
        fill: textColorFor(fill),
        fontSize: LABEL_SIZE,
        fontFamily: LABEL_FONT,
        fontWeight: 500,
      },
    },
  };
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "icicle-basic · javascript · echarts · anyplot.ai",
    subtext: `Rectangle width = ${SIZE} · color = hierarchy depth`,
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: {
    formatter: (params) => `<strong>${params.value[4]}</strong><br/>${params.value[3].toFixed(1)} KB`,
  },
  grid: { left: 40, right: 40, top: 110, bottom: 40 },
  xAxis: { type: "value", min: 0, max: root.value, show: false },
  yAxis: { type: "value", min: 0, max: maxDepth + 1, inverse: true, show: false },
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem,
      encode: { x: [0, 1], y: 2 },
      data: rows,
    },
  ],
});
