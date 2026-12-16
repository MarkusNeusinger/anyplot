// anyplot.ai
// line-styled: Styled Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date";  // role: x
const CITIES = ["Berlin", "Madrid", "Oslo", "Cairo"];  // role: y_
const TEMP_TITLE = "Avg. Temperature (°C)";  // role: extra

// Data: replace this block with your own records, one object per row
// Daily average temperature by city over one year (2023, °C): an annual
// cosine plus small short-period wobbles so the four line styles stay
// distinguishable across many segments, not just twelve monthly points.
const climate = [
  { mean: 10, amplitude: 10, peakDay: 208 },
  { mean: 17, amplitude: 10, peakDay: 208 },
  { mean: 7, amplitude: 11, peakDay: 208 },
  { mean: 21.5, amplitude: 7.5, peakDay: 208 },
];
function seasonalTemp(mean, amplitude, peakDay, day) {
  const annual = amplitude * Math.cos((2 * Math.PI * (day - peakDay)) / 365);
  const wobble =
    1.2 * Math.cos((2 * Math.PI * day) / 9) +
    0.6 * Math.cos((2 * Math.PI * day) / 23);
  return Math.round((mean + annual + wobble) * 10) / 10;
}
const data = Array.from({ length: 365 }, (_, i) => ({
  [DAY]: new Date(Date.UTC(2023, 0, i + 1)).toISOString().slice(0, 10),
  ...Object.fromEntries(
    CITIES.map((name, k) => [name, seasonalTemp(climate[k].mean, climate[k].amplitude, climate[k].peakDay, i + 1)]),
  ),
}));

// Plot: reads only data and the constants above
const days = data.map((d) => d[DAY]);
const dashPatterns = ["solid", "dashed", "dotted", [8, 4, 2, 4]];
const lineWidth = 3;
const monthLabel = (iso) =>
  new Date(iso).toLocaleString("en-US", { month: "short", timeZone: "UTC" });

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Daily Temperature by City · line-styled · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 18, fontWeight: 500 },
  },
  legend: {
    top: 68,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 28,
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
      interval: (index, value) => String(value).endsWith("-01"),
      formatter: (value) => monthLabel(value),
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: TEMP_TITLE,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 15 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: CITIES.map((city, i) => ({
    name: city,
    type: "line",
    data: data.map((d) => d[city] ?? null),
    lineStyle: { type: dashPatterns[i % dashPatterns.length], width: lineWidth, color: t.palette[i % t.palette.length] },
    itemStyle: { color: t.palette[i % t.palette.length] },
    symbol: "none",
  })),
});
