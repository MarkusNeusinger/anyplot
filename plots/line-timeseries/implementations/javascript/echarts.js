// anyplot.ai
// line-timeseries: Time Series Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const TEMPERATURE = "Temperature (°C)"; // role: value

// Data: replace this block with your own records, one object per row
// Daily outdoor temperature over a full year: seasonal trend + noise from a fixed-seed LCG
let seed = 42;
const data = Array.from({ length: 365 }, (_, i) => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  const noise = (seed / 4294967296 - 0.5) * 4;
  const seasonal = 12 + 10 * Math.sin((2 * Math.PI * i) / 365 - Math.PI / 2);
  return {
    [DATE]: new Date(Date.UTC(2025, 0, 1 + i)).toISOString().slice(0, 10),
    [TEMPERATURE]: Number((seasonal + noise).toFixed(1)),
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null);
const points = rows.map((d) => [new Date(d[DATE]).getTime(), d[TEMPERATURE]]);
const values = rows.map((d) => d[TEMPERATURE]).filter((v) => v != null);
const peak = points.reduce((a, p) => (p[1] > a[1] ? p : a));
const trough = points.reduce((a, p) => (p[1] < a[1] ? p : a));
const average = Number((values.reduce((s, v) => s + v, 0) / values.length).toFixed(1));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Outdoor Temperature · line-timeseries · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 100, right: 70, top: 110, bottom: 90 },
  dataZoom: [{ type: "inside" }],
  xAxis: {
    type: "time",
    name: DATE,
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
    name: TEMPERATURE,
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
      name: TEMPERATURE,
      data: points,
      showSymbol: false,
      smooth: false,
      lineStyle: { color: t.palette[0], width: 3 },
      itemStyle: { color: t.palette[0] },
      markPoint: {
        symbol: "circle",
        symbolSize: 10,
        itemStyle: { color: t.palette[0] },
        label: { color: t.ink, fontSize: 13, formatter: (p) => `${p.value}°C` },
        data: [
          {
            name: "Peak",
            coord: peak,
            value: peak[1],
            label: { position: "right", offset: [8, 0] },
          },
          {
            name: "Trough",
            coord: trough,
            value: trough[1],
            label: { position: "right", offset: [24, 22] },
          },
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
