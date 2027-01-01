// anyplot.ai
// pdp-basic: Partial Dependence Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
// The harness has no "muted" token, so the band fill is derived per theme
// (Imprint muted anchor).
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const RAINFALL = "Rainfall (mm)"; // role: feature_values
const PD = "Partial dependence"; // role: partial_dependence
const LOWER = "CI lower"; // role: ci_lower
const UPPER = "CI upper"; // role: ci_upper

// Gradient-boosting model predicting crop yield; partial dependence of
// "rainfall" averaged over all other features, centered at zero.
function rawResponse(r) {
  const logistic = 3.0 / (1 + Math.exp(-(r - 550) / 140));
  const waterlogging = r > 900 ? 0.0000009 * Math.pow(r - 900, 2) : 0;
  return logistic - waterlogging;
}

// Data: replace this block with your own records, one row per grid value
const GRID_POINTS = 60;
const grid = Array.from({ length: GRID_POINTS }, (_, i) => 200 + (i * 1200) / (GRID_POINTS - 1));
const raw = grid.map(rawResponse);
const rawMean = raw.reduce((a, b) => a + b, 0) / raw.length;
const data = grid.map((r, i) => {
  // Pointwise half-width: widest at the tails, where training samples are sparse.
  const half = 0.15 + 0.9 * Math.pow(Math.abs(r - 650) / 650, 1.4);
  const pd = raw[i] - rawMean;
  return { [RAINFALL]: r, [PD]: pd, [LOWER]: pd - half, [UPPER]: pd + half };
});

// Plot: reads only data and the constants above
const xs = data.map((d) => d[RAINFALL]);
const yMin = Math.floor(Math.min(...data.map((d) => d[LOWER])));
const yMax = Math.ceil(Math.max(...data.map((d) => d[UPPER])));
const BAND = "Confidence interval";

const chart = echarts.init(document.getElementById("container"));

const titleText = "Crop Yield vs. Rainfall · pdp-basic · javascript · echarts · anyplot.ai";
const baseTitleFontSize = 22;
const titleFontSize =
  titleText.length > 67 ? Math.round((baseTitleFontSize * 67) / titleText.length) : baseTitleFontSize;

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    top: 70,
    itemWidth: 36,
    itemHeight: 14,
    textStyle: { color: t.ink, fontSize: 16 },
    data: [
      { name: PD, icon: "path://M0,0L36,0L36,4L0,4ZM0,-5L0,-5L0,-5ZM0,9L0,9L0,9Z", itemStyle: { color: t.palette[0] } },
      { name: BAND, icon: "rect", itemStyle: { color: MUTED, opacity: 0.25 } },
    ],
  },
  tooltip: {
    trigger: "axis",
    formatter: (params) => {
      const d = data[params[0].dataIndex];
      const f = (v) => (v > 0 ? "+" : "") + v.toFixed(2);
      return `${RAINFALL}: ${d[RAINFALL].toFixed(0)}<br/>${PD}: ${f(d[PD])}<br/>${BAND}: ${f(d[LOWER])} to ${f(d[UPPER])}`;
    },
  },
  grid: { left: 110, right: 60, top: 120, bottom: 90 },
  xAxis: {
    type: "value",
    min: xs[0],
    max: xs[xs.length - 1],
    name: RAINFALL,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: yMin,
    max: yMax,
    interval: 1,
    name: "Δ Predicted Yield (t/ha)",
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => (v > 0 ? "+" : "") + v.toFixed(1),
    },
    axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "CI lower (base)",
      type: "line",
      data: data.map((d) => [d[RAINFALL], d[LOWER]]),
      stack: "band",
      stackStrategy: "all",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { opacity: 0 },
      silent: true,
      tooltip: { show: false },
      z: 1,
    },
    {
      name: BAND,
      type: "line",
      data: data.map((d) => [d[RAINFALL], d[UPPER] - d[LOWER]]),
      stack: "band",
      stackStrategy: "all",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { color: MUTED, opacity: 0.25 },
      itemStyle: { color: MUTED },
      silent: true,
      z: 1,
    },
    {
      name: PD,
      type: "line",
      data: data.map((d) => [d[RAINFALL], d[PD]]),
      symbol: "none",
      lineStyle: { width: 3.5, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: { show: false },
        data: [{ yAxis: 0 }],
      },
      z: 3,
    },
  ],
});
