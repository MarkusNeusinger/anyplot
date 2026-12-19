// anyplot.ai
// dendrogram-basic: Basic Dendrogram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LABEL = "Language";  // role: labels
const FEATURES = ["Numeric focus (0-10)", "Static typing (0-10)", "Typical speed (x Python)", "Web usage (%)"];  // role: feature_
const DIST = "Linkage distance";

// Data: programming languages described by paradigm features in different units,
// one row per item; the clustering is computed below from the standardized features
const data = [
  { [LABEL]: "Python",     ["Numeric focus (0-10)"]: 7,  ["Static typing (0-10)"]: 3, ["Typical speed (x Python)"]: 1,   ["Web usage (%)"]: 10 },
  { [LABEL]: "R",          ["Numeric focus (0-10)"]: 9,  ["Static typing (0-10)"]: 2, ["Typical speed (x Python)"]: 1.2, ["Web usage (%)"]: 2 },
  { [LABEL]: "Julia",      ["Numeric focus (0-10)"]: 9,  ["Static typing (0-10)"]: 5, ["Typical speed (x Python)"]: 30,  ["Web usage (%)"]: 1 },
  { [LABEL]: "MATLAB",     ["Numeric focus (0-10)"]: 10, ["Static typing (0-10)"]: 2, ["Typical speed (x Python)"]: 6,   ["Web usage (%)"]: 1 },
  { [LABEL]: "JavaScript", ["Numeric focus (0-10)"]: 2,  ["Static typing (0-10)"]: 1, ["Typical speed (x Python)"]: 15,  ["Web usage (%)"]: 95 },
  { [LABEL]: "TypeScript", ["Numeric focus (0-10)"]: 2,  ["Static typing (0-10)"]: 8, ["Typical speed (x Python)"]: 14,  ["Web usage (%)"]: 85 },
  { [LABEL]: "Java",       ["Numeric focus (0-10)"]: 3,  ["Static typing (0-10)"]: 9, ["Typical speed (x Python)"]: 40,  ["Web usage (%)"]: 30 },
  { [LABEL]: "C++",        ["Numeric focus (0-10)"]: 4,  ["Static typing (0-10)"]: 9, ["Typical speed (x Python)"]: 70,  ["Web usage (%)"]: 8 },
];

// Plot: items with a missing measurement are left out, the rest are standardized to z-scores
const items = data.filter((d) => FEATURES.every((f) => d[f] != null));
const mean = (v) => v.reduce((a, b) => a + b, 0) / v.length;
const scale = FEATURES.map((f) => {
  const v = items.map((d) => d[f]);
  const m = mean(v);
  return { m, s: Math.sqrt(mean(v.map((x) => (x - m) ** 2))) || 1 };
});
const point = items.map((d) => FEATURES.map((f, k) => (d[f] - scale[k].m) / scale[k].s));

// Average-linkage agglomerative clustering on Euclidean distance, one row per merge
const gap = (a, b) => Math.hypot(...a.map((x, k) => x - b[k]));
let open = items.map((d, i) => ({ id: d[LABEL], rows: [i] }));
const linkage = [];
while (open.length > 1) {
  let best = { i: 0, j: 1, d: Infinity };
  for (let i = 0; i < open.length; i++) {
    for (let j = i + 1; j < open.length; j++) {
      const pairs = open[i].rows.flatMap((p) => open[j].rows.map((q) => gap(point[p], point[q])));
      const d = mean(pairs);
      if (d < best.d) best = { i, j, d };
    }
  }
  const id = `merge ${linkage.length}`;
  linkage.push({ id, left: open[best.i].id, right: open[best.j].id, dist: best.d });
  open = [...open.filter((_, k) => k !== best.i && k !== best.j), { id, rows: [...open[best.i].rows, ...open[best.j].rows] }];
}

// The leaf order comes from the tree, walking left child before right child
const row = new Map(linkage.map((d, i) => [d.id, i]));
const isLeaf = (c) => !row.has(c);
const members = [];
linkage.forEach((d) => {
  members.push([d.left, d.right].flatMap((c) => (isLeaf(c) ? [c] : members[row.get(c)])));
});
const order = members[linkage.length - 1];

// Position and height of every node: leaves sit at their index, merges above the mean of their children
const node = (c, pos) => (isLeaf(c) ? { x: order.indexOf(c), y: 0 } : pos[row.get(c)]);
const pos = [];
linkage.forEach((d) => {
  const l = node(d.left, pos);
  const r = node(d.right, pos);
  pos.push({ x: (l.x + r.x) / 2, y: d.dist });
});

// The two subtrees below the root are the clusters; the root link joins them
const group = new Array(linkage.length).fill(-1);
const leafGroup = {};
for (let i = linkage.length - 1; i >= 0; i--) {
  [linkage[i].left, linkage[i].right].forEach((c, side) => {
    const g = i === linkage.length - 1 ? side : group[i];
    if (isLeaf(c)) leafGroup[c] = g;
    else group[row.get(c)] = g;
  });
}

// A link end: leaves get a visible dot, merge nodes none
const dot = (c, p) => ({ x: p.x, y: p.y, marker: isLeaf(c) ? { enabled: true, radius: 7 } : undefined });

// One polyline series per cluster: left drop, crossbar, right drop, then a gap
const paths = [[], [], []];
linkage.forEach((d, i) => {
  const l = node(d.left, pos);
  const r = node(d.right, pos);
  paths[group[i] + 1].push(dot(d.left, l), { x: l.x, y: pos[i].y }, { x: r.x, y: pos[i].y }, dot(d.right, r), null);
});
const clusterColors = [t.inkSoft, t.palette[0], t.palette[1]];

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
    tickInterval: 0.5,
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
