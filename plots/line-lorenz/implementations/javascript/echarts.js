// anyplot.ai
// line-lorenz: Lorenz Curve with Gini Coefficient
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STAND = "Forest stand"; // role: group
const TREE_SHARE = "Cumulative share of trees, smallest first"; // role: population_share
const BASAL_SHARE = "Cumulative share of basal area"; // role: income_share

// Data: replace this block with your own records, one object per row
const makeLcg = (seed) => {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return (s + 0.5) / 4294967296;
  };
};
const rand = makeLcg(20261223);
const stands = [
  { name: "Managed spruce plantation", trees: 40, median: 32, spread: 0.22 },
  { name: "Mixed old-growth stand", trees: 70, median: 28, spread: 0.6 },
  { name: "Regrowth after windthrow", trees: 95, median: 9, spread: 0.85 },
];
const data = stands.flatMap((stand) => {
  // trunk diameters (cm) drawn log-normal, basal area grows with the square of the diameter
  const areas = Array.from({ length: stand.trees }, () => {
    const z = Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
    const diameter = stand.median * Math.exp(stand.spread * z);
    return (Math.PI / 4) * diameter * diameter;
  }).sort((a, b) => a - b);
  const total = areas.reduce((sum, a) => sum + a, 0);
  let running = 0;
  const rows = [{ [STAND]: stand.name, [TREE_SHARE]: 0, [BASAL_SHARE]: 0 }];
  areas.forEach((a, i) => {
    running += a;
    rows.push({ [STAND]: stand.name, [TREE_SHARE]: (i + 1) / areas.length, [BASAL_SHARE]: running / total });
  });
  return rows;
});

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[STAND]))];
const curves = groups.map((group, i) => {
  const points = data
    .filter((d) => d[STAND] === group && d[TREE_SHARE] != null && d[BASAL_SHARE] != null)
    .map((d) => [d[TREE_SHARE], d[BASAL_SHARE]])
    .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  // Gini = 1 − 2 × area under the curve, trapezoidal rule
  let area = 0;
  for (let k = 1; k < points.length; k++) {
    area += ((points[k][0] - points[k - 1][0]) * (points[k][1] + points[k - 1][1])) / 2;
  }
  return { group, color: t.palette[i], points, gini: 1 - 2 * area };
});
const label = (c) => `${c.group}   Gini ${c.gini.toFixed(2)}`;
const equality = "Line of equality";
// opaque faint tint: 22 % of the curve color mixed into the page background
const tint = (hex) => {
  const mix = (page, ink) => Math.round(page * 0.78 + ink * 0.22);
  const [pr, pg, pb] = [1, 3, 5].map((i) => parseInt(t.pageBg.slice(i, i + 2), 16));
  const [cr, cg, cb] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return `rgb(${mix(pr, cr)}, ${mix(pg, cg)}, ${mix(pb, cb)})`;
};

const axisStyle = (name) => ({
  type: "value",
  min: 0,
  max: 1,
  interval: 0.1,
  name,
  nameLocation: "middle",
  nameTextStyle: { color: t.ink, fontSize: 17 },
  axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `${Math.round(v * 100)}%` },
  axisLine: { lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
  splitLine: { lineStyle: { color: t.grid } },
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Tree Size Inequality · line-lorenz · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 21, fontWeight: 500 },
  },
  // equal horizontal and vertical margins keep the plot area square on the square canvas
  grid: { left: 130, right: 70, top: 100, bottom: 100, containLabel: false },
  legend: {
    orient: "vertical",
    left: 160,
    top: 140,
    itemWidth: 34,
    itemHeight: 14,
    itemGap: 16,
    padding: [16, 20],
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderWidth: 1,
    borderRadius: 4,
    textStyle: { color: t.ink, fontSize: 16 },
    // the series draw no symbols, so the legend shows each line's stroke alone
    itemStyle: { opacity: 0 },
    data: [equality, ...curves.map(label)],
  },
  xAxis: { ...axisStyle(TREE_SHARE), nameGap: 44 },
  yAxis: { ...axisStyle(BASAL_SHARE), nameGap: 66 },
  series: [
    {
      type: "line",
      name: equality,
      data: [
        [0, 0],
        [1, 1],
      ],
      symbol: "none",
      lineStyle: { color: t.inkSoft, width: 2.5, type: [10, 8] },
      itemStyle: { color: t.inkSoft },
      z: 1,
    },
    ...curves.map((c) => ({
      type: "line",
      name: label(c),
      data: c.points,
      showSymbol: false,
      symbol: "none",
      lineStyle: { color: c.color, width: 4 },
      itemStyle: { color: c.color },
      z: 3,
    })),
    // the gap between curve and diagonal: the curve's points form a polygon whose closing edge is the diagonal;
    // the largest gap is painted first and each smaller one covers it with a solid tint (curve color mixed into the page),
    // so the area directly above every curve reads as that curve's own color
    ...[...curves]
      .sort((a, b) => b.gini - a.gini)
      .map((c) => ({
        type: "custom",
        name: label(c),
        silent: true,
        data: [0],
        renderItem: (params, api) => ({
          type: "polygon",
          shape: { points: c.points.map((p) => api.coord(p)) },
          style: { fill: tint(c.color) },
        }),
        z: 2,
      })),
  ],
});
