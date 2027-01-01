// anyplot.ai
// box-grouped: Grouped Box Plot
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category
const LEVEL = "Experience level"; // role: subcategory
const SCORE = "Performance Score (0-100)"; // role: value

// Data: replace this block with your own records, one object per row
// (deterministic LCG + Box-Muller, so the sample needs no Math.random())
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function randNormal(mean, std) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const N_SAMPLES = 45;
const levelBaseline = { Junior: 60, Mid: 73, Senior: 84 };
const levelSpread = { Junior: 16, Mid: 11, Senior: 6 };
const deptOffset = { Engineering: 4, Sales: -3, Marketing: 1, Support: -6 };
const data = Object.keys(deptOffset).flatMap((dept) =>
  Object.keys(levelBaseline).flatMap((level) =>
    Array.from({ length: N_SAMPLES }, () => ({
      [DEPARTMENT]: dept,
      [LEVEL]: level,
      [SCORE]: Math.min(100, Math.max(0, randNormal(levelBaseline[level] + deptOffset[dept], levelSpread[level]))),
    })),
  ),
);

// Plot: reads only data and the constants above
// NOTE: echarts.dataTool.prepareBoxplotData is unavailable here -- the harness
// loads only the core `echarts` bundle, not the separate dataTool extension
// that mounts it, so quartiles/fences are computed by hand below.
function quantile(sorted, q) {
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  const rest = pos - base;
  return sorted[base + 1] !== undefined
    ? sorted[base] + rest * (sorted[base + 1] - sorted[base])
    : sorted[base];
}

function boxStats(values) {
  const sorted = values.slice().sort((a, b) => a - b);
  const q1 = quantile(sorted, 0.25);
  const median = quantile(sorted, 0.5);
  const q3 = quantile(sorted, 0.75);
  const iqr = q3 - q1;
  const lowerFence = q1 - 1.5 * iqr;
  const upperFence = q3 + 1.5 * iqr;
  const inliers = sorted.filter((v) => v >= lowerFence && v <= upperFence);
  const outliers = sorted.filter((v) => v < lowerFence || v > upperFence);
  return {
    whiskerLow: inliers.length ? inliers[0] : q1,
    q1,
    median,
    q3,
    whiskerHigh: inliers.length ? inliers[inliers.length - 1] : q3,
    outliers,
  };
}

const departments = [...new Set(data.map((d) => d[DEPARTMENT]))];
const levels = [...new Set(data.map((d) => d[LEVEL]))];

// ECharts places the boxplot series of one category axis side by side: with n
// series each box takes 0.8/n of the band less 30% gaps, and its centre sits
// step bands from its neighbour's. Outlier points use the same offsets.
const bandShare = 0.8 / levels.length;
const boxStep = bandShare * 0.3 + (0.8 - bandShare * 0.3 * (levels.length - 1)) / levels.length;

const outlierItems = [];
const boxSeries = levels.map((level, j) => {
  const items = departments.map((dept, i) => {
    const samples = data
      .filter((d) => d[DEPARTMENT] === dept && d[LEVEL] === level && d[SCORE] != null)
      .map((d) => d[SCORE]);
    const stats = boxStats(samples);
    stats.outliers.forEach((v) => {
      outlierItems.push({
        name: `${level} · ${dept} outlier`,
        value: [i + (j - (levels.length - 1) / 2) * boxStep, v],
        itemStyle: { color: t.palette[j], borderColor: t.pageBg, borderWidth: 1 },
      });
    });
    return {
      name: `${level} · ${dept}`,
      value: [stats.whiskerLow, stats.q1, stats.median, stats.q3, stats.whiskerHigh],
    };
  });
  return {
    name: level,
    type: "boxplot",
    data: items,
    itemStyle: { color: t.elevatedBg, borderColor: t.palette[j], borderWidth: 2.5 },
  };
});

const scores = data.map((d) => d[SCORE]).filter((v) => v != null);
const yMin = Math.floor((Math.min(...scores) - 2) / 10) * 10;
const yMax = Math.ceil(Math.max(...scores) / 10) * 10;

const title = "box-grouped · javascript · echarts · anyplot.ai";

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    subtext: "Scores rise and tighten from Junior to Senior in every department",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  legend: {
    data: levels.map((level, j) => ({
      name: level,
      itemStyle: { color: t.elevatedBg, borderColor: t.palette[j], borderWidth: 2 },
    })),
    selectedMode: false,
    top: 92,
    itemWidth: 18,
    itemHeight: 14,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "item",
    formatter: (params) => {
      if (params.seriesType === "boxplot") {
        // At hover time params.value carries the category index in front of the
        // five statistics, so take the statistics from the item's own list.
        const [low, q1, median, q3, high] = params.data.value;
        return [
          `<strong>${params.name}</strong>`,
          `Upper whisker: ${high.toFixed(1)}`,
          `Q3: ${q3.toFixed(1)}`,
          `Median: ${median.toFixed(1)}`,
          `Q1: ${q1.toFixed(1)}`,
          `Lower whisker: ${low.toFixed(1)}`,
        ].join("<br/>");
      }
      return `<strong>${params.name}</strong><br/>Score: ${params.data.value[1].toFixed(1)}`;
    },
  },
  grid: { left: 130, right: 70, top: 158, bottom: 90 },
  // Hidden numeric twin of the category axis: outlier points need fractional
  // x positions, which a category axis would snap to the band centre.
  xAxis: [
    {
      type: "category",
      data: departments,
      axisLabel: { color: t.inkSoft, fontSize: 14, interval: 0 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    { type: "value", min: -0.5, max: departments.length - 0.5, show: false },
  ],
  yAxis: {
    type: "value",
    name: SCORE,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: yMin,
    interval: 10,
    max: yMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    ...boxSeries,
    {
      name: "Outliers",
      type: "scatter",
      xAxisIndex: 1,
      data: outlierItems,
      symbolSize: 12,
      itemStyle: { opacity: 1 },
      z: 3,
    },
  ],
});
