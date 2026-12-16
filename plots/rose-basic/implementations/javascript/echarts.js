// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: category
const RAINFALL = "Rainfall (mm)"; // role: value

// Data: average monthly rainfall for a humid-subtropical coastal city, Jan at
// the top running clockwise, with a Jun-Aug wet season.
const data = [
  { [MONTH]: "Jan", [RAINFALL]: 62 },
  { [MONTH]: "Feb", [RAINFALL]: 58 },
  { [MONTH]: "Mar", [RAINFALL]: 71 },
  { [MONTH]: "Apr", [RAINFALL]: 85 },
  { [MONTH]: "May", [RAINFALL]: 98 },
  { [MONTH]: "Jun", [RAINFALL]: 112 },
  { [MONTH]: "Jul", [RAINFALL]: 125 },
  { [MONTH]: "Aug", [RAINFALL]: 118 },
  { [MONTH]: "Sep", [RAINFALL]: 95 },
  { [MONTH]: "Oct", [RAINFALL]: 82 },
  { [MONTH]: "Nov", [RAINFALL]: 70 },
  { [MONTH]: "Dec", [RAINFALL]: 65 },
];

// Plot: reads only data and the constants above
const values = data.map((d) => d[RAINFALL]).filter((v) => v != null);
const lo = Math.min(...values);
const hi = Math.max(...values);
// Radial scale: gridlines every 30 mm, up to the first multiple of 30 at or above the maximum
const radialMax = Math.ceil(hi / 30) * 30;

// Imprint sequential ramp (marks stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

const chart = echarts.init(document.getElementById("container"));

const title = "rose-basic · javascript · echarts · anyplot.ai";

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    subtext: "Average monthly rainfall (mm) · humid-subtropical coastal city",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14, fontWeight: 400 },
  },
  tooltip: {
    formatter: (p) => `${p.name}: ${p.value} mm`,
  },
  polar: {
    center: ["50%", "52%"],
    radius: ["0%", "72%"],
  },
  angleAxis: {
    type: "category",
    data: data.map((d) => d[MONTH]),
    startAngle: 90,
    clockwise: true,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 16 },
    splitLine: { show: false },
  },
  radiusAxis: {
    type: "value",
    min: 0,
    max: radialMax,
    interval: 30,
    z: 10,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 12,
      formatter: "{value} mm",
      backgroundColor: t.pageBg,
      padding: [2, 4],
      borderRadius: 2,
    },
    splitLine: { lineStyle: { color: t.grid } },
  },
  visualMap: {
    type: "continuous",
    min: lo,
    max: hi,
    dimension: 0,
    seriesIndex: 0,
    orient: "horizontal",
    left: "center",
    bottom: 30,
    itemWidth: 16,
    itemHeight: 220,
    text: [`${hi} mm`, `${lo} mm`],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: ramp },
  },
  series: [
    {
      type: "bar",
      coordinateSystem: "polar",
      z: 2,
      data: values,
      barCategoryGap: "8%",
      itemStyle: {
        borderColor: t.pageBg,
        borderWidth: 2,
        borderRadius: 4,
      },
      emphasis: { itemStyle: { borderColor: t.ink, borderWidth: 2 } },
    },
  ],
});
