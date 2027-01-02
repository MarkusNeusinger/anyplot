// anyplot.ai
// curve-bias-variance-tradeoff: Bias-Variance Tradeoff Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COMPLEXITY = "Model Complexity"; // role: model_complexity
const BIAS = "Bias²"; // role: bias_squared
const VARIANCE = "Variance"; // role: variance
const NOISE = "Irreducible Error"; // role: irreducible_error
const TOTAL = "Total Error"; // role: total_error

// Data: replace this block with your own records, one object per row
// Deterministic closed-form curves; complexity spans 1..20 (e.g. polynomial degree)
const data = Array.from({ length: 60 }, (_, i) => {
  const c = 1 + (i * 19) / 59;
  const bias = 4 / (1 + 0.55 * c) + 0.15;
  const variance = 0.012 * c * c + 0.03;
  const noise = 0.35;
  return { [COMPLEXITY]: c, [BIAS]: bias, [VARIANCE]: variance, [NOISE]: noise, [TOTAL]: bias + variance + noise };
});

// Plot: reads only data and the constants above
const ERROR_AXIS = "Prediction Error";
const xs = data.map((d) => d[COMPLEXITY]);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const opt = data.reduce((best, d) => (d[TOTAL] < best[TOTAL] ? d : best), data[0]);
const optX = opt[COMPLEXITY];
const optY = opt[TOTAL];
const yMax = Math.max(...data.map((d) => d[TOTAL]));
const curve = (key) => data.map((d) => [d[COMPLEXITY], d[key]]);
const endLabel = (color, extra = {}) => ({
  show: true,
  formatter: "{a}",
  color,
  fontSize: 14,
  fontWeight: 500,
  distance: 10,
  ...extra,
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "curve-bias-variance-tradeoff · javascript · echarts · anyplot.ai",
    left: "center",
    top: 12,
    textStyle: { color: t.ink, fontSize: 20, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "line", lineStyle: { color: t.inkSoft } },
    backgroundColor: t.pageBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    valueFormatter: (v) => v.toFixed(2),
  },
  grid: { left: 90, right: 170, top: 150, bottom: 90 },
  legend: {
    top: 60,
    textStyle: { color: t.ink, fontSize: 15 },
    itemWidth: 64,
    itemHeight: 3,
  },
  xAxis: {
    type: "value",
    name: COMPLEXITY,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: ERROR_AXIS,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: Math.ceil(yMax),
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: BIAS,
      type: "line",
      data: curve(BIAS),
      showSymbol: false,
      symbol: "none",
      lineStyle: { width: 3.5, color: t.palette[0], type: [24, 10] },
      itemStyle: { color: t.palette[0] },
      endLabel: endLabel(t.palette[0], { offset: [0, -16] }),
      z: 3,
      markArea: {
        silent: true,
        itemStyle: { color: t.palette[0], opacity: 0.1 },
        label: { position: "insideTop", color: t.inkSoft, fontSize: 15 },
        data: [[{ xAxis: xMin, name: "Underfitting zone" }, { xAxis: optX }]],
      },
    },
    {
      name: VARIANCE,
      type: "line",
      data: curve(VARIANCE),
      showSymbol: false,
      symbol: "none",
      lineStyle: { width: 3.5, color: t.palette[1], type: [16, 6, 3, 6] },
      itemStyle: { color: t.palette[1] },
      endLabel: endLabel(t.palette[1]),
      z: 3,
      markArea: {
        silent: true,
        itemStyle: { color: t.palette[1], opacity: 0.1 },
        label: { position: "insideTop", color: t.inkSoft, fontSize: 15 },
        data: [[{ xAxis: optX, name: "Overfitting zone" }, { xAxis: xMax }]],
      },
    },
    {
      name: NOISE,
      type: "line",
      data: curve(NOISE),
      showSymbol: false,
      symbol: "none",
      lineStyle: { width: 2.5, color: t.palette[3], type: [2, 6], cap: "round" },
      itemStyle: { color: t.palette[3] },
      endLabel: endLabel(t.palette[3], { offset: [0, 16] }),
      z: 2,
    },
    {
      name: TOTAL,
      type: "line",
      data: curve(TOTAL),
      showSymbol: false,
      symbol: "none",
      lineStyle: { width: 4, color: t.palette[2] },
      itemStyle: { color: t.palette[2] },
      endLabel: endLabel(t.palette[2], { fontWeight: 600 }),
      z: 4,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.ink, type: "dashed", width: 1.5 },
        label: {
          formatter: "Optimal complexity",
          color: t.ink,
          fontSize: 14,
          position: "insideEndTop",
        },
        data: [{ xAxis: optX }],
      },
      markPoint: {
        silent: true,
        symbol: "circle",
        symbolSize: 14,
        itemStyle: { color: t.palette[2], borderColor: t.pageBg, borderWidth: 2 },
        label: { show: false },
        data: [{ coord: [optX, optY] }],
      },
    },
  ],
  graphic: [
    {
      type: "text",
      left: 90,
      top: 110,
      style: {
        text: `${TOTAL} = ${BIAS} + ${VARIANCE} + ${NOISE}`,
        fill: t.inkSoft,
        fontSize: 15,
        fontStyle: "italic",
      },
    },
  ],
});
