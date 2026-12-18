// anyplot.ai
// pdp-basic: Partial Dependence Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
// The harness exposes no "muted" token; this is the style guide's muted anchor
// (confidence-band fill) per theme.
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const RAINFALL = "Rainfall (mm)"; // role: feature_values
const PD = "Δ Predicted Yield (t/ha)"; // role: partial_dependence
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper

// Data: replace this block with your own records, one object per grid value.
// Gradient-boosting model predicting crop yield; partial dependence of the
// rainfall feature, averaged over all other features, centered at zero.
const data = (() => {
  const points = 60;
  const lo = 200;
  const hi = 1400;
  const center = 650;
  const grid = Array.from({ length: points }, (_, i) => lo + (i * (hi - lo)) / (points - 1));
  const raw = grid.map((r) => {
    const logistic = 3.0 / (1 + Math.exp(-(r - 550) / 140));
    const waterlogging = r > 900 ? 0.0000009 * Math.pow(r - 900, 2) : 0;
    return logistic - waterlogging;
  });
  const mean = raw.reduce((a, b) => a + b, 0) / raw.length;
  // Band is widest at the tails, where training samples are sparse.
  return grid.map((r, i) => {
    const pd = raw[i] - mean;
    const half = 0.15 + 0.9 * Math.pow(Math.abs(r - center) / center, 1.4);
    return { [RAINFALL]: r, [PD]: pd, [CI_LOWER]: pd - half, [CI_UPPER]: pd + half };
  });
})();

// Plot: reads only data and the constants above
const xs = data.map((d) => d[RAINFALL]);
const lowers = data.map((d) => d[CI_LOWER]);
const uppers = data.map((d) => d[CI_UPPER]);
const hasBand = data.every((d) => Number.isFinite(d[CI_LOWER]) && Number.isFinite(d[CI_UPPER]));
// Round the y limits outward to 0.5 so the axis ends on a gridline.
const yMin = Math.floor(Math.min(...(hasBand ? lowers : data.map((d) => d[PD]))) / 0.5) * 0.5;
const yMax = Math.ceil(Math.max(...(hasBand ? uppers : data.map((d) => d[PD]))) / 0.5) * 0.5;

const chart = echarts.init(document.getElementById("container"));

const titleText = "Crop Yield vs. Rainfall · pdp-basic · javascript · echarts · anyplot.ai";
const baseTitleFontSize = 22;
const titleFontSize =
  titleText.length > 67 ? Math.round((baseTitleFontSize * 67) / titleText.length) : baseTitleFontSize;

const legendNames = ["Partial dependence"].concat(hasBand ? ["Confidence interval"] : []);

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
    data: legendNames.map((name) => ({ name, icon: name === "Partial dependence" ? "path://M0,4 L24,4 L24,8 L0,8 Z" : "roundRect" })),
    top: 70,
    itemWidth: 30,
    itemHeight: 14,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 110, right: 60, top: 120, bottom: 100 },
  xAxis: {
    type: "value",
    min: Math.min(...xs),
    max: Math.max(...xs),
    name: RAINFALL,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: yMin,
    max: yMax,
    interval: 0.5,
    name: PD,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => (v > 0 ? "+" : "") + v.toFixed(1),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [].concat(
    hasBand
      ? [
          {
            name: "CI lower (hidden)",
            type: "line",
            data: data.map((d) => [d[RAINFALL], d[CI_LOWER]]),
            stack: "confidence",
            stackStrategy: "all",
            symbol: "none",
            lineStyle: { opacity: 0 },
            areaStyle: { opacity: 0 },
            silent: true,
            z: 1,
          },
          {
            name: "Confidence interval",
            type: "line",
            data: data.map((d) => [d[RAINFALL], d[CI_UPPER] - d[CI_LOWER]]),
            stack: "confidence",
            stackStrategy: "all",
            symbol: "none",
            lineStyle: { opacity: 0 },
            areaStyle: { color: MUTED, opacity: 0.25 },
            itemStyle: { color: MUTED, opacity: 0.25 },
            silent: true,
            z: 1,
          },
        ]
      : [],
    [
      {
        name: "Partial dependence",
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
    ]
  ),
});
