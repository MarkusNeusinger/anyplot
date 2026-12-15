// anyplot.ai
// network-hierarchical: Hierarchical Network Graph with Tree Layout
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NODE = "node"; // role: node
const PARENT = "parent"; // role: parent
const LABEL = "label"; // role: label
const LEVEL = "level"; // role: level

// Data: organizational chart, 4 levels (CEO -> VP -> Director -> Manager), one row per node.
// Branching is irregular (3 directors under VP Engineering, 3 managers under
// Dir. Frontend, 1-2 elsewhere) to show the span-of-control variation.
const data = [
  { [NODE]: "ceo", [PARENT]: null, [LABEL]: "CEO", [LEVEL]: 0 },
  { [NODE]: "vp-eng", [PARENT]: "ceo", [LABEL]: "VP Engineering", [LEVEL]: 1 },
  { [NODE]: "vp-sales", [PARENT]: "ceo", [LABEL]: "VP Sales", [LEVEL]: 1 },
  { [NODE]: "vp-mkt", [PARENT]: "ceo", [LABEL]: "VP Marketing", [LEVEL]: 1 },
  { [NODE]: "vp-fin", [PARENT]: "ceo", [LABEL]: "VP Finance", [LEVEL]: 1 },
  { [NODE]: "dir-fe", [PARENT]: "vp-eng", [LABEL]: "Dir. Frontend", [LEVEL]: 2 },
  { [NODE]: "dir-be", [PARENT]: "vp-eng", [LABEL]: "Dir. Backend", [LEVEL]: 2 },
  { [NODE]: "dir-plat", [PARENT]: "vp-eng", [LABEL]: "Dir. Platform", [LEVEL]: 2 },
  { [NODE]: "dir-ent", [PARENT]: "vp-sales", [LABEL]: "Dir. Enterprise", [LEVEL]: 2 },
  { [NODE]: "dir-smb", [PARENT]: "vp-sales", [LABEL]: "Dir. SMB", [LEVEL]: 2 },
  { [NODE]: "dir-brand", [PARENT]: "vp-mkt", [LABEL]: "Dir. Brand", [LEVEL]: 2 },
  { [NODE]: "dir-growth", [PARENT]: "vp-mkt", [LABEL]: "Dir. Growth", [LEVEL]: 2 },
  { [NODE]: "dir-acct", [PARENT]: "vp-fin", [LABEL]: "Dir. Accounting", [LEVEL]: 2 },
  { [NODE]: "dir-treas", [PARENT]: "vp-fin", [LABEL]: "Dir. Treasury", [LEVEL]: 2 },
  { [NODE]: "mgr-a", [PARENT]: "dir-fe", [LABEL]: "A. Kim", [LEVEL]: 3 },
  { [NODE]: "mgr-b", [PARENT]: "dir-fe", [LABEL]: "B. Diaz", [LEVEL]: 3 },
  { [NODE]: "mgr-c", [PARENT]: "dir-fe", [LABEL]: "C. Chen", [LEVEL]: 3 },
  { [NODE]: "mgr-d", [PARENT]: "dir-be", [LABEL]: "D. Patel", [LEVEL]: 3 },
  { [NODE]: "mgr-e", [PARENT]: "dir-be", [LABEL]: "E. Novak", [LEVEL]: 3 },
  { [NODE]: "mgr-f", [PARENT]: "dir-plat", [LABEL]: "F. Silva", [LEVEL]: 3 },
  { [NODE]: "mgr-g", [PARENT]: "dir-ent", [LABEL]: "G. Osei", [LEVEL]: 3 },
  { [NODE]: "mgr-h", [PARENT]: "dir-ent", [LABEL]: "H. Reyes", [LEVEL]: 3 },
  { [NODE]: "mgr-i", [PARENT]: "dir-smb", [LABEL]: "I. Haddad", [LEVEL]: 3 },
  { [NODE]: "mgr-j", [PARENT]: "dir-brand", [LABEL]: "J. Costa", [LEVEL]: 3 },
  { [NODE]: "mgr-k", [PARENT]: "dir-growth", [LABEL]: "K. Ibrahim", [LEVEL]: 3 },
  { [NODE]: "mgr-l", [PARENT]: "dir-acct", [LABEL]: "L. Fischer", [LEVEL]: 3 },
  { [NODE]: "mgr-m", [PARENT]: "dir-treas", [LABEL]: "M. Nakamura", [LEVEL]: 3 },
];

// Plot: tidy-tree x positions (leaves get sequential x, parents sit above the
// mean x of their children), derived from the parent column.
const childrenOf = {};
data.forEach((d) => {
  if (d[PARENT] != null) (childrenOf[d[PARENT]] ||= []).push(d[NODE]);
});
const rowOf = Object.fromEntries(data.map((d) => [d[NODE], d]));
const maxLevel = Math.max(...data.map((d) => d[LEVEL]));
const xOf = {};
let nextLeafX = 0;
const place = (id) => {
  const kids = childrenOf[id] || [];
  xOf[id] = kids.length ? kids.map(place).reduce((a, b) => a + b, 0) / kids.length : nextLeafX++;
  return xOf[id];
};
data.filter((d) => d[PARENT] == null || !rowOf[d[PARENT]]).forEach((d) => place(d[NODE]));

const levels = [...new Set(data.map((d) => d[LEVEL]).filter((v) => v != null))].sort((a, b) => a - b);
const levelNames = ["CEO", "VP", "Director", "Manager"];
const symbols = ["circle", "diamond", "square", "triangle"];
const radii = [12, 10, 9, 8];

// The director with the most direct reports is the span-of-control outlier.
const largestTeamId = Object.keys(childrenOf)
  .filter((id) => rowOf[id]?.[LEVEL] === maxLevel - 1)
  .reduce((best, id) => (childrenOf[id].length > (childrenOf[best]?.length ?? 0) ? id : best), null);

// Elbow connectors as one null-separated line series: down from the parent to
// the mid-gap, across, then down to the child.
const elbows = (edgeList) =>
  edgeList.flatMap(([p, c]) => {
    const ym = (rowOf[p][LEVEL] + rowOf[c][LEVEL]) / 2;
    return [[xOf[p], rowOf[p][LEVEL]], [xOf[p], ym], [xOf[c], ym], [xOf[c], rowOf[c][LEVEL]], null];
  });
const edges = data
  .filter((d) => rowOf[d[PARENT]] && d[LEVEL] != null && rowOf[d[PARENT]][LEVEL] != null)
  .map((d) => [d[PARENT], d[NODE]]);
const edgeStyle = {
  type: "line",
  showInLegend: false,
  enableMouseTracking: false,
  marker: { enabled: false },
  cropThreshold: Infinity,
  color: t.inkSoft,
  zIndex: 1,
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "network-hierarchical · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: { visible: false, min: -0.4, max: nextLeafX + 0.2, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, reversed: true, min: -0.4, max: 3.5, startOnTick: false, endOnTick: false },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "14px" }, itemHoverStyle: { color: t.ink } },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, states: { inactive: { opacity: 1 } } } },
  series: [
    {
      ...edgeStyle,
      data: elbows(edges.filter(([p]) => p !== largestTeamId)),
      lineWidth: 1.5,
      opacity: 0.45,
    },
    {
      ...edgeStyle,
      data: elbows(edges.filter(([p]) => p === largestTeamId)),
      lineWidth: 2.5,
      opacity: 0.7,
    },
    ...levels.map((level) => ({
      type: "scatter",
      name: levelNames[level] ?? `Level ${level}`,
      color: t.palette[level % t.palette.length],
      zIndex: 3,
      marker: { symbol: symbols[level % symbols.length], radius: radii[Math.min(level, radii.length - 1)], lineColor: t.pageBg, lineWidth: 1.5 },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        align: "left",
        verticalAlign: "middle",
        x: radii[Math.min(level, radii.length - 1)] + 4,
        y: 0,
        crop: false,
        overflow: "allow",
        allowOverlap: true,
        style: { color: t.inkSoft, fontSize: level === maxLevel ? "14px" : level === maxLevel - 1 ? "12px" : "13px", fontWeight: level === maxLevel ? "600" : "normal", textOutline: "none" },
      },
      data: data
        .filter((d) => d[LEVEL] === level)
        .map((d) => ({
          x: xOf[d[NODE]],
          y: level,
          name: d[LABEL],
          marker: d[NODE] === largestTeamId ? { radius: radii[Math.min(level, radii.length - 1)] + 3, lineWidth: 2.5 } : undefined,
        })),
    })),
  ],
});
