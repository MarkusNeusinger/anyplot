// anyplot.ai
// alluvial-basic: Basic Alluvial Diagram
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Updated: 2026-12-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME_POINT = "Season"; // role: time_point
const NEXT_POINT = "Next season"; // role: extra
const FROM = "Main craft"; // role: category
const TO = "Main craft next season"; // role: extra
const FLOW = "People"; // role: flow
const VALUE = "People in source block"; // role: value

// Data: main craft of 300 hobby crafters in each season, and how they move between neighboring seasons
const rows = [
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Knitting", [TO]: "Knitting", [FLOW]: 80 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Knitting", [TO]: "Crochet", [FLOW]: 8 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Knitting", [TO]: "Sewing", [FLOW]: 7 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Knitting", [TO]: "Embroidery", [FLOW]: 5 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Crochet", [TO]: "Knitting", [FLOW]: 12 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Crochet", [TO]: "Crochet", [FLOW]: 48 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Crochet", [TO]: "Sewing", [FLOW]: 6 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Crochet", [TO]: "Embroidery", [FLOW]: 4 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Sewing", [TO]: "Knitting", [FLOW]: 12 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Sewing", [TO]: "Crochet", [FLOW]: 6 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Sewing", [TO]: "Sewing", [FLOW]: 60 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Sewing", [TO]: "Embroidery", [FLOW]: 7 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Embroidery", [TO]: "Knitting", [FLOW]: 6 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Embroidery", [TO]: "Crochet", [FLOW]: 3 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Embroidery", [TO]: "Sewing", [FLOW]: 2 },
  { [TIME_POINT]: "Autumn", [NEXT_POINT]: "Winter", [FROM]: "Embroidery", [TO]: "Embroidery", [FLOW]: 34 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Knitting", [TO]: "Knitting", [FLOW]: 55 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Knitting", [TO]: "Crochet", [FLOW]: 25 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Knitting", [TO]: "Sewing", [FLOW]: 22 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Knitting", [TO]: "Embroidery", [FLOW]: 8 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Crochet", [TO]: "Knitting", [FLOW]: 6 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Crochet", [TO]: "Crochet", [FLOW]: 40 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Crochet", [TO]: "Sewing", [FLOW]: 15 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Crochet", [TO]: "Embroidery", [FLOW]: 4 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Sewing", [TO]: "Knitting", [FLOW]: 5 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Sewing", [TO]: "Crochet", [FLOW]: 12 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Sewing", [TO]: "Sewing", [FLOW]: 52 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Sewing", [TO]: "Embroidery", [FLOW]: 6 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Embroidery", [TO]: "Knitting", [FLOW]: 4 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Embroidery", [TO]: "Crochet", [FLOW]: 3 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Embroidery", [TO]: "Sewing", [FLOW]: 11 },
  { [TIME_POINT]: "Winter", [NEXT_POINT]: "Spring", [FROM]: "Embroidery", [TO]: "Embroidery", [FLOW]: 32 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Knitting", [TO]: "Knitting", [FLOW]: 35 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Knitting", [TO]: "Crochet", [FLOW]: 20 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Knitting", [TO]: "Sewing", [FLOW]: 12 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Knitting", [TO]: "Embroidery", [FLOW]: 3 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Crochet", [TO]: "Knitting", [FLOW]: 4 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Crochet", [TO]: "Crochet", [FLOW]: 62 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Crochet", [TO]: "Sewing", [FLOW]: 12 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Crochet", [TO]: "Embroidery", [FLOW]: 2 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Sewing", [TO]: "Knitting", [FLOW]: 4 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Sewing", [TO]: "Crochet", [FLOW]: 25 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Sewing", [TO]: "Sewing", [FLOW]: 68 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Sewing", [TO]: "Embroidery", [FLOW]: 3 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Embroidery", [TO]: "Knitting", [FLOW]: 2 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Embroidery", [TO]: "Crochet", [FLOW]: 8 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Embroidery", [TO]: "Sewing", [FLOW]: 18 },
  { [TIME_POINT]: "Spring", [NEXT_POINT]: "Summer", [FROM]: "Embroidery", [TO]: "Embroidery", [FLOW]: 22 },
];
// each row also carries the size of the block it leaves
const data = rows.map((r) => ({
  ...r,
  [VALUE]: rows.filter((o) => o[TIME_POINT] === r[TIME_POINT] && o[FROM] === r[FROM]).reduce((s, o) => s + o[FLOW], 0),
}));

// Plot: reads only data and the constants above
const timePoints = [...new Set(data.flatMap((d) => [d[TIME_POINT], d[NEXT_POINT]]))];
const categories = [...new Set(data.flatMap((d) => [d[FROM], d[TO]]))];

// Crafts are nominal: they take the first four Imprint palette colors in order.
const categoryColor = (name) => t.palette[categories.indexOf(name)];
const lowest = categories.length - 1;

// Node ids are "timeIdx|catIdx" so every time point gets its own column.
const nodeName = (timePoint, category) => `${timePoints.indexOf(timePoint)}|${categories.indexOf(category)}`;

const nodes = timePoints.flatMap((time) =>
  categories.map((cat) => ({
    name: nodeName(time, cat),
    itemStyle: { color: categoryColor(cat) },
    // the lowest block's label goes below it, clear of the bands that arrive from above
    label: { position: categories.indexOf(cat) === lowest ? "bottom" : "top" },
  }))
);

const links = data.map((d) => ({
  source: nodeName(d[TIME_POINT], d[FROM]),
  target: nodeName(d[NEXT_POINT], d[TO]),
  value: d[FLOW],
}));

const chart = echarts.init(document.getElementById("container"));

// Column headers: node columns are justified between the sankey's left and right
// margins (60 px each) with a 24 px node width, so centers follow from the width.
const margin = 60;
const nodeWidth = 24;
const first = margin + nodeWidth / 2;
const last = window.ANYPLOT_SIZE.width - margin - nodeWidth / 2;
const headerGraphics = timePoints.map((label, i) => ({
  type: "text",
  position: [first + (i * (last - first)) / Math.max(1, timePoints.length - 1), 108],
  style: { text: label, textAlign: "center", fill: t.ink, fontSize: 16, fontWeight: "bold" },
}));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "alluvial-basic · javascript · echarts · anyplot.ai",
    subtext: "Main craft of 300 hobby crafters in each season; heights and numbers count people",
    left: "center",
    top: 24,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  graphic: { elements: headerGraphics },
  series: [
    {
      type: "sankey",
      left: margin,
      right: margin,
      top: 160,
      bottom: 70,
      nodeWidth,
      nodeGap: 64,
      nodeAlign: "justify",
      layoutIterations: 0,
      emphasis: { focus: "adjacency" },
      label: {
        position: "top",
        color: t.ink,
        fontSize: 16,
        formatter: (params) => `${categories[Number(params.name.split("|")[1])]} · ${params.value}`,
      },
      lineStyle: { color: "source", opacity: 0.45, curveness: 0.45 },
      data: nodes,
      links,
    },
  ],
});
