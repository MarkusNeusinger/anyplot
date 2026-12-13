// anyplot.ai
// box-horizontal: Horizontal Box Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// --- Helpers (in-memory, deterministic) -------------------------------------
// Annual salary distributions by job title — long category labels are exactly
// where the horizontal orientation earns its keep (no rotated x-axis text).
function makeLcg(seed) {
  let state = seed % 2147483647;
  if (state <= 0) state += 2147483646;
  return function uniform() {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
}
const rand = makeLcg(42);

function randNormal(mean, std) {
  const u1 = rand();
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}

function median(sorted) {
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0
    ? (sorted[mid - 1] + sorted[mid]) / 2
    : sorted[mid];
}

// Columns: set these to your data's column names
const JOB = "Job title"; // role: categories
const SALARY = "Annual Salary ($1,000s)"; // role: values

// Data: replace this block with your own records, one object per row
const roles = [
  { name: "Customer Support Representative", n: 20, mean: 48, std: 6, extra: [] },
  { name: "Marketing Specialist", n: 18, mean: 62, std: 9, extra: [] },
  { name: "UX Researcher", n: 16, mean: 88, std: 11, extra: [42] },
  { name: "Data Scientist", n: 17, mean: 118, std: 15, extra: [] },
  { name: "Product Manager", n: 18, mean: 125, std: 18, extra: [72] },
  { name: "Software Engineer", n: 22, mean: 132, std: 20, extra: [214] },
];
const data = roles.flatMap((role) => {
  const salaries = [];
  for (let i = 0; i < role.n; i++) {
    salaries.push(
      Math.round(Math.max(28, randNormal(role.mean, role.std)) * 10) / 10,
    );
  }
  role.extra.forEach((v) => salaries.push(v));
  return salaries.map((v) => ({ [JOB]: role.name, [SALARY]: v }));
});

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[JOB]))].map((name) => ({
  name,
  salaries: data
    .filter((d) => d[JOB] === name && d[SALARY] != null)
    .map((d) => d[SALARY])
    .sort((x, y) => x - y),
}));

// Sort by median ascending so the axis reads low-to-high bottom-to-top —
// per the spec's "sort by median for easier comparison" guidance.
const withSalaries = groups.sort(
  (x, y) => median(x.salaries) - median(y.salaries),
);

const categoryNames = withSalaries.map((r) => r.name);
const rawSource = withSalaries.map((r) => r.salaries);
const overallMedian = median(
  data
    .map((d) => d[SALARY])
    .filter((v) => v != null)
    .sort((x, y) => x - y),
);

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
// Quartiles, whiskers (1.5*IQR) and outliers are computed by ECharts' own
// built-in "boxplot" dataset transform (registered with the boxplot chart,
// no extra import needed) rather than reimplemented by hand. The transform
// yields two result sets: boxData (dataset[1]) and outliers (dataset[2]).
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "box-horizontal · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 24, fontWeight: 500 },
  },
  dataset: [
    { source: rawSource },
    {
      fromDatasetIndex: 0,
      transform: {
        type: "boxplot",
        config: {
          itemNameFormatter: (params) => categoryNames[params.value],
        },
      },
    },
    { fromDatasetIndex: 1, fromTransformResult: 1 },
  ],
  grid: { left: 40, right: 70, top: 100, bottom: 90, containLabel: true },
  xAxis: {
    type: "value",
    scale: true,
    splitNumber: 10,
    min: (ext) => Math.floor((ext.min - 1) / 20) * 20,
    max: (ext) => Math.ceil((ext.max + 1) / 20) * 20,
    name: SALARY,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: categoryNames,
    boundaryGap: true,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      name: "Salary distribution",
      type: "boxplot",
      datasetIndex: 1,
      encode: { x: [1, 2, 3, 4, 5], y: 0 },
      // colorBy:"data" + boxplot's own stroke-only visualDrawType makes
      // ECharts cycle the Imprint palette across the box *borders* per
      // category automatically, while the fill stays a constant elevated
      // surface — the hollow-box look, driven by the library itself rather
      // than per-item itemStyle bookkeeping.
      colorBy: "data",
      boxWidth: [16, 32],
      itemStyle: { color: t.elevatedBg, borderWidth: 3 },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: {
          color: t.ink,
          fontSize: 13,
          formatter: `Overall median: $${Math.round(overallMedian)}k`,
          position: "insideEndTop",
        },
        data: [{ xAxis: overallMedian }],
      },
    },
    {
      name: "Outliers",
      type: "scatter",
      datasetIndex: 2,
      encode: { x: 1, y: 0 },
      symbolSize: 13,
      itemStyle: {
        color: (params) =>
          t.palette[categoryNames.indexOf(params.value[0]) % t.palette.length],
        opacity: 0.85,
        borderColor: t.pageBg,
        borderWidth: 1,
      },
    },
  ],
});
