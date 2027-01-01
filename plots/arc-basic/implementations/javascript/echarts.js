// anyplot.ai
// arc-basic: Basic Arc Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source stage";  // role: source
const TARGET = "Target stage";  // role: target
const WEIGHT = "Call frequency";  // role: weights

// Data: replace this block with your own records, one row per connection
const data = [
  { [SOURCE]: "Ingest", [TARGET]: "Validate", [WEIGHT]: 9 },
  { [SOURCE]: "Validate", [TARGET]: "Dedupe", [WEIGHT]: 8 },
  { [SOURCE]: "Dedupe", [TARGET]: "Enrich", [WEIGHT]: 7 },
  { [SOURCE]: "Enrich", [TARGET]: "Normalize", [WEIGHT]: 6 },
  { [SOURCE]: "Normalize", [TARGET]: "Transform", [WEIGHT]: 6 },
  { [SOURCE]: "Transform", [TARGET]: "Aggregate", [WEIGHT]: 5 },
  { [SOURCE]: "Aggregate", [TARGET]: "Score", [WEIGHT]: 5 },
  { [SOURCE]: "Score", [TARGET]: "Rank", [WEIGHT]: 4 },
  { [SOURCE]: "Rank", [TARGET]: "Filter", [WEIGHT]: 4 },
  { [SOURCE]: "Transform", [TARGET]: "Cache", [WEIGHT]: 4 },
  { [SOURCE]: "Filter", [TARGET]: "Publish", [WEIGHT]: 7 },
  { [SOURCE]: "Ingest", [TARGET]: "Dedupe", [WEIGHT]: 3 },
  { [SOURCE]: "Validate", [TARGET]: "Normalize", [WEIGHT]: 2 },
  { [SOURCE]: "Enrich", [TARGET]: "Aggregate", [WEIGHT]: 3 },
  { [SOURCE]: "Aggregate", [TARGET]: "Cache", [WEIGHT]: 3 },
  { [SOURCE]: "Cache", [TARGET]: "Publish", [WEIGHT]: 6 },
  { [SOURCE]: "Dedupe", [TARGET]: "Filter", [WEIGHT]: 2 },
  { [SOURCE]: "Ingest", [TARGET]: "Publish", [WEIGHT]: 1 },
  { [SOURCE]: "Normalize", [TARGET]: "Rank", [WEIGHT]: 2 },
  { [SOURCE]: "Score", [TARGET]: "Cache", [WEIGHT]: 3 },
];

// Plot: reads only data and the constants above
// Nodes sit on the line in the order they first appear in the data
const nodes = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const edges = data.map((d) => [nodes.indexOf(d[SOURCE]), nodes.indexOf(d[TARGET]), d[WEIGHT]]);
const maxDistance = Math.max(...edges.map(([s, tg]) => Math.abs(tg - s)));
const maxWeight = Math.max(...edges.map(([, , w]) => w));
const minWeight = Math.min(...edges.map(([, , w]) => w));
const baseline = 0;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "arc-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtext: `Arc thickness and opacity = ${WEIGHT} (${minWeight} to ${maxWeight})`,
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
    itemGap: 8,
  },
  grid: { left: 90, right: 90, top: 120, bottom: 80 },
  xAxis: {
    type: "category",
    data: nodes,
    axisLabel: { color: t.inkSoft, fontSize: 15, rotate: 0, interval: 0, margin: 24 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  // The custom series draws a *quadratic* bezier (single control point), whose
  // rendered peak sits at the midpoint between baseline and control height, so
  // size the axis off that peak and the tallest arc reaches near the top.
  yAxis: {
    type: "value",
    min: 0,
    max: baseline + (maxDistance / 2) * 1.04,
    show: false,
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      p.seriesType === "custom"
        ? `${nodes[p.value[0]]} → ${nodes[p.value[1]]}<br/>${WEIGHT}: ${p.value[2]}`
        : nodes[p.value[0]],
  },
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      z: 2,
      data: edges,
      renderItem: (params, api) => {
        const sourceIdx = api.value(0);
        const targetIdx = api.value(1);
        const weight = api.value(2);
        const start = api.coord([sourceIdx, baseline]);
        const end = api.coord([targetIdx, baseline]);
        // Control point x is the pixel mean of both ends, so the apex sits exactly halfway
        const controlY = api.coord([0, baseline + Math.abs(targetIdx - sourceIdx)])[1];
        const control = [(start[0] + end[0]) / 2, controlY];
        return {
          type: "bezierCurve",
          shape: {
            x1: start[0], y1: start[1],
            x2: end[0], y2: end[1],
            cpx1: control[0], cpy1: control[1],
          },
          style: {
            stroke: t.palette[0],
            fill: "none",
            lineWidth: 1.5 + (weight / maxWeight) * 4,
            opacity: 0.5 + (weight / maxWeight) * 0.35,
          },
        };
      },
    },
    {
      type: "scatter",
      silent: true,
      clip: false,
      z: 3,
      data: nodes.map((_, i) => [i, baseline]),
      symbolSize: 24,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
    },
  ],
});
