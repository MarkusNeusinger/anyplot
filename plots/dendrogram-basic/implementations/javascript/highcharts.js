// anyplot.ai
// dendrogram-basic: Basic Dendrogram
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-18
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MERGE = "Merge";  // role: labels
const LEFT = "Left child";  // role: labels
const RIGHT = "Right child";  // role: labels
const DIST = "Linkage distance";  // role: linkage_matrix

// Data: agglomerative clustering of programming languages by paradigm features,
// one row per merge in merge order (the last row is the root merge); a child is a
// leaf name or the name of an earlier merge
const data = [
  { [MERGE]: "m0", [LEFT]: "Python",     [RIGHT]: "R",          [DIST]: 1.1 },
  { [MERGE]: "m1", [LEFT]: "Julia",      [RIGHT]: "MATLAB",     [DIST]: 1.3 },
  { [MERGE]: "m2", [LEFT]: "m0",         [RIGHT]: "m1",        [DIST]: 2.5 },
  { [MERGE]: "m3", [LEFT]: "JavaScript", [RIGHT]: "TypeScript", [DIST]: 0.8 },
  { [MERGE]: "m4", [LEFT]: "Java",       [RIGHT]: "C++",        [DIST]: 1.5 },
  { [MERGE]: "m5", [LEFT]: "m3",         [RIGHT]: "m4",        [DIST]: 2.8 },
  { [MERGE]: "m6", [LEFT]: "m2",         [RIGHT]: "m5",        [DIST]: 5.0 },
];

// Plot: the leaf order comes from the tree, walking left child before right child
const row = new Map(data.map((d, i) => [d[MERGE], i]));
const isLeaf = (c) => !row.has(c);
const members = [];
data.forEach((d) => {
  members.push([d[LEFT], d[RIGHT]].flatMap((c) => (isLeaf(c) ? [c] : members[row.get(c)])));
});
const order = members[data.length - 1];

// Position and height of every node: leaves sit at their index, merges above the mean of their children
const node = (c, pos) => (isLeaf(c) ? { x: order.indexOf(c), y: 0 } : pos[row.get(c)]);
const pos = [];
data.forEach((d) => {
  const l = node(d[LEFT], pos);
  const r = node(d[RIGHT], pos);
  pos.push({ x: (l.x + r.x) / 2, y: d[DIST] });
});

// The two subtrees below the root are the clusters; the root link joins them
const group = new Array(data.length).fill(-1);
const leafGroup = {};
for (let i = data.length - 1; i >= 0; i--) {
  [data[i][LEFT], data[i][RIGHT]].forEach((c, side) => {
    const g = i === data.length - 1 ? side : group[i];
    if (isLeaf(c)) leafGroup[c] = g;
    else group[row.get(c)] = g;
  });
}

// One polyline series per cluster: left drop, crossbar, right drop, then a gap
const paths = [[], [], []];
data.forEach((d, i) => {
  const l = node(d[LEFT], pos);
  const r = node(d[RIGHT], pos);
  const dot = (c, p) => ({ x: p.x, y: p.y, marker: isLeaf(c) ? { enabled: true, radius: 7 } : undefined });
  paths[group[i] + 1].push(dot(d[LEFT], l), { x: l.x, y: pos[i].y }, { x: r.x, y: pos[i].y }, dot(d[RIGHT], r), null);
});
const clusterColors = [t.inkSoft, t.palette[0], t.palette[2]];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "dendrogram-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Agglomerative clustering of programming languages by paradigm features",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: order,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: DIST, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    gridLineColor: t.grid,
    labels: { format: "{value:.1f}", style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "14px" }, itemHoverStyle: { color: t.ink } },
  plotOptions: { series: { animation: false } },
  series: paths.map((points, k) => ({
    type: "line",
    name: k === 0 ? "Root merge" : order.filter((n) => leafGroup[n] === k - 1).join(", "),
    data: points,
    color: clusterColors[k],
    lineWidth: 3,
    marker: { enabled: false, symbol: "circle", fillColor: clusterColors[k], lineWidth: 0 },
    cropThreshold: Infinity,
    showInLegend: k > 0,
    enableMouseTracking: false,
  })),
});
