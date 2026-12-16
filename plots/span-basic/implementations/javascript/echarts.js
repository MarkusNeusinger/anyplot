// anyplot.ai
// span-basic: Basic Span Plot (Highlighted Region)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Constants: the hourly server response latency (ms) over one day, with a traffic-spike incident
const LATENCY_MS = [
  95, 88, 102, 91, 85, 79, 83, 110, 135, 128, 118, 125, 132, 140, 310, 340, 295,
  150, 128, 115, 105, 98, 92, 87,
];

// Direction value that marks a span along the y-axis (any other value spans the x-axis)
const HORIZONTAL = "horizontal";

// Columns: set these to your data's column names
const START = "Start"; // role: start
const END = "End"; // role: end
const DIRECTION = "Direction"; // role: direction
const LABEL = "Label"; // optional text shown inside the span

// Data: replace this block with your own records, one row per span region
const data = [
  { [START]: 0, [END]: 200, [DIRECTION]: "horizontal", [LABEL]: "SLA target (≤200ms)" },
  { [START]: 13.5, [END]: 16.5, [DIRECTION]: "vertical", [LABEL]: "Traffic spike incident" },
];

// Plot: reads only data and the constants above
const readings = LATENCY_MS.map((ms, hour) => [hour, ms]);
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "span-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 110, right: 60, top: 110, bottom: 80 },
  xAxis: {
    type: "value",
    name: "Time of Day",
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: LATENCY_MS.length - 1,
    interval: 3,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => `${String(Math.round(v)).padStart(2, "0")}:00`,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Response Latency (ms)",
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: Math.ceil((Math.max(...LATENCY_MS) * 1.17) / 100) * 100,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      data: readings,
      symbol: "circle",
      symbolSize: 9,
      itemStyle: { color: t.palette[0] },
      lineStyle: { color: t.palette[0], width: 3 },
      markArea: {
        silent: true,
        label: { show: true, formatter: "{b}", color: t.inkSoft, fontSize: 15 },
        data: data.map((d) => {
          const horizontal = d[DIRECTION] === HORIZONTAL;
          const axis = horizontal ? "yAxis" : "xAxis";
          return [
            {
              name: d[LABEL],
              [axis]: d[START],
              label: { position: horizontal ? "insideTopLeft" : "insideTop" },
              itemStyle: horizontal
                ? { color: t.palette[0], opacity: 0.2 }
                : { color: t.amber, opacity: 0.28 },
            },
            { [axis]: d[END] },
          ];
        }),
      },
    },
  ],
});
