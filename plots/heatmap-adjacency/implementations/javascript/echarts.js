// anyplot.ai
// heatmap-adjacency: Network Adjacency Matrix Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source"; // role: source
const TARGET = "Target"; // role: target
const WEIGHT = "Collaboration strength"; // role: weight

// Data: employee collaboration network, one row per undirected edge. Nodes
// are listed department by department, so the matrix exposes block-diagonal
// structure without a separate clustering step.
const departments = [
  { name: "Engineering", size: 12 },
  { name: "Design", size: 8 },
  { name: "Marketing", size: 10 },
];
const people = departments.flatMap((dept) =>
  Array.from({ length: dept.size }, (_, i) => ({
    id: `${dept.name}-${i + 1}`,
    group: dept.name,
  })),
);
// Fixed-seed LCG so the network is reproducible without a browser RNG.
let seedState = 42;
const rng = () => {
  seedState = (seedState * 1664525 + 1013904223) >>> 0;
  return seedState / 4294967296;
};
const edgeWeight = (i, j) => {
  const sameDept = people[i].group === people[j].group;
  let w = 0;
  if (sameDept && rng() > 0.12) {
    w = 0.35 + rng() * 0.6;
  } else if (!sameDept && rng() > 0.75) {
    w = 0.05 + rng() * 0.3;
  }
  return Math.round(w * 100) / 100;
};
const data = people
  .flatMap((a, i) => people.slice(i + 1).map((b, k) => [i, i + 1 + k]))
  .map(([i, j]) => [i, j, edgeWeight(i, j)])
  .filter(([, , w]) => w > 0)
  .map(([i, j, w]) => ({
    [SOURCE]: people[i].id,
    [TARGET]: people[j].id,
    [WEIGHT]: w,
  }));

// Plot: reads only data and the constants above
// Node order: departments in the order their members first appear as a
// source, members in natural (numeric) order inside each department.
// The department is the part of a node id before its trailing number.
const departmentOf = (id) => String(id).slice(0, String(id).lastIndexOf("-"));
const departmentRank = [...new Set(data.map((d) => departmentOf(d[SOURCE])))];
const groupOf = new Map();
data.forEach((d) => {
  groupOf.set(d[SOURCE], departmentOf(d[SOURCE]));
  groupOf.set(d[TARGET], departmentOf(d[TARGET]));
});
const rank = (id) => {
  const r = departmentRank.indexOf(groupOf.get(id));
  return r < 0 ? departmentRank.length : r;
};
const nodes = [...groupOf.keys()].sort(
  (a, b) => rank(a) - rank(b) || String(a).localeCompare(String(b), undefined, { numeric: true }),
);
const index = new Map(nodes.map((name, k) => [name, k]));

// Symmetric weight lookup, both triangles filled; the diagonal stays empty.
const weight = new Map();
data.forEach((d) => {
  const a = index.get(d[SOURCE]);
  const b = index.get(d[TARGET]);
  weight.set(`${a},${b}`, d[WEIGHT]);
  weight.set(`${b},${a}`, d[WEIGHT]);
});

// Department name once, centered under its block, as the axis label.
const groups = [...new Set(groupOf.values())];
const boundaryLabel = {};
groups.forEach((g) => {
  const members = nodes.map((name, k) => (groupOf.get(name) === g ? k : -1)).filter((k) => k >= 0);
  boundaryLabel[members[Math.floor((members.length - 1) / 2)]] = g;
});
const axisLabelFormatter = (value, k) => boundaryLabel[k] ?? "";

// Absent edges get an explicit page-like fill so they never read as the low
// end of the scale; the diagonal (self-pairs) is left out.
const cells = [];
nodes.forEach((rowName, row) => {
  nodes.forEach((colName, col) => {
    if (row === col) return;
    const w = weight.get(`${row},${col}`) ?? 0;
    cells.push({
      value: [col, row, w],
      itemStyle:
        w === 0
          ? { color: t.elevatedBg, borderColor: t.pageBg, borderWidth: 1 }
          : { borderColor: t.pageBg, borderWidth: 1 },
    });
  });
});

// The strongest cross-department ties get a ring marker (each pair mirrored).
const bridgeMarkers = data
  .filter((d) => departmentOf(d[SOURCE]) !== departmentOf(d[TARGET]))
  .sort((a, b) => b[WEIGHT] - a[WEIGHT])
  .slice(0, 3)
  .flatMap((d) => {
    const i = index.get(d[SOURCE]);
    const j = index.get(d[TARGET]);
    return [[j, i], [i, j]];
  });

// visualMap takes evenly spaced colors, so sample the Imprint field stops.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));
const weights = data.map((d) => d[WEIGHT]);
// Color-bar domain rounded outward to the 0.2 tick step, so ticks sit at round values.
const barMin = Math.floor(Math.min(...weights) * 5) / 5;
const barMax = Math.ceil(Math.max(...weights) * 5) / 5;
// Same Imprint stops as the cell ramp, laid out as a vertical gradient (high at top).
const barGradient = {
  type: "linear",
  x: 0,
  y: 0,
  x2: 0,
  y2: 1,
  colorStops: [...t.seqFields].reverse().map(([p, c]) => ({ offset: 1 - p, color: c })),
};

const nodeName = (k) => nodes[k];
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Employee Collaboration Network · heatmap-adjacency · javascript · echarts · anyplot.ai",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: 17 },
  },
  tooltip: {
    formatter: (p) =>
      p.value[2] > 0
        ? `${nodeName(p.value[1])} ↔ ${nodeName(p.value[0])}<br/>${WEIGHT}: ${p.value[2].toFixed(2)}`
        : `${nodeName(p.value[1])} ↔ ${nodeName(p.value[0])}<br/>no connection`,
  },
  grid: [
    { left: 110, right: 170, top: 110, bottom: 90 },
    { right: 100, width: 26, top: 420, bottom: 420 },
  ],
  xAxis: [{
    type: "category",
    data: nodes,
    position: "bottom",
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 0, formatter: axisLabelFormatter },
    // Boundary labels keep the axis readable; hovering reveals each node name.
    axisPointer: { show: true, type: "line", label: { show: true, backgroundColor: t.ink, color: t.pageBg, fontSize: 12 } },
  },
  { type: "category", gridIndex: 1, data: [0], show: false }],
  yAxis: [{
    type: "category",
    data: nodes,
    inverse: true,
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 0, formatter: axisLabelFormatter },
    axisPointer: { show: true, type: "line", label: { show: true, backgroundColor: t.ink, color: t.pageBg, fontSize: 12 } },
  },
  {
    type: "value",
    gridIndex: 1,
    position: "right",
    min: barMin,
    max: barMax,
    interval: 0.2,
    name: WEIGHT,
    nameLocation: "end",
    nameGap: 16,
    nameTextStyle: { color: t.ink, fontSize: 14, align: "center" },
    axisLine: { show: false },
    axisTick: { show: true, length: 5, lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(1) },
  }],
  // Zoom into a department block to inspect single node pairs.
  dataZoom: [
    { type: "inside", xAxisIndex: 0, filterMode: "none" },
    { type: "inside", yAxisIndex: 0, filterMode: "none" },
  ],
  // The visualMap only maps colors; the color bar with round ticks is the
  // second grid, drawn below as a gradient over a value axis.
  visualMap: {
    show: false,
    type: "continuous",
    min: barMin,
    max: barMax,
    seriesIndex: 0,
    inRange: { color: ramp },
  },
  series: [
    {
      type: "heatmap",
      data: cells,
      itemStyle: { color: t.elevatedBg },
    },
    {
      type: "scatter",
      name: "Notable cross-department bridge",
      data: bridgeMarkers,
      symbol: "circle",
      symbolSize: 14,
      itemStyle: { color: "transparent", borderColor: t.ink, borderWidth: 2 },
      tooltip: {
        formatter: (p) =>
          `${nodeName(p.value[1])} ↔ ${nodeName(p.value[0])}<br/>notable cross-department bridge (${WEIGHT}: ${weight.get(`${p.value[1]},${p.value[0]}`).toFixed(2)})`,
      },
      z: 10,
    },
    {
      type: "custom",
      xAxisIndex: 1,
      yAxisIndex: 1,
      silent: true,
      data: [[0, barMin, barMax]],
      renderItem: (params, api) => {
        const top = api.coord([0, barMax]);
        const bottom = api.coord([0, barMin]);
        const { x, width } = params.coordSys;
        return { type: "rect", shape: { x, y: top[1], width, height: bottom[1] - top[1] }, style: { fill: barGradient } };
      },
    },
  ],
});
