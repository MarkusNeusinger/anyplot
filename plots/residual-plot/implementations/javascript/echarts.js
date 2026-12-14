// anyplot.ai
// residual-plot: Residual Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const Y_PRED = "Predicted Delivery Time (min)"; // role: y_pred
const Y_TRUE = "Actual Delivery Time (min)"; // role: y_true
const RESIDUAL_LABEL = "Residual (min)"; // axis title for the derived residual

// Seeded generator so the sample is the same on every render
let seed = 42;
const lcg = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const gaussian = () => {
  const u1 = Math.max(lcg(), 1e-9);
  const u2 = lcg();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 300 }, () => {
  const predictedMinutes = 15 + lcg() * 45; // predicted delivery time, 15-60 min
  const noiseScale = 1.2 + 0.06 * predictedMinutes; // mild heteroscedasticity
  return { [Y_PRED]: predictedMinutes, [Y_TRUE]: predictedMinutes + gaussian() * noiseScale };
});

// Plot: reads only data and the constants above
const SIGMA_LIMIT = 2.5; // one multiple of sigma for both the shaded band and the outlier colour
const residualOf = (d) => d[Y_TRUE] - d[Y_PRED];
const residuals = data.map(residualOf);
const fitted = data.map((d) => d[Y_PRED]);
const mean = residuals.reduce((a, b) => a + b, 0) / residuals.length;
const std = Math.sqrt(residuals.reduce((a, b) => a + (b - mean) ** 2, 0) / residuals.length);
const limit = SIGMA_LIMIT * std;

const isOutlier = (d) => Math.abs(residualOf(d)) > limit;
const normalPoints = data.filter((d) => !isOutlier(d)).map((d) => [d[Y_PRED], residualOf(d)]);
const outlierPoints = data.filter(isOutlier).map((d) => [d[Y_PRED], residualOf(d)]);
const outlierName = `Outlier (|z| > ${SIGMA_LIMIT}σ)`;
const bandName = `±${SIGMA_LIMIT}σ band`;

const xMin = Math.floor((Math.min(...fitted) - 2) / 5) * 5;
const xMax = Math.ceil((Math.max(...fitted) + 2) / 5) * 5;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: [t.palette[0], t.palette[4]],
  backgroundColor: "transparent",
  title: {
    text: "residual-plot · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: ["Normal", outlierName, bandName],
    top: 72,
    textStyle: { color: t.ink, fontSize: 18 },
  },
  tooltip: {
    trigger: "item",
    axisPointer: { type: "cross", lineStyle: { color: t.inkSoft, type: "dashed" } },
    formatter: (p) =>
      `${p.seriesName}<br/>Predicted: ${p.value[0].toFixed(1)} min<br/>Residual: ${p.value[1].toFixed(2)} min`,
  },
  grid: { left: 110, right: 60, top: 130, bottom: 90 },
  xAxis: {
    type: "value",
    name: Y_PRED,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: RESIDUAL_LABEL,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Normal",
      type: "scatter",
      data: normalPoints,
      symbolSize: 12,
      itemStyle: { color: t.palette[0], opacity: 0.6 },
      markLine: {
        symbol: "none",
        silent: true,
        lineStyle: { color: t.ink, width: 2, type: "solid" },
        label: { show: false },
        data: [{ yAxis: 0 }],
      },
      markArea: {
        silent: true,
        itemStyle: { color: t.grid },
        data: [
          [
            { yAxis: -limit, xAxis: "min" },
            { yAxis: limit, xAxis: "max" },
          ],
        ],
      },
    },
    {
      name: outlierName,
      type: "scatter",
      data: outlierPoints,
      symbolSize: 18,
      itemStyle: { color: t.palette[4], opacity: 0.9 },
    },
    {
      // legend key for the shaded markArea band (draws no points)
      name: bandName,
      type: "scatter",
      data: [],
      symbol: "rect",
      itemStyle: { color: t.grid, borderColor: t.inkSoft, borderWidth: 1 },
    },
  ],
});
