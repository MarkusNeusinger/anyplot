// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Origin"; // role: source
const TARGET = "Destination"; // role: target
const FLOW = "Migrants (millions)"; // role: value

// Data: annual migration flows between continents. Bidirectional pairs are
// separate rows, so both directions are drawn as their own chord.
const data = [
  { [SOURCE]: "Asia", [TARGET]: "Europe", [FLOW]: 12 },
  { [SOURCE]: "Asia", [TARGET]: "N. America", [FLOW]: 15 },
  { [SOURCE]: "Asia", [TARGET]: "Oceania", [FLOW]: 4 },
  { [SOURCE]: "Africa", [TARGET]: "Europe", [FLOW]: 9 },
  { [SOURCE]: "Africa", [TARGET]: "Asia", [FLOW]: 5 },
  { [SOURCE]: "Africa", [TARGET]: "N. America", [FLOW]: 3 },
  { [SOURCE]: "Africa", [TARGET]: "Oceania", [FLOW]: 1 },
  { [SOURCE]: "Europe", [TARGET]: "N. America", [FLOW]: 7 },
  { [SOURCE]: "Europe", [TARGET]: "Asia", [FLOW]: 4 },
  { [SOURCE]: "Europe", [TARGET]: "Oceania", [FLOW]: 2 },
  { [SOURCE]: "S. America", [TARGET]: "N. America", [FLOW]: 8 },
  { [SOURCE]: "S. America", [TARGET]: "Europe", [FLOW]: 5 },
  { [SOURCE]: "S. America", [TARGET]: "Asia", [FLOW]: 1 },
  { [SOURCE]: "N. America", [TARGET]: "Europe", [FLOW]: 3 },
  { [SOURCE]: "N. America", [TARGET]: "Asia", [FLOW]: 2 },
  { [SOURCE]: "N. America", [TARGET]: "S. America", [FLOW]: 2 },
  { [SOURCE]: "Oceania", [TARGET]: "Europe", [FLOW]: 2 },
  { [SOURCE]: "Oceania", [TARGET]: "Asia", [FLOW]: 3 },
];

// Plot: reads only data and the constants above
// Entities in order of appearance; each gets one Imprint colour (first = brand green).
const entities = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const total = Object.fromEntries(entities.map((e) => [e, 0]));
for (const d of data) {
  total[d[SOURCE]] += d[FLOW];
  total[d[TARGET]] += d[FLOW];
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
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
    // ECharts 6 native chord series: arcs on the ring sized by total flow,
    // ribbons whose width follows each flow value.
    type: "chord",
    data: entities.map((e) => ({ name: e })),
    links: data.map((d) => ({ source: d[SOURCE], target: d[TARGET], value: d[FLOW] })),
    top: "10%",
    bottom: "4%",
    left: "12%",
    right: "12%",
    padAngle: 3,
    clockwise: true,
    startAngle: 90,
    itemStyle: { borderColor: t.pageBg, borderWidth: 2 },
    lineStyle: { color: "source", opacity: 0.6 },
    label: { show: true, color: t.ink, fontSize: 22, fontWeight: 500 },
    emphasis: { focus: "adjacency", lineStyle: { opacity: 0.9 } },
  }],
});

window.addEventListener("resize", () => chart.resize());
chart.on("finished", () => { window.__anyplotReady = true; });
