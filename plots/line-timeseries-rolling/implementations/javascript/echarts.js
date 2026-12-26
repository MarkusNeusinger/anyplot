// anyplot.ai
// line-timeseries-rolling: Time Series with Rolling Average Overlay
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date / Hour (UTC)"; // role: date
const VALUE = "Temperature (°C)"; // role: value
const ROLLING = "24-Hour Rolling Average"; // role: rolling_avg

// Fixed-seed LCG: the browser has no seeded RNG
let seed = 42;
function lcgRandom() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// Data: replace this block with your own records, one object per row
// Hourly outdoor temperature over 10 days with a 24-hour rolling mean
const HOURS = 240;
const WINDOW = 24;
const START = Date.UTC(2024, 5, 1);
const temps = Array.from({ length: HOURS }, (_, i) => {
  const dailyCycle = 6 * Math.sin(((i % 24) / 24) * 2 * Math.PI - Math.PI / 2);
  const seasonalDrift = 3 * Math.sin((i / HOURS) * Math.PI);
  const noise = (lcgRandom() - 0.5) * 4;
  return 18 + dailyCycle + seasonalDrift + noise;
});
const data = temps.map((temp, i) => ({
  [DATE]: new Date(START + i * 3600 * 1000).toISOString(),
  [VALUE]: temp,
  [ROLLING]: i < WINDOW - 1 ? null : temps.slice(i - WINDOW + 1, i + 1).reduce((a, b) => a + b, 0) / WINDOW,
}));

// Plot: reads only data and the constants above
const points = (column) => data.filter((d) => d[DATE] != null).map((d) => [new Date(d[DATE]).getTime(), d[column]]);
const rawOpacity = window.ANYPLOT_THEME === "dark" ? 0.75 : 0.35;
const UNIT = "°C";
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  color: [t.palette[0], t.palette[1]],
  backgroundColor: "transparent",
  title: {
    text: "line-timeseries-rolling · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 25, fontWeight: 500 },
  },
  grid: { left: 90, right: 60, top: 100, bottom: 160 },
  legend: {
    data: ["Raw Data", ROLLING],
    bottom: 15,
    textStyle: { color: t.inkSoft, fontSize: 16 },
    icon: "rect",
    itemWidth: 24,
    itemHeight: 3,
  },
  tooltip: {
    trigger: "axis",
    formatter: (items) => {
      const when = new Date(items[0].value[0]).toISOString().slice(0, 16).replace("T", " ");
      const rows = items.map((it) => {
        const v = it.value[1];
        return `${it.marker} ${it.seriesName}: <b>${v == null ? "–" : `${v.toFixed(1)} ${UNIT}`}</b>`;
      });
      return [`${when} UTC`, ...rows].join("<br/>");
    },
  },
  dataZoom: [
    { type: "inside", xAxisIndex: 0 },
    {
      type: "slider",
      xAxisIndex: 0,
      bottom: 60,
      height: 20,
      borderColor: t.grid,
      fillerColor: `${t.palette[0]}33`,
      handleStyle: { color: t.palette[0] },
      textStyle: { color: t.inkSoft, fontSize: 12 },
      dataBackground: {
        lineStyle: { color: t.inkSoft },
        areaStyle: { color: t.grid },
      },
    },
  ],
  xAxis: {
    type: "time",
    name: DATE,
    nameLocation: "middle",
    nameGap: 32,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: VALUE,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Raw Data",
      type: "line",
      data: points(VALUE),
      showSymbol: false,
      itemStyle: { color: t.palette[0], opacity: rawOpacity },
      lineStyle: { width: 1.5, color: t.palette[0], opacity: rawOpacity },
      z: 1,
    },
    {
      name: ROLLING,
      type: "line",
      data: points(ROLLING),
      showSymbol: false,
      itemStyle: { color: t.palette[1] },
      lineStyle: { width: 3.5, color: t.palette[1] },
      z: 2,
    },
  ],
});
