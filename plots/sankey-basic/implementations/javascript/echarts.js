// anyplot.ai
// sankey-basic: Basic Sankey Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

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
const targets = new Set(data.map((d) => d[TARGET]));
const colors = t.palette;
// A node's total is the larger of what flows in and what flows out.
const sum = (key, n) => data.filter((d) => d[key] === n).reduce((a, d) => a + d[VALUE], 0);
const total = (n) => Math.max(sum(SOURCE, n), sum(TARGET, n));
// Labels stay in link-free space: first-stage labels left, terminal labels right,
// middle-stage labels above their bars in the gap, on free page.
const nodes = names
  .filter((n) => sources.has(n))
  .map((n, i) => ({
    name: n,
    itemStyle: { color: colors[i % colors.length] },
    label: { position: targets.has(n) ? "top" : "left" },
  }))
  .concat(
    names
      .filter((n) => !sources.has(n))
      .map((n) => ({ name: n, itemStyle: { color: t.ink }, label: { position: "right" } })),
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
    subtext: "Company budget flow (thousand USD)",
    subtextStyle: { color: t.inkSoft, fontSize: 18 },
  },
  tooltip: {
    trigger: "item",
    triggerOn: "mousemove",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (p) =>
      p.dataType === "edge"
        ? `${p.data.source} → ${p.data.target}: ${p.value} thousand USD`
        : `${p.name}: ${total(p.name)} thousand USD`,
  },
  series: [
    {
      type: "sankey",
      left: 290,
      right: 330,
      top: 130,
      bottom: 50,
      nodeWidth: 26,
      nodeGap: 85,
      layoutIterations: 100,
      draggable: false,
      emphasis: { focus: "adjacency" },
      label: { color: t.ink, fontSize: 19, fontWeight: 500, formatter: (p) => `${p.name} · ${total(p.name)}` },
      lineStyle: { color: "source", opacity: 0.6, curveness: 0.45 },
      itemStyle: { borderWidth: 0 },
      data: nodes,
      links: links,
    },
  ],
});
