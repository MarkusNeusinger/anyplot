// anyplot.ai
// gain-curve: Cumulative Gains Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const Y_TRUE = "Churned";  // role: y_true
const Y_SCORE = "Churn score";  // role: y_score

// Data: replace this block with your own records, one object per row
// Fixed-seed LCG — the browser has no seeded RNG.
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);

// Simulated churn-prediction model: 2000 customers, ~18% actually churned.
// The model score correlates with the true outcome but overlaps realistically.
const data = Array.from({ length: 2000 }, () => {
  const churned = rand() < 0.18 ? 1 : 0;
  const score = churned ? 0.35 + 0.65 * rand() : 0.05 + 0.55 * rand();
  return { [Y_TRUE]: churned, [Y_SCORE]: score };
});

// Plot: reads only data and the constants above
const FULL = 100; // both axes are percentages

const ranked = data.slice().sort((a, b) => b[Y_SCORE] - a[Y_SCORE]);
const totalPositives = ranked.reduce((sum, d) => sum + d[Y_TRUE], 0);
const modelCurve = [[0, 0]];
let capturedPositives = 0;
ranked.forEach((d, i) => {
  capturedPositives += d[Y_TRUE];
  modelCurve.push([((i + 1) / ranked.length) * FULL, (capturedPositives / totalPositives) * FULL]);
});

// The random-selection baseline is the identity line y = x, so the gap
// between it and the model curve at any targeted % is simply (captured - targeted).
// Stacking an invisible "lower" series (= the baseline value) with a
// transparent-line/filled "diff" series on top shades exactly that gap.
const gainBandLower = modelCurve.map(([x]) => [x, x]);
const gainBandDiff = modelCurve.map(([x, y]) => [x, Math.max(y - x, 0)]);

// Elbow annotation: first point where the model has captured all positives.
let elbowIndex = modelCurve.findIndex(([, y]) => y >= FULL);
if (elbowIndex === -1) elbowIndex = modelCurve.length - 1;
const elbowPoint = modelCurve[elbowIndex];

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "gain-curve · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: [
      "Model",
      // Three dashes, so the glyph matches the dashed baseline it explains.
      { name: "Random selection", icon: "path://M0,0H8V4H0ZM12,0H20V4H12ZM24,0H32V4H24Z" },
    ],
    top: 70,
    itemGap: 24,
    icon: "rect",
    itemWidth: 28,
    itemHeight: 4,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "axis",
    valueFormatter: (value) => `${value.toFixed(1)}%`,
  },
  grid: { left: 90, right: 60, top: 150, bottom: 90 },
  xAxis: {
    type: "value",
    name: "Percentage of customers targeted",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: FULL,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: "Cumulative churners captured",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: FULL,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "__gain-band-lower",
      type: "line",
      data: gainBandLower,
      symbol: "none",
      silent: true,
      stack: "gain-band",
      lineStyle: { opacity: 0 },
      tooltip: { show: false },
      z: 0,
    },
    {
      name: "__gain-band-diff",
      type: "line",
      data: gainBandDiff,
      symbol: "none",
      silent: true,
      stack: "gain-band",
      lineStyle: { opacity: 0 },
      areaStyle: { color: t.palette[0], opacity: 0.15 },
      tooltip: { show: false },
      z: 0,
    },
    {
      name: "Random selection",
      type: "line",
      data: [[0, 0], [FULL, FULL]],
      symbol: "none",
      color: t.ink,
      lineStyle: { color: t.ink, width: 2, type: "dashed" },
      z: 1,
    },
    {
      name: "Model",
      type: "line",
      data: modelCurve,
      symbol: "none",
      color: t.palette[0],
      lineStyle: { color: t.palette[0], width: 3.5 },
      z: 2,
      markPoint: {
        symbol: "circle",
        symbolSize: 10,
        itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 2 },
        label: {
          color: t.ink,
          fontSize: 13,
          fontWeight: "bold",
          position: "top",
          formatter: () => `100% captured at ${elbowPoint[0].toFixed(0)}% targeted`,
        },
        data: [{ coord: elbowPoint }],
      },
    },
  ],
});
