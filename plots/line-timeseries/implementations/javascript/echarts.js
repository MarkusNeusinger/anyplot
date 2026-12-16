// anyplot.ai
// line-timeseries: Time Series Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const TEMP = "Temperature (°C)"; // role: value

// Data: replace this block with your own records, one object per row
// Daily outdoor temperature readings over a full year: seasonal trend + noise,
// generated with a fixed-seed LCG since the browser has no seeded RNG.
let seed = 42;
const nextRandom = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const numDays = 365;
const startMs = Date.UTC(2025, 0, 1);
const data = Array.from({ length: numDays }, (_, i) => {
  const seasonal = 12 + 10 * Math.sin((2 * Math.PI * i) / numDays - Math.PI / 2);
  const noise = (nextRandom() - 0.5) * 4;
  return {
    [DAY]: new Date(startMs + i * 86400000).toISOString().slice(0, 10),
    [TEMP]: Number((seasonal + noise).toFixed(1)),
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DAY] != null && d[TEMP] != null);
const points = rows.map((d) => [new Date(d[DAY]).getTime(), d[TEMP]]);
const values = rows.map((d) => d[TEMP]);
const peakPoint = points[values.indexOf(Math.max(...values))];
const troughPoint = points[values.indexOf(Math.min(...values))];
const average = Number((values.reduce((sum, v) => sum + v, 0) / values.length).toFixed(1));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Outdoor Temperature · line-timeseries · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 20 },
  },
  grid: { left: 100, right: 70, top: 110, bottom: 90 },
  dataZoom: [{ type: "inside" }],
  xAxis: {
    type: "time",
    name: DAY,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid, opacity: 0.6 } },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: TEMP,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    nameGap: 55,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid, opacity: 0.6 } },
  },
  series: [
    {
      type: "line",
      name: TEMP,
      data: points,
      showSymbol: false,
      smooth: false,
      lineStyle: { color: t.palette[0], width: 3 },
      itemStyle: { color: t.palette[0] },
      markPoint: {
        symbol: "circle",
        symbolSize: 10,
        itemStyle: { color: t.palette[0] },
        label: {
          color: t.ink,
          fontSize: 13,
          position: "right",
          offset: [8, 0],
          formatter: (p) => `${p.value}°C`,
        },
        data: [
          { name: "Peak", coord: peakPoint, value: peakPoint[1] },
          { name: "Trough", coord: troughPoint, value: troughPoint[1] },
        ],
      },
      markLine: {
        symbol: "none",
        label: { color: t.inkSoft, fontSize: 13, formatter: `Avg ${average}°C` },
        lineStyle: { color: t.inkSoft, type: "dashed" },
        data: [{ yAxis: average }],
      },
    },
  ],
});
