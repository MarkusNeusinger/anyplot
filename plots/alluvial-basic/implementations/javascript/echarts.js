// anyplot.ai
// alluvial-basic: Basic Alluvial Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME_POINT = "Time point"; // role: time_point
const NEXT_POINT = "Next time point"; // role: extra
const FROM = "From category"; // role: category
const TO = "To category"; // role: extra
const FLOW = "Students"; // role: flow
const VALUE = "Students in source block"; // role: value

// Data: students per performance track moving between neighboring semesters
const rows = [
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Advanced", [TO]: "Advanced", [FLOW]: 45 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Advanced", [TO]: "Proficient", [FLOW]: 15 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Proficient", [TO]: "Advanced", [FLOW]: 20 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Proficient", [TO]: "Proficient", [FLOW]: 50 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Proficient", [TO]: "Developing", [FLOW]: 20 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Developing", [TO]: "Proficient", [FLOW]: 25 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Developing", [TO]: "Developing", [FLOW]: 45 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Developing", [TO]: "Needs Support", [FLOW]: 20 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Needs Support", [TO]: "Developing", [FLOW]: 25 },
  { [TIME_POINT]: "Semester 1", [NEXT_POINT]: "Semester 2", [FROM]: "Needs Support", [TO]: "Needs Support", [FLOW]: 35 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Advanced", [TO]: "Advanced", [FLOW]: 50 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Advanced", [TO]: "Proficient", [FLOW]: 15 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Proficient", [TO]: "Advanced", [FLOW]: 25 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Proficient", [TO]: "Proficient", [FLOW]: 45 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Proficient", [TO]: "Developing", [FLOW]: 20 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Developing", [TO]: "Proficient", [FLOW]: 30 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Developing", [TO]: "Developing", [FLOW]: 40 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Developing", [TO]: "Needs Support", [FLOW]: 20 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Needs Support", [TO]: "Developing", [FLOW]: 20 },
  { [TIME_POINT]: "Semester 2", [NEXT_POINT]: "Semester 3", [FROM]: "Needs Support", [TO]: "Needs Support", [FLOW]: 35 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Advanced", [TO]: "Advanced", [FLOW]: 60 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Advanced", [TO]: "Proficient", [FLOW]: 15 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Proficient", [TO]: "Advanced", [FLOW]: 30 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Proficient", [TO]: "Proficient", [FLOW]: 45 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Proficient", [TO]: "Developing", [FLOW]: 15 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Developing", [TO]: "Proficient", [FLOW]: 25 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Developing", [TO]: "Developing", [FLOW]: 40 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Developing", [TO]: "Needs Support", [FLOW]: 15 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Needs Support", [TO]: "Developing", [FLOW]: 15 },
  { [TIME_POINT]: "Semester 3", [NEXT_POINT]: "Semester 4", [FROM]: "Needs Support", [TO]: "Needs Support", [FLOW]: 40 },
];
// each row also carries the size of the block it leaves
const data = rows.map((r) => ({
  ...r,
  [VALUE]: rows.filter((o) => o[TIME_POINT] === r[TIME_POINT] && o[FROM] === r[FROM]).reduce((s, o) => s + o[FLOW], 0),
}));

// Plot: reads only data and the constants above
const timePoints = [...new Set(data.flatMap((d) => [d[TIME_POINT], d[NEXT_POINT]]))];
const categories = [...new Set(data.flatMap((d) => [d[FROM], d[TO]]))];

// Ordered tracks (best first) take steps of one ramp: brand green at the good pole,
// the theme's grey midpoint, matte red at the poor pole.
const stops = [[0, t.palette[0]], [0.5, t.divMarks[1][1]], [1, "#AE3030"]];
const rampAt = (v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * ((v - p0) / (p1 - p0))).toString(16).padStart(2, "0")).join("");
};
const categoryColor = (name) => rampAt(categories.indexOf(name) / Math.max(1, categories.length - 1));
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
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 22 },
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
      nodeGap: 36,
      nodeAlign: "justify",
      layoutIterations: 64,
      emphasis: { focus: "adjacency" },
      label: {
        position: "top",
        color: t.ink,
        fontSize: 16,
        formatter: (params) => categories[Number(params.name.split("|")[1])],
      },
      lineStyle: { color: "source", opacity: 0.45, curveness: 0.45 },
      data: nodes,
      links,
    },
  ],
});
