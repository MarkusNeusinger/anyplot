// anyplot.ai
// band-basic: Basic Band Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Hours Since Forecast Issued"; // role: x
const LOWER = "Lower bound (°C)"; // role: y_lower
const UPPER = "Upper bound (°C)"; // role: y_upper
const CENTER = "Temperature (°C)"; // role: y_center

// Data: replace this block with your own records, one object per row
// A 48-hour temperature forecast issued at hour 0. Uncertainty (the 90%
// confidence band) widens with lead time, the classic forecast-skill decay
// pattern, while the central estimate follows a diurnal cycle plus mild
// warming drift. A fixed-seed LCG keeps the sample reproducible.
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const data = Array.from({ length: 48 }, (_, h) => {
  const center = 18 + 6 * Math.sin(((h - 6) / 24) * 2 * Math.PI) + h * 0.03 + (rand() - 0.5) * 0.6;
  const half = 0.4 + h * 0.09;
  return { [HOUR]: h, [LOWER]: center - half, [UPPER]: center + half, [CENTER]: center };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[HOUR] != null);
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "band-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    formatter: (params) => {
      const d = rows[params[0].dataIndex];
      return [
        `Hour +${d[HOUR]}`,
        `Forecast: ${d[CENTER].toFixed(1)}°C`,
        `90% range: ${d[LOWER].toFixed(1)}–${d[UPPER].toFixed(1)}°C`,
      ].join("<br/>");
    },
  },
  legend: {
    data: [{ name: "90% confidence band", icon: "rect" }, "Forecast temperature"],
    top: 66,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 18,
    itemHeight: 12,
  },
  grid: { left: 90, right: 60, top: 130, bottom: 70, containLabel: true },
  xAxis: {
    type: "value",
    name: HOUR,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: 0,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: CENTER,
    nameLocation: "middle",
    nameGap: 64,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    scale: true,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      // Hidden base of the stack: the band is drawn from here up to the upper bound.
      name: "Lower bound",
      type: "line",
      data: rows.map((d) => [d[HOUR], d[LOWER]]),
      stack: "confidence-band",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { opacity: 0 },
      silent: true,
      z: 1,
    },
    {
      name: "90% confidence band",
      type: "line",
      data: rows.map((d) => [d[HOUR], d[UPPER] - d[LOWER]]),
      stack: "confidence-band",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { color: t.palette[0], opacity: 0.22 },
      itemStyle: { color: t.palette[0], opacity: 0.22 },
      z: 1,
    },
    {
      name: "Forecast temperature",
      type: "line",
      data: rows.map((d) => [d[HOUR], d[CENTER]]),
      symbol: "circle",
      symbolSize: 9,
      lineStyle: { width: 3, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      z: 10,
    },
  ],
});
