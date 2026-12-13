// anyplot.ai
// network-hierarchical: Hierarchical Network Graph with Tree Layout
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NODE = "Employee";  // role: node
const PARENT = "Reports to";  // role: parent
const LABEL = "Name and title";  // role: label
const LEVEL = "Management level";  // role: level

// Data: org chart, CEO -> VPs -> Directors -> individual contributors.
// One row per node, parents listed before their children.
const data = [
  { [NODE]: "Alex Chen", [PARENT]: null, [LABEL]: "Alex Chen \u2014 CEO", [LEVEL]: 0 },
  { [NODE]: "Morgan Lee", [PARENT]: "Alex Chen", [LABEL]: "Morgan Lee \u2014 VP Engineering", [LEVEL]: 1 },
  { [NODE]: "Jordan Kim", [PARENT]: "Morgan Lee", [LABEL]: "Jordan Kim \u2014 Dir. Platform", [LEVEL]: 2 },
  { [NODE]: "Priya Nair", [PARENT]: "Jordan Kim", [LABEL]: "Priya Nair \u2014 Staff Engineer", [LEVEL]: 3 },
  { [NODE]: "Sam Ortiz", [PARENT]: "Jordan Kim", [LABEL]: "Sam Ortiz \u2014 Senior Engineer", [LEVEL]: 3 },
  { [NODE]: "Devon Park", [PARENT]: "Jordan Kim", [LABEL]: "Devon Park \u2014 Engineer", [LEVEL]: 3 },
  { [NODE]: "Casey Brooks", [PARENT]: "Morgan Lee", [LABEL]: "Casey Brooks \u2014 Dir. Product Eng.", [LEVEL]: 2 },
  { [NODE]: "Riley Chen", [PARENT]: "Casey Brooks", [LABEL]: "Riley Chen \u2014 Senior Engineer", [LEVEL]: 3 },
  { [NODE]: "Taylor Wood", [PARENT]: "Casey Brooks", [LABEL]: "Taylor Wood \u2014 Engineer", [LEVEL]: 3 },
  { [NODE]: "Avery Singh", [PARENT]: "Morgan Lee", [LABEL]: "Avery Singh \u2014 Dir. Infrastructure", [LEVEL]: 2 },
  { [NODE]: "Jamie Fox", [PARENT]: "Avery Singh", [LABEL]: "Jamie Fox \u2014 Senior Engineer", [LEVEL]: 3 },
  { [NODE]: "Quinn Adams", [PARENT]: "Avery Singh", [LABEL]: "Quinn Adams \u2014 Engineer", [LEVEL]: 3 },
  { [NODE]: "Reese Cole", [PARENT]: "Avery Singh", [LABEL]: "Reese Cole \u2014 Engineer", [LEVEL]: 3 },
  { [NODE]: "Dana Whitfield", [PARENT]: "Alex Chen", [LABEL]: "Dana Whitfield \u2014 VP Sales", [LEVEL]: 1 },
  { [NODE]: "Harper Diaz", [PARENT]: "Dana Whitfield", [LABEL]: "Harper Diaz \u2014 Dir. Enterprise Sales", [LEVEL]: 2 },
  { [NODE]: "Skyler James", [PARENT]: "Harper Diaz", [LABEL]: "Skyler James \u2014 Account Exec.", [LEVEL]: 3 },
  { [NODE]: "Rowan Blake", [PARENT]: "Harper Diaz", [LABEL]: "Rowan Blake \u2014 Account Exec.", [LEVEL]: 3 },
  { [NODE]: "Emerson Vale", [PARENT]: "Dana Whitfield", [LABEL]: "Emerson Vale \u2014 Dir. SMB Sales", [LEVEL]: 2 },
  { [NODE]: "Finley Grant", [PARENT]: "Emerson Vale", [LABEL]: "Finley Grant \u2014 Account Exec.", [LEVEL]: 3 },
  { [NODE]: "Charlie West", [PARENT]: "Emerson Vale", [LABEL]: "Charlie West \u2014 Account Exec.", [LEVEL]: 3 },
  { [NODE]: "Blair Hughes", [PARENT]: "Emerson Vale", [LABEL]: "Blair Hughes \u2014 Account Exec.", [LEVEL]: 3 },
  { [NODE]: "Noah Whitaker", [PARENT]: "Alex Chen", [LABEL]: "Noah Whitaker \u2014 VP Operations", [LEVEL]: 1 },
  { [NODE]: "Sage Delgado", [PARENT]: "Noah Whitaker", [LABEL]: "Sage Delgado \u2014 Dir. Logistics", [LEVEL]: 2 },
  { [NODE]: "River Chen", [PARENT]: "Sage Delgado", [LABEL]: "River Chen \u2014 Analyst", [LEVEL]: 3 },
  { [NODE]: "Micah Reyes", [PARENT]: "Sage Delgado", [LABEL]: "Micah Reyes \u2014 Analyst", [LEVEL]: 3 },
  { [NODE]: "Tatum Ellis", [PARENT]: "Noah Whitaker", [LABEL]: "Tatum Ellis \u2014 Dir. Facilities", [LEVEL]: 2 },
  { [NODE]: "Kai Sullivan", [PARENT]: "Tatum Ellis", [LABEL]: "Kai Sullivan \u2014 Coordinator", [LEVEL]: 3 },
  { [NODE]: "Drew Barnes", [PARENT]: "Tatum Ellis", [LABEL]: "Drew Barnes \u2014 Coordinator", [LEVEL]: 3 },
];

// Plot: build the nested tree the echarts tree series expects from the rows.
// Management levels are ordered, so they take evenly spaced steps of the
// Imprint sequential marks ramp, root to leaves. The tree series has no
// per-depth "levels" option, so style is set on each node from its own level.
const rampAt = (stops, x) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const maxLevel = Math.max(...data.map((d) => d[LEVEL]));
const SYMBOL_SIZES = [22, 17, 13, 9];
const byId = new Map();
data.forEach((d) => {
  const level = d[LEVEL];
  const color = rampAt(t.seqMarks, maxLevel > 0 ? level / maxLevel : 0);
  byId.set(d[NODE], {
    name: d[LABEL],
    itemStyle: { color, borderColor: color },
    lineStyle: { color, width: Math.max(0.8, 2.5 - level * 0.4) },
    symbolSize: SYMBOL_SIZES[Math.min(level, SYMBOL_SIZES.length - 1)],
    ...(level === 0
      ? { label: { position: "left", verticalAlign: "middle", align: "right", fontSize: 18, fontWeight: "bold" } }
      : {}),
  });
});
data.forEach((d) => {
  const parent = byId.get(d[PARENT]);
  if (parent && parent !== byId.get(d[NODE])) (parent.children ??= []).push(byId.get(d[NODE]));
});
// A row whose parent is absent from the table is a root of its own subtree.
const roots = data
  .filter((d) => d[PARENT] === d[NODE] || !byId.has(d[PARENT]))
  .map((d) => byId.get(d[NODE]));
const levelNames = ["CEO", "VP", "Director", "IC"];

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "network-hierarchical · javascript · echarts · anyplot.ai",
    subtext: "Node color and size encode organizational depth: " + levelNames.join(" → "),
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 27 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  series: [
    {
      type: "tree",
      data: roots,
      orient: "LR",
      top: "12%",
      bottom: "6%",
      left: "16%",
      right: "24%",
      symbol: "circle",
      // Internal labels sit above-left of their node, over the incoming
      // connector; the fork trunks stay close to the parent, clear of them.
      label: {
        position: "top",
        distance: 8,
        verticalAlign: "bottom",
        align: "right",
        fontSize: 14,
        color: t.ink,
      },
      leaves: {
        label: {
          position: "right",
          verticalAlign: "middle",
          align: "left",
          fontSize: 14,
          color: t.ink,
          backgroundColor: t.pageBg,
          padding: [3, 4],
        },
      },
      edgeShape: "polyline",
      edgeForkPosition: "12%",
      expandAndCollapse: false,
      initialTreeDepth: -1,
      roam: false,
      emphasis: { focus: "descendant" },
    },
  ],
});
