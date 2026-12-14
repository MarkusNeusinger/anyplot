// anyplot.ai
// stem-basic: Basic Stem Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SAMPLE = "Sample Index (n)"; // role: x
const AMPLITUDE = "Amplitude"; // role: y

// Data: impulse response of a damped second-order system,
// y[n] = exp(-0.12 n) * cos(0.5 n), 40 deterministic samples
const data = Array.from({ length: 40 }, (_, n) => ({
  [SAMPLE]: n,
  [AMPLITUDE]: Number((Math.exp(-0.12 * n) * Math.cos(0.5 * n)).toFixed(4)),
}));

// Plot: reads only data and the constants above
const samples = data.map((d) => String(d[SAMPLE]));
const values = data.map((d) => d[AMPLITUDE]);

const chart = echarts.init(document.getElementById("container"));

// ECharts has no native stem type: thin bars are the stems, scatter dots the markers.
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "stem-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 26 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "line" },
    formatter: (params) => {
      const p = params.find((d) => d.seriesType === "scatter") ?? params[0];
      return `${SAMPLE} = ${p.axisValueLabel}<br/>${AMPLITUDE} = ${p.value.toFixed(4)}`;
    },
  },
  grid: { left: 100, right: 60, top: 100, bottom: 90 },
  xAxis: {
    type: "category",
    data: samples,
    name: SAMPLE,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 4 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: AMPLITUDE,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "stem",
      type: "bar",
      data: values,
      barWidth: 3,
      barGap: "-100%",
      itemStyle: { color: t.palette[0] },
      silent: true,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, width: 1.5, type: "solid" },
        label: { show: false },
        data: [{ yAxis: 0 }],
      },
      z: 2,
    },
    {
      name: "sample value",
      type: "scatter",
      data: values,
      symbolSize: 16,
      itemStyle: { color: t.palette[0] },
      z: 3,
    },
  ],
});
