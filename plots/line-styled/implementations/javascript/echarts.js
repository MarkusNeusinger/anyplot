// anyplot.ai
// line-styled: Styled Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date";  // role: x
const CITIES = ["Berlin", "Madrid", "Oslo", "Cairo"];  // role: y_
const TEMP_TITLE = "Avg. Temperature (°C)";  // role: extra

// Data: replace this block with your own records, one object per row
// Daily average temperature by city over one year (2023, °C): an annual
// cosine plus each city's own warm and cold spells (a slow, seeded random
// walk pulled back to zero), so the four lines wander independently and the
// line styles stay distinguishable across many gently changing segments.
const climate = [
  { mean: 10, amplitude: 10, peakDay: 208, seed: 3 },
  { mean: 17, amplitude: 10, peakDay: 208, seed: 7 },
  { mean: 7, amplitude: 11, peakDay: 208, seed: 74 },
  { mean: 21.5, amplitude: 7.5, peakDay: 208, seed: 75 },
];
const DAYS = 365;
function makeLcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return (s + 0.5) / 4294967296;
  };
}
// Warm and cold spells: AR(1) deviations, centred on zero and soft-limited to +-4 °C
function spells(seed) {
  const rand = makeLcg(seed);
  const gauss = () => Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
  let x = 0;
  const raw = Array.from({ length: DAYS + 60 }, () => (x = 0.93 * x + gauss())).slice(60);
  const avg = raw.reduce((a, b) => a + b, 0) / DAYS;
  const sd = Math.sqrt(raw.reduce((a, b) => a + (b - avg) ** 2, 0) / DAYS);
  return raw.map((v) => 4 * Math.tanh(((v - avg) / sd) * 1.1 / 4));
}
const deviations = climate.map((c) => spells(c.seed));
const data = Array.from({ length: DAYS }, (_, i) => ({
  [DAY]: new Date(Date.UTC(2023, 0, i + 1)).toISOString().slice(0, 10),
  ...Object.fromEntries(
    CITIES.map((name, k) => {
      const { mean, amplitude, peakDay } = climate[k];
      const annual = amplitude * Math.cos((2 * Math.PI * (i + 1 - peakDay)) / DAYS);
      return [name, Math.round((mean + annual + deviations[k][i]) * 10) / 10];
    }),
  ),
}));

// Plot: reads only data and the constants above
const days = data.map((d) => d[DAY]);
const dashPatterns = ["solid", [10, 5], [3, 4], [8, 4, 2, 4]];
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
  tooltip: {
    trigger: "axis",
    backgroundColor: t.elevatedBg ?? t.bg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    valueFormatter: (v) => (v == null ? "–" : `${v} °C`),
  },
  legend: {
    top: 68,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 60,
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
