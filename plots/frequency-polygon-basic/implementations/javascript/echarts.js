// anyplot.ai
// frequency-polygon-basic: Frequency Polygon for Distribution Comparison
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REACTION = "Reaction Time (ms)"; // role: values
const CONDITION = "Condition"; // role: group

const BIN_COUNT = 18;
const LINE_STYLES = ["solid", "dashed", "dotted"];

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

function normalSamples(rand, mean, std, n) {
  const samples = [];
  for (let i = 0; i < n; i++) {
    const u1 = rand();
    const u2 = rand();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    samples.push(mean + z * std);
  }
  return samples;
}

const rand = lcg(42);
const data = [
  ["Placebo", 450, 60],
  ["Caffeine", 400, 50],
  ["Sleep-deprived", 520, 80],
].flatMap(([name, mean, std]) =>
  normalSamples(rand, mean, std, 300).map((v) => ({ [CONDITION]: name, [REACTION]: v })),
);

// Plot: reads only data and the constants above
const names = [...new Set(data.map((d) => d[CONDITION]))];
const allValues = data.map((d) => d[REACTION]).filter((v) => v != null);

// Shared bin edges across all groups so the polygons compare fairly.
const dataMin = Math.min(...allValues);
const dataMax = Math.max(...allValues);
const binWidth = (dataMax - dataMin) / BIN_COUNT;
const midpoints = Array.from({ length: BIN_COUNT }, (_, i) => dataMin + (i + 0.5) * binWidth);

const polygons = names.map((name) => {
  const counts = new Array(BIN_COUNT).fill(0);
  data
    .filter((d) => d[CONDITION] === name && d[REACTION] != null)
    .forEach((d) => {
      counts[Math.min(BIN_COUNT - 1, Math.floor((d[REACTION] - dataMin) / binWidth))] += 1;
    });
  // Extend to zero at both ends so the polygon closes.
  return [
    [midpoints[0] - binWidth, 0],
    ...counts.map((c, i) => [midpoints[i], c]),
    [midpoints[BIN_COUNT - 1] + binWidth, 0],
  ];
});

const chart = echarts.init(document.getElementById("container"));

const title = "frequency-polygon-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    data: names,
    top: 76,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 28,
    itemHeight: 3,
  },
  tooltip: {
    trigger: "axis",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) =>
      [
        `${Math.round(params[0].value[0])} ms`,
        ...params.map((p) => `${p.marker} ${p.seriesName}: ${p.value[1]}`),
      ].join("<br/>"),
  },
  grid: { left: 100, right: 60, top: 150, bottom: 90 },
  xAxis: {
    type: "value",
    name: REACTION,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine: { show: false },
    splitLine: { show: false },
    min: midpoints[0] - 1.5 * binWidth,
    max: midpoints[BIN_COUNT - 1] + 1.5 * binWidth,
  },
  yAxis: {
    type: "value",
    name: "Frequency (count)",
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.grid, width: 1 } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: names.map((name, i) => ({
    name,
    type: "line",
    data: polygons[i],
    symbol: "circle",
    symbolSize: 7,
    lineStyle: { width: 3, type: LINE_STYLES[i % LINE_STYLES.length], color: t.palette[i] },
    itemStyle: { color: t.palette[i] },
    areaStyle: { color: t.palette[i], opacity: 0.12 },
    emphasis: { focus: "series", lineStyle: { width: 4 } },
  })),
});
