// anyplot.ai
// polar-basic: Basic Polar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Wind direction"; // role: theta
const FREQUENCY = "Frequency (%)"; // role: radius

// Data: wind-direction frequency, the percentage of observations the wind
// blew from each of the 16 compass points, with a prevailing wind out of the SW
const compass = [
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
];
const prevailingIndex = compass.indexOf("SW");
const rawWeights = compass.map((_, i) => {
  const angularDist = Math.min(
    Math.abs(i - prevailingIndex),
    compass.length - Math.abs(i - prevailingIndex),
  );
  return 27 * Math.exp(-(angularDist ** 2) / (2 * 3.2 ** 2)) + 2.5;
});
const weightSum = rawWeights.reduce((sum, w) => sum + w, 0);
const data = compass.map((name, i) => ({
  [DIRECTION]: name,
  [FREQUENCY]: Math.round((rawWeights[i] / weightSum) * 1000) / 10,
}));

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "polar-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  polar: {
    center: ["50%", "54%"],
    radius: "78%",
  },
  angleAxis: {
    type: "category",
    data: data.map((d) => d[DIRECTION]),
    // category sectors start at startAngle; shift half a sector so the first one is centered on top
    startAngle: 90 + 180 / data.length,
    clockwise: true,
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    splitLine: { lineStyle: { color: t.grid } },
  },
  radiusAxis: {
    type: "value",
    name: FREQUENCY,
    nameTextStyle: { color: t.inkSoft, fontSize: 13 },
    min: 0,
    z: 10,
    axisLine: { show: false },
    axisLabel: {
      color: t.ink,
      fontSize: 13,
      backgroundColor: t.pageBg,
      padding: [2, 4],
      borderRadius: 3,
    },
    splitLine: { lineStyle: { color: t.grid } },
    splitNumber: 4,
  },
  series: [
    {
      type: "bar",
      coordinateSystem: "polar",
      name: FREQUENCY,
      data: data.map((d) => d[FREQUENCY]),
      itemStyle: { color: t.palette[0], borderColor: t.palette[0], borderWidth: 1 },
      barCategoryGap: "20%",
    },
  ],
});
