// anyplot.ai
// scatter-categorical: Categorical Scatter Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const OVERLAP_ZONE = [5.5, 6.5]; // leaf-length band where Marsh and Alpine overlap

// Columns: set these to your data's column names
const LEAF_LENGTH = "Leaf Length (cm)"; // role: x
const LEAF_WIDTH = "Leaf Width (cm)"; // role: y
const SPECIES = "Species"; // role: category

// Data: replace this block with your own records, one object per row
// Tiny fixed-seed LCG so both theme renders draw identical points.
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function gaussian(mean, std) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}
const profiles = [
  { name: "Sepal Iris", leafLength: 4.4, leafWidth: 1.2, n: 45 },
  { name: "Marsh Iris", leafLength: 5.6, leafWidth: 2.0, n: 45 },
  { name: "Alpine Iris", leafLength: 6.3, leafWidth: 2.4, n: 45 },
];
const data = profiles.flatMap((sp) =>
  Array.from({ length: sp.n }, () => ({
    [LEAF_LENGTH]: Number(gaussian(sp.leafLength, 0.55).toFixed(2)),
    [LEAF_WIDTH]: Number(gaussian(sp.leafWidth, 0.28).toFixed(2)),
    [SPECIES]: sp.name,
  })),
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[SPECIES]))];
const overlapIndex = Math.floor(groups.length / 2);
const series = groups.map((name, i) => ({
  name,
  type: "scatter",
  symbolSize: 18,
  data: data.filter((d) => d[SPECIES] === name).map((d) => [d[LEAF_LENGTH], d[LEAF_WIDTH]]),
  // Theme-adaptive edge separates overlapping markers in the overlap band;
  // page-bg stroke reads as a halo, not chartjunk.
  itemStyle: { opacity: 0.72, borderColor: t.pageBg, borderWidth: 1 },
  emphasis: {
    focus: "series",
    itemStyle: { opacity: 1, borderColor: t.ink, borderWidth: 1.5 },
  },
  // Overlap-zone callout lives on the middle series only.
  markArea:
    i === overlapIndex
      ? {
          silent: true,
          itemStyle: { color: t.inkSoft, opacity: 0.06 },
          label: { color: t.inkSoft, fontSize: 12, position: "insideBottom" },
          data: [[{ xAxis: OVERLAP_ZONE[0], name: "Overlap zone" }, { xAxis: OVERLAP_ZONE[1] }]],
        }
      : undefined,
}));

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "scatter-categorical · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    top: 56,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 18,
    itemHeight: 12,
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      `${p.seriesName}<br/>${LEAF_LENGTH}: ${p.data[0]}<br/>${LEAF_WIDTH}: ${p.data[1]}`,
  },
  grid: { left: 90, right: 60, top: 130, bottom: 90 },
  xAxis: {
    type: "value",
    scale: true,
    name: LEAF_LENGTH,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: LEAF_WIDTH,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series,
});
