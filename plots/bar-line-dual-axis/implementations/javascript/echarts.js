// anyplot.ai
// bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: period
const DETECTIONS = "Camera-trap detections (count)";  // role: bar_value
const NIGHT_TEMP = "Mean night temperature (°C)";  // role: line_value

// Data: replace this block with your own records, one object per row
const data = [
  { [MONTH]: "2025-01", [DETECTIONS]: 142, [NIGHT_TEMP]: -3.4 },
  { [MONTH]: "2025-02", [DETECTIONS]: 128, [NIGHT_TEMP]: -2.1 },
  { [MONTH]: "2025-03", [DETECTIONS]: 196, [NIGHT_TEMP]: 0.8 },
  { [MONTH]: "2025-04", [DETECTIONS]: 284, [NIGHT_TEMP]: 4.2 },
  { [MONTH]: "2025-05", [DETECTIONS]: 371, [NIGHT_TEMP]: 8.6 },
  { [MONTH]: "2025-06", [DETECTIONS]: 418, [NIGHT_TEMP]: 12.1 },
  { [MONTH]: "2025-07", [DETECTIONS]: 452, [NIGHT_TEMP]: 14.3 },
  { [MONTH]: "2025-08", [DETECTIONS]: 437, [NIGHT_TEMP]: 13.8 },
  { [MONTH]: "2025-09", [DETECTIONS]: 389, [NIGHT_TEMP]: 10.2 },
  { [MONTH]: "2025-10", [DETECTIONS]: 305, [NIGHT_TEMP]: 6.1 },
  { [MONTH]: "2025-11", [DETECTIONS]: 211, [NIGHT_TEMP]: 1.9 },
  { [MONTH]: "2025-12", [DETECTIONS]: 158, [NIGHT_TEMP]: -1.7 },
];

// Plot: reads only data and the constants above
const BAR_COLOR = t.palette[0];
const LINE_COLOR = t.palette[1];
const months = data.map((d) => d[MONTH]);
const axisChrome = {
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  axisLine: { show: true, lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "bar-line-dual-axis · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    top: 58,
    itemGap: 32,
    itemWidth: 28,
    itemHeight: 14,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  grid: { left: 100, right: 100, top: 110, bottom: 80 },
  xAxis: {
    type: "category",
    data: months,
    name: MONTH,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    ...axisChrome,
    splitLine: { show: false },
  },
  yAxis: [
    {
      type: "value",
      position: "left",
      name: DETECTIONS,
      nameLocation: "middle",
      nameGap: 62,
      nameTextStyle: { color: BAR_COLOR, fontSize: 16, fontWeight: 600 },
      ...axisChrome,
      axisLabel: { color: BAR_COLOR, fontSize: 14 },
      axisLine: { show: true, lineStyle: { color: BAR_COLOR, width: 2 } },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      type: "value",
      position: "right",
      scale: true,
      name: NIGHT_TEMP,
      nameLocation: "middle",
      nameGap: 56,
      nameRotate: -90,
      nameTextStyle: { color: LINE_COLOR, fontSize: 16, fontWeight: 600 },
      ...axisChrome,
      axisLabel: { color: LINE_COLOR, fontSize: 14 },
      axisLine: { show: true, lineStyle: { color: LINE_COLOR, width: 2 } },
      splitLine: { show: false },
    },
  ],
  series: [
    {
      type: "bar",
      name: DETECTIONS,
      yAxisIndex: 0,
      data: data.map((d) => d[DETECTIONS]),
      barWidth: "58%",
      itemStyle: { color: BAR_COLOR, borderRadius: [4, 4, 0, 0] },
    },
    {
      type: "line",
      name: NIGHT_TEMP,
      yAxisIndex: 1,
      data: data.map((d) => d[NIGHT_TEMP]),
      symbol: "circle",
      symbolSize: 13,
      lineStyle: { color: LINE_COLOR, width: 4 },
      itemStyle: { color: LINE_COLOR, borderColor: t.pageBg, borderWidth: 2 },
      z: 3,
    },
  ],
});
