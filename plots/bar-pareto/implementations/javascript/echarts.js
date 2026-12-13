// anyplot.ai
// bar-pareto: Pareto Chart with Cumulative Line
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Complaint category"; // role: category
const COUNT = "Count"; // role: count

// Data: customer complaint categories (replace with your own records)
const data = [
  { [CATEGORY]: "System Downtime", [COUNT]: 142 },
  { [CATEGORY]: "Slow Performance", [COUNT]: 98 },
  { [CATEGORY]: "Login Issues", [COUNT]: 76 },
  { [CATEGORY]: "Data Loss", [COUNT]: 54 },
  { [CATEGORY]: "UI Glitches", [COUNT]: 41 },
  { [CATEGORY]: "Payment Errors", [COUNT]: 28 },
  { [CATEGORY]: "Missing Features", [COUNT]: 19 },
  { [CATEGORY]: "Poor Support", [COUNT]: 13 },
];

// Plot: bars sorted descending, cumulative share derived from the records
const CUM_NAME = "Cumulative %";
const sorted = [...data].sort((a, b) => b[COUNT] - a[COUNT]);
const total = sorted.reduce((sum, d) => sum + d[COUNT], 0);
let running = 0;
const cumulativePct = sorted.map((d) => {
  running += d[COUNT];
  return parseFloat(((running / total) * 100).toFixed(1));
});

const categories = sorted.map((d) => d[CATEGORY]);
const counts = sorted.map((d) => d[COUNT]);

// Title font size scaled by length (67-char baseline at 22px)
const title =
  "Customer Complaints · bar-pareto · javascript · echarts · anyplot.ai";
const titleFontSize =
  title.length > 67 ? Math.round((22 * 67) / title.length) : 22;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: title,
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "500" },
  },

  legend: {
    data: [COUNT, CUM_NAME],
    top: 68,
    textStyle: { color: t.inkSoft, fontSize: 16 },
    icon: "roundRect",
  },

  grid: { left: 100, right: 110, top: 120, bottom: 100 },

  xAxis: {
    type: "category",
    data: categories,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      rotate: 18,
      margin: 14,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  yAxis: [
    {
      type: "value",
      name: COUNT,
      nameTextStyle: { color: t.inkSoft, fontSize: 14, padding: [0, 8, 0, 0] },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      type: "value",
      name: CUM_NAME,
      min: 0,
      max: 100,
      nameTextStyle: { color: t.inkSoft, fontSize: 14, padding: [0, 0, 0, 8] },
      axisLabel: {
        color: t.inkSoft,
        fontSize: 14,
        formatter: "{value}%",
      },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],

  series: [
    {
      name: COUNT,
      type: "bar",
      data: counts,
      yAxisIndex: 0,
      itemStyle: { color: t.palette[0] },
      barMaxWidth: 72,
    },
    {
      name: CUM_NAME,
      type: "line",
      data: cumulativePct,
      yAxisIndex: 1,
      symbol: "circle",
      symbolSize: 12,
      lineStyle: { color: t.palette[1], width: 3 },
      itemStyle: { color: t.palette[1] },
      // 80% Pareto threshold reference line (amber = warning/threshold semantic anchor)
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        lineStyle: { color: "#DDCC77", type: "dashed", width: 2 },
        data: [{ yAxis: 80 }],
        label: {
          show: true,
          formatter: "80% threshold",
          color: "#DDCC77",
          fontSize: 13,
          position: "insideEndTop",
        },
      },
    },
  ],
});
