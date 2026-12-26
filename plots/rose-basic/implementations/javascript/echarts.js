// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Hour of day"; // role: category
const CALLS = "Calls"; // role: value

// Data: calls to an invented city's emergency number in one month, by hour of the day
// (about 9,700 in all): quiet before dawn, a morning climb and a long plateau until 18.
const data = [
  { [HOUR]: 0, [CALLS]: 270 },
  { [HOUR]: 1, [CALLS]: 210 },
  { [HOUR]: 2, [CALLS]: 170 },
  { [HOUR]: 3, [CALLS]: 145 },
  { [HOUR]: 4, [CALLS]: 130 },
  { [HOUR]: 5, [CALLS]: 150 },
  { [HOUR]: 6, [CALLS]: 240 },
  { [HOUR]: 7, [CALLS]: 370 },
  { [HOUR]: 8, [CALLS]: 470 },
  { [HOUR]: 9, [CALLS]: 510 },
  { [HOUR]: 10, [CALLS]: 530 },
  { [HOUR]: 11, [CALLS]: 540 },
  { [HOUR]: 12, [CALLS]: 560 },
  { [HOUR]: 13, [CALLS]: 550 },
  { [HOUR]: 14, [CALLS]: 565 },
  { [HOUR]: 15, [CALLS]: 575 },
  { [HOUR]: 16, [CALLS]: 580 },
  { [HOUR]: 17, [CALLS]: 590 },
  { [HOUR]: 18, [CALLS]: 570 },
  { [HOUR]: 19, [CALLS]: 490 },
  { [HOUR]: 20, [CALLS]: 430 },
  { [HOUR]: 21, [CALLS]: 380 },
  { [HOUR]: 22, [CALLS]: 340 },
  { [HOUR]: 23, [CALLS]: 320 },
];

// Plot: reads only data and the constants above
const n = data.length;
const values = data.map((d) => d[CALLS]);
const hi = Math.max(...values.filter((v) => v != null));
// Rings every 200 calls, up to the first multiple at or above the maximum
const step = 200;
const radialMax = Math.ceil(hi / step) * step;
const rings = Array.from({ length: radialMax / step }, (_, k) => (k + 1) * step);
// Ring numbers sit on the boundary between the wedges of hours 4 and 5, where the wedges are low
const labelAt = 4.5;
const pad = (h) => String(h % 24).padStart(2, "0");

const chart = echarts.init(document.getElementById("container"));

const title = "rose-basic · javascript · echarts · anyplot.ai";

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    subtext: "Calls to a city's emergency number in one month, by hour of the day",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14, fontWeight: 400 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (p) => (p.seriesType === "bar" ? `${pad(data[p.dataIndex][HOUR])}:00 to ${pad(data[p.dataIndex][HOUR] + 1)}:00 · ${p.value} calls` : ""),
  },
  polar: {
    center: ["50%", "53%"],
    radius: ["0%", "80%"],
  },
  angleAxis: {
    type: "category",
    data: data.map((d) => String(d[HOUR])),
    startAngle: 90 + 180 / n,
    clockwise: true,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 16, interval: 0, margin: 40 },
    splitLine: { show: false },
  },
  radiusAxis: {
    type: "value",
    min: 0,
    max: radialMax,
    interval: step,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "bar",
      coordinateSystem: "polar",
      z: 2,
      data: values,
      barCategoryGap: "6%",
      itemStyle: {
        color: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2,
        borderRadius: 3,
      },
      emphasis: { itemStyle: { borderColor: t.ink, borderWidth: 2 } },
    },
    {
      type: "scatter",
      coordinateSystem: "polar",
      z: 10,
      silent: true,
      symbolSize: 0,
      data: rings.map((r) => [r, labelAt]),
      label: {
        show: true,
        position: "inside",
        formatter: (p) => String(p.value[0]),
        color: t.inkSoft,
        opacity: 1,
        fontSize: 16,
        backgroundColor: t.pageBg,
        padding: [2, 5],
        borderRadius: 3,
      },
    },
  ],
});
