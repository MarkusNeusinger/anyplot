// anyplot.ai
// line-styled: Styled Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date";  // role: x
const CITY = "City";  // series name for each line
const TEMP = "Avg. Temperature (°C)";  // role: y_

// Data: daily average temperature by city over one year (annual cosine plus a small wobble)
const cityParams = [
  { name: "Berlin", mean: 10, amplitude: 10, peakDay: 208 },
  { name: "Madrid", mean: 17, amplitude: 10, peakDay: 208 },
  { name: "Oslo", mean: 7, amplitude: 11, peakDay: 208 },
  { name: "Cairo", mean: 21.5, amplitude: 7.5, peakDay: 208 },
];
const data = cityParams.flatMap((city) =>
  Array.from({ length: 365 }, (_, i) => {
    const day = i + 1;
    const annual = city.amplitude * Math.cos((2 * Math.PI * (day - city.peakDay)) / 365);
    const wobble = 1.2 * Math.cos((2 * Math.PI * day) / 9) + 0.6 * Math.cos((2 * Math.PI * day) / 23);
    return {
      [DAY]: new Date(Date.UTC(2023, 0, day)).toISOString().slice(0, 10),
      [CITY]: city.name,
      [TEMP]: Math.round((city.mean + annual + wobble) * 10) / 10,
    };
  }),
);

// Plot: reads only data and the constants above
const days = [...new Set(data.map((d) => d[DAY]))];
const cities = [...new Set(data.map((d) => d[CITY]))];
const dashPatterns = ["solid", "dashed", "dotted", [8, 4, 2, 4]];
const lineWidth = 3;
const title = "Daily Temperature by City · line-styled · javascript · echarts · anyplot.ai";
const monthName = (iso) => new Date(iso).toLocaleString("en-US", { month: "short", timeZone: "UTC" });

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: Math.round(22 * Math.min(1, 67 / title.length)), fontWeight: 500 },
  },
  legend: {
    top: 68,
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemWidth: 56,
    itemHeight: 3,
  },
  grid: { left: 90, right: 60, top: 130, bottom: 70 },
  xAxis: {
    type: "category",
    data: days,
    boundaryGap: false,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      interval: (index, value) => value.endsWith("-01"),
      formatter: (value) => monthName(value),
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: TEMP,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: cities.map((city, i) => ({
    name: city,
    type: "line",
    data: days.map((day) => data.find((d) => d[CITY] === city && d[DAY] === day)?.[TEMP] ?? null),
    lineStyle: { type: dashPatterns[i % dashPatterns.length], width: lineWidth, color: t.palette[i % t.palette.length] },
    itemStyle: { color: t.palette[i % t.palette.length] },
    symbol: "none",
  })),
});
