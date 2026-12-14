// anyplot.ai
// polar-scatter: Polar Scatter Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const THETA = "Wind direction (°)"; // role: theta
const RADIUS = "Wind speed (m/s)"; // role: radius
const CATEGORY = "Time of day"; // role: category

// Data: replace this block with your own records, one object per row
// Wind observations. A tiny LCG stands in for a seeded RNG (Math.random() is not reproducible).
let seed = 42;
const lcg = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const PERIODS = ["morning", "afternoon", "evening"];
const PREVAILING_DIRECTION = [260, 90, 300]; // prevailing bearing per period, degrees
const SPREAD = 35; // degrees of scatter around the prevailing bearing
const POINTS_PER_PERIOD = 42;
const data = PERIODS.flatMap((period, i) =>
  Array.from({ length: POINTS_PER_PERIOD }, () => {
    const jitter = (lcg() - 0.5) * 2 * SPREAD;
    const speed = 4 + lcg() * 6 + (lcg() - 0.5) * 3; // m/s, roughly 2.5-11.5
    return {
      [CATEGORY]: period,
      [THETA]: (PREVAILING_DIRECTION[i] + jitter + 360) % 360,
      [RADIUS]: Math.max(0.5, speed),
    };
  }),
);

// Plot: reads only data and the constants above
const periods = [...new Set(data.map((d) => d[CATEGORY]))];

// Circular mean bearing + mean speed per period, drawn as a dashed radial
// spoke from the center to a diamond at the mean.
const meanByPeriod = periods.map((period) => {
  const rows = data.filter((d) => d[CATEGORY] === period);
  let sumX = 0;
  let sumY = 0;
  let sumR = 0;
  rows.forEach((d) => {
    const rad = (d[THETA] * Math.PI) / 180;
    sumX += Math.cos(rad);
    sumY += Math.sin(rad);
    sumR += d[RADIUS];
  });
  return {
    meanAngle: ((Math.atan2(sumY, sumX) * 180) / Math.PI + 360) % 360,
    meanRadius: sumR / rows.length,
  };
});

const scatterSeries = periods.map((period, i) => ({
  name: period,
  type: "scatter",
  coordinateSystem: "polar",
  symbolSize: 20,
  itemStyle: { color: t.palette[i], opacity: 0.75 },
  data: data.filter((d) => d[CATEGORY] === period).map((d) => [d[RADIUS], d[THETA]]),
}));

const meanSpokes = meanByPeriod.map(({ meanAngle, meanRadius }, i) => ({
  name: `${periods[i]}-mean`,
  type: "line",
  coordinateSystem: "polar",
  symbol: (_value, params) => (params.dataIndex === 1 ? "diamond" : "none"),
  symbolSize: (_value, params) => (params.dataIndex === 1 ? 16 : 0),
  lineStyle: { color: t.palette[i], width: 2, type: "dashed", opacity: 0.9 },
  itemStyle: { color: t.palette[i] },
  data: [
    [0, meanAngle],
    [meanRadius, meanAngle],
  ],
  silent: true,
  z: 3,
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Wind Observations · polar-scatter · javascript · echarts · anyplot.ai",
    subtext: `Radius = ${RADIUS} · Angle = ${THETA}, clockwise from north · dashed spoke = mean bearing`,
    left: "center",
    top: 26,
    textStyle: { color: t.ink, fontSize: 20, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: periods,
    bottom: 20,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 16,
    itemHeight: 16,
  },
  polar: {
    center: ["50%", "55%"],
    radius: "70%",
  },
  angleAxis: {
    type: "value",
    min: 0,
    max: 360,
    interval: 45,
    startAngle: 90,
    clockwise: true,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      margin: 12,
      formatter: "{value}°",
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  radiusAxis: {
    type: "value",
    min: 0,
    name: RADIUS,
    nameGap: 42,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
    splitArea: {
      show: true,
      areaStyle: { color: [t.grid, "transparent"] },
    },
  },
  series: [...scatterSeries, ...meanSpokes],
});
