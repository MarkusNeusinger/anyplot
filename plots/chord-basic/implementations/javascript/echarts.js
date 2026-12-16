// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: echarts 6.1.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "origin";  // role: source
const TARGET = "destination";  // role: target
const VALUE = "value";  // role: value

// Data: annual migration flows between continents (millions of people)
const data = [
  { [SOURCE]: "Asia", [TARGET]: "Europe", [VALUE]: 12 },
  { [SOURCE]: "Asia", [TARGET]: "N. America", [VALUE]: 15 },
  { [SOURCE]: "Asia", [TARGET]: "Oceania", [VALUE]: 4 },
  { [SOURCE]: "Africa", [TARGET]: "Europe", [VALUE]: 9 },
  { [SOURCE]: "Africa", [TARGET]: "Asia", [VALUE]: 5 },
  { [SOURCE]: "Africa", [TARGET]: "N. America", [VALUE]: 3 },
  { [SOURCE]: "Africa", [TARGET]: "Oceania", [VALUE]: 1 },
  { [SOURCE]: "Europe", [TARGET]: "N. America", [VALUE]: 7 },
  { [SOURCE]: "Europe", [TARGET]: "Asia", [VALUE]: 4 },
  { [SOURCE]: "Europe", [TARGET]: "Oceania", [VALUE]: 2 },
  { [SOURCE]: "S. America", [TARGET]: "N. America", [VALUE]: 8 },
  { [SOURCE]: "S. America", [TARGET]: "Europe", [VALUE]: 5 },
  { [SOURCE]: "S. America", [TARGET]: "Asia", [VALUE]: 1 },
  { [SOURCE]: "N. America", [TARGET]: "Europe", [VALUE]: 3 },
  { [SOURCE]: "N. America", [TARGET]: "Asia", [VALUE]: 2 },
  { [SOURCE]: "N. America", [TARGET]: "S. America", [VALUE]: 2 },
  { [SOURCE]: "Oceania", [TARGET]: "Europe", [VALUE]: 2 },
  { [SOURCE]: "Oceania", [TARGET]: "Asia", [VALUE]: 3 },
];

// Plot: entities in order of appearance, one Imprint color each
const entities = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const color = Object.fromEntries(entities.map((e, i) => [e, t.palette[i % t.palette.length]]));
const total = Object.fromEntries(entities.map((e) => [
  e,
  data.reduce((s, d) => s + (d[SOURCE] === e || d[TARGET] === e ? d[VALUE] : 0), 0),
]));

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Migration Between Continents · chord-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 26,
    textStyle: { color: t.ink, fontSize: 26, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      p.dataType === "edge"
        ? `${p.data.source} → ${p.data.target}<br/>${p.data.value}M people`
        : `${p.name}<br/>${total[p.name]}M total flow`,
  },
  series: [{
    type: "chord",
    center: ["50%", "53%"],
    radius: ["77%", "81%"],
    padAngle: 3,
    data: entities.map((e) => ({
      name: e,
      itemStyle: { color: color[e] },
    })),
    links: data.map((d) => ({
      source: d[SOURCE],
      target: d[TARGET],
      value: d[VALUE],
      lineStyle: { color: "source", opacity: 0.6 },
    })),
    label: { show: true, color: t.ink, fontSize: 20, fontWeight: 500 },
    emphasis: { focus: "adjacency" },
  }],
});

window.addEventListener("resize", () => chart.resize());
chart.on("finished", () => { window.__anyplotReady = true; });
