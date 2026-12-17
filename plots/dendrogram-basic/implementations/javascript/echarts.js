// anyplot.ai
// dendrogram-basic: Basic Dendrogram
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CITY = "City";  // role: labels
const FEATURES = ["Mean temperature (°C)", "Annual rainfall (cm)", "Sunshine (100 h/yr)"];  // role: features

// Data: climate measurements of 12 world cities
const data = [
  ["Oslo", 6, 76, 17], ["Stockholm", 7, 54, 18], ["Helsinki", 5.5, 65, 18.5],
  ["London", 11.5, 60, 15], ["Paris", 12, 64, 18], ["Amsterdam", 10.5, 85, 16.5],
  ["Barcelona", 16, 60, 26], ["Rome", 16, 80, 24], ["Athens", 18, 40, 28],
  ["Singapore", 27, 230, 20], ["Bangkok", 28.5, 160, 22], ["Mumbai", 27.5, 240, 28],
].map(([city, ...values]) => ({ [CITY]: city, ...Object.fromEntries(FEATURES.map((f, i) => [f, values[i]])) }));

// Plot: standardize the features, then average-linkage (UPGMA) agglomerative clustering
const stats = FEATURES.map((f) => {
  const v = data.map((d) => d[f]);
  const mean = v.reduce((a, b) => a + b, 0) / v.length;
  const sd = Math.sqrt(v.reduce((a, b) => a + (b - mean) ** 2, 0) / v.length) || 1;
  return { mean, sd };
});
const points = data.map((d) => FEATURES.map((f, i) => (d[f] - stats[i].mean) / stats[i].sd));
const euclid = (p, q) => Math.hypot(...p.map((x, i) => x - q[i]));

let clusters = data.map((d, i) => ({ id: d[CITY], members: [i], height: 0 }));
const merges = [];
while (clusters.length > 1) {
  let best = null;
  clusters.forEach((a, i) => clusters.slice(i + 1).forEach((b) => {
    const dist = a.members.flatMap((p) => b.members.map((q) => euclid(points[p], points[q])))
      .reduce((x, y) => x + y, 0) / (a.members.length * b.members.length);
    if (!best || dist < best.dist) best = { a, b, dist };
  }));
  const merged = { id: `m${merges.length}`, members: [...best.a.members, ...best.b.members], height: best.dist };
  merges.push({ id: merged.id, left: best.a.id, right: best.b.id, height: best.dist });
  clusters = [...clusters.filter((c) => c !== best.a && c !== best.b), merged];
}

const byId = new Map(merges.map((m) => [m.id, m]));
const root = merges[merges.length - 1];

// Leaf order from a depth-first walk of the tree, so branches never cross
const leaves = [];
const walk = (id) => {
  const m = byId.get(id);
  if (!m) return leaves.push(id);
  walk(m.left);
  walk(m.right);
};
walk(root.id);

const heightOf = (id) => (byId.has(id) ? byId.get(id).height : 0);
const yOf = (id) => {
  const m = byId.get(id);
  return m ? (yOf(m.left) + yOf(m.right)) / 2 : leaves.indexOf(id);
};

// The two main branches take two palette colors; the final merge joining them stays neutral
const branchColor = new Map([[root.left, t.palette[0]], [root.right, t.palette[3]]]);
const colorOf = (id) => {
  if (branchColor.has(id)) return branchColor.get(id);
  if (id === root.id) return t.inkSoft;
  const parent = merges.find((m) => m.left === id || m.right === id);
  return colorOf(parent.id);
};

const links = merges.map((m) => [
  m.height, yOf(m.id),
  heightOf(m.left), yOf(m.left),
  heightOf(m.right), yOf(m.right),
  colorOf(m.id),
]);


const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "dendrogram-basic · javascript · echarts · anyplot.ai",
    subtext: "Hierarchical clustering of 12 world cities by climate profile",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 24, fontWeight: "500" },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  grid: { left: 60, right: 190, top: 110, bottom: 100 },
  xAxis: {
    type: "value",
    inverse: true,
    position: "bottom",
    min: 0,
    max: Math.ceil(root.height),
    name: "Merge distance (average linkage, standardized features)",
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 16 },
    axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: { type: "value", min: -0.6, max: leaves.length - 0.4, inverse: true, show: false },
  series: [
    {
      type: "custom",
      data: links,
      encode: { x: [0, 2, 4], y: [1, 3, 5] },
      silent: true,
      renderItem: (params, api) => ({
        type: "polyline",
        shape: {
          points: [
            api.coord([api.value(2), api.value(3)]),
            api.coord([api.value(0), api.value(3)]),
            api.coord([api.value(0), api.value(5)]),
            api.coord([api.value(4), api.value(5)]),
          ],
        },
        style: { fill: "none", stroke: api.value(6), lineWidth: 3.5, lineJoin: "round" },
      }),
    },
    {
      type: "scatter",
      silent: true,
      data: leaves.map((name, i) => ({
        name,
        value: [0, i],
        itemStyle: { color: colorOf(name) },
        label: { show: true, formatter: name },
      })),
      symbolSize: 11,
      label: {
        position: "right",
        distance: 14,
        fontSize: 18,
        color: t.ink,
      },
    },
  ],
});
