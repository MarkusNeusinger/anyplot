// anyplot.ai
// sankey-basic: Basic Sankey Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source"; // role: source
const TARGET = "Target"; // role: target
const VALUE = "Amount (thousand USD)"; // role: value

// Data: budget allocation from revenue sources through departments to expense categories
const data = [
  { [SOURCE]: "Product Sales", [TARGET]: "Engineering", [VALUE]: 320 },
  { [SOURCE]: "Product Sales", [TARGET]: "Sales", [VALUE]: 180 },
  { [SOURCE]: "Subscriptions", [TARGET]: "Engineering", [VALUE]: 150 },
  { [SOURCE]: "Subscriptions", [TARGET]: "Marketing", [VALUE]: 90 },
  { [SOURCE]: "Subscriptions", [TARGET]: "Operations", [VALUE]: 60 },
  { [SOURCE]: "Services", [TARGET]: "Operations", [VALUE]: 140 },
  { [SOURCE]: "Services", [TARGET]: "Sales", [VALUE]: 70 },
  { [SOURCE]: "Engineering", [TARGET]: "Salaries", [VALUE]: 380 },
  { [SOURCE]: "Engineering", [TARGET]: "Infrastructure", [VALUE]: 90 },
  { [SOURCE]: "Marketing", [TARGET]: "Salaries", [VALUE]: 40 },
  { [SOURCE]: "Marketing", [TARGET]: "Marketing Spend", [VALUE]: 50 },
  { [SOURCE]: "Operations", [TARGET]: "Salaries", [VALUE]: 120 },
  { [SOURCE]: "Operations", [TARGET]: "Infrastructure", [VALUE]: 60 },
  { [SOURCE]: "Operations", [TARGET]: "Travel", [VALUE]: 20 },
  { [SOURCE]: "Sales", [TARGET]: "Salaries", [VALUE]: 180 },
  { [SOURCE]: "Sales", [TARGET]: "Travel", [VALUE]: 70 },
];

// Plot: reads only data and the constants above
// Nodes in order of appearance; nodes that never send are the terminal bars.
const sources = new Set(data.map((d) => d[SOURCE]));
const names = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
// Imprint palette without the matte red (#AE3030), which would read as "bad"
const colors = t.palette.filter((_, i) => i !== 4);
const nodes = names
  .filter((n) => sources.has(n))
  .map((n, i) => ({ name: n, itemStyle: { color: colors[i % colors.length] } }))
  .concat(
    names
      .filter((n) => !sources.has(n))
      .map((n) => ({ name: n, itemStyle: { color: t.ink }, label: { position: "left" } })),
  );
const links = data.map((d) => ({ source: d[SOURCE], target: d[TARGET], value: d[VALUE] }));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "sankey-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: { trigger: "item", triggerOn: "mousemove" },
  series: [
    {
      type: "sankey",
      left: 40,
      right: 90,
      top: 90,
      bottom: 50,
      nodeWidth: 26,
      nodeGap: 22,
      layoutIterations: 100,
      draggable: false,
      emphasis: { focus: "adjacency" },
      label: { color: t.ink, fontSize: 19, fontWeight: 500 },
      lineStyle: { color: "source", opacity: 0.6, curveness: 0.45 },
      itemStyle: { borderWidth: 0 },
      data: nodes,
      links: links,
    },
  ],
});
