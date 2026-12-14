// anyplot.ai
// polar-line: Polar Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const WEEKS_PER_YEAR = 52;
const TICK_STEP = 5;

// Columns: set these to your data's column names
const MONTH = "Month of year";  // role: theta
const SERIES = ["Northern hemisphere", "Southern hemisphere"];  // role: radius

// Data: replace this block with your own records, one object per row
// Weekly average temperature (°C) for two hemispheres with opposite seasonal phase:
// one annual sinusoid per hemisphere, calibrated to typical monthly climate normals.
const data = Array.from({ length: WEEKS_PER_YEAR }, (_, week) => {
  const month = (week / WEEKS_PER_YEAR) * MONTH_NAMES.length;
  const season = Math.cos((2 * Math.PI * month) / MONTH_NAMES.length);
  return {
    [MONTH]: month,
    [SERIES[0]]: Math.round((15 - 7 * season) * 10) / 10,
    [SERIES[1]]: Math.round((15 + 6 * season) * 10) / 10,
  };
});

// Plot: reads only data and the constants above
const temps = data.flatMap((d) => SERIES.map((s) => d[s])).filter((v) => v != null);
const radiusMin = Math.floor(Math.min(...temps) / TICK_STEP) * TICK_STEP - TICK_STEP;
const radiusMax = Math.ceil(Math.max(...temps) / TICK_STEP) * TICK_STEP;

// A category angleAxis cannot close the ring, so the angle axis is a value axis
// (one unit per month) and each series repeats its first point one full turn
// later. Polar series data pairs are [radiusValue, angleValue].
const ringOf = (group) => {
  const rows = [...data].sort((a, b) => a[MONTH] - b[MONTH]).filter((d) => d[group] != null);
  return rows.concat([{ ...rows[0], [MONTH]: rows[0][MONTH] + MONTH_NAMES.length }]).map((d) => [d[group], d[MONTH]]);
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "polar-line · javascript · echarts · anyplot.ai",
    left: "center",
    top: 10,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    bottom: 10,
    data: SERIES,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  polar: { center: ["50%", "52%"], radius: "72%" },
  angleAxis: {
    type: "value",
    min: 0,
    max: MONTH_NAMES.length,
    interval: 1,
    startAngle: 90,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (value) => MONTH_NAMES[value] || "" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid, type: "dashed" } },
  },
  radiusAxis: {
    type: "value",
    min: radiusMin,
    max: radiusMax,
    interval: TICK_STEP,
    axisLabel: { color: t.inkSoft, fontSize: 13, formatter: "{value}°C", margin: 18, showMaxLabel: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: SERIES.map((group) => ({
    name: group,
    type: "line",
    coordinateSystem: "polar",
    data: ringOf(group),
    symbol: "circle",
    symbolSize: 6,
    lineStyle: { width: 3 },
  })),
});
