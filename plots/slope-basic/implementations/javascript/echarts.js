// anyplot.ai
// slope-basic: Basic Slope Chart (Slopegraph)
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Updated: 2026-07-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: entity
const START = "2024 (before)"; // role: value_start
const END = "2025 (after)"; // role: value_end

// Data: employee engagement score (0-100) by department, before vs after a
// company-wide feedback program
const data = [
  { [DEPARTMENT]: "Product", [START]: 82, [END]: 88 },
  { [DEPARTMENT]: "HR", [START]: 80, [END]: 83 },
  { [DEPARTMENT]: "Marketing", [START]: 75, [END]: 70 },
  { [DEPARTMENT]: "Finance", [START]: 77, [END]: 72 },
  { [DEPARTMENT]: "Design", [START]: 73, [END]: 77 },
  { [DEPARTMENT]: "Engineering", [START]: 72, [END]: 81 },
  { [DEPARTMENT]: "Sales", [START]: 68, [END]: 74 },
  { [DEPARTMENT]: "Operations", [START]: 70, [END]: 68 },
  { [DEPARTMENT]: "Support", [START]: 64, [END]: 79 },
  { [DEPARTMENT]: "Legal", [START]: 66, [END]: 65 },
];

// Plot: reads only data and the constants above
const INCREASE = t.palette[0]; // Imprint position 1: brand green, up
const DECREASE = t.palette[4]; // Imprint position 5: matte red, down

const values = data.flatMap((d) => [d[START], d[END]]).filter((v) => v != null);
const lo = Math.min(...values);
const hi = Math.max(...values);
const pad = (hi - lo) * 0.08;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Employee Engagement Score · slope-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 20, fontWeight: 500 },
  },
  graphic: {
    type: "text",
    left: "center",
    top: 68,
    style: {
      text: "{up|Green: score increased}   {down|Red: score decreased}",
      rich: {
        up: { fill: INCREASE, fontSize: 16, fontWeight: 600 },
        down: { fill: DECREASE, fontSize: 16, fontWeight: 600 },
      },
    },
  },
  grid: { left: 190, right: 190, top: 130, bottom: 90 },
  xAxis: {
    type: "category",
    data: [START, END],
    boundaryGap: false,
    axisLabel: { color: t.inkSoft, fontSize: 16 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: Math.floor(lo - pad),
    max: Math.ceil(hi + pad),
    show: false,
  },
  series: data.map((d) => {
    const color = d[END] >= d[START] ? INCREASE : DECREASE;
    return {
      name: d[DEPARTMENT],
      type: "line",
      symbol: "circle",
      symbolSize: 11,
      lineStyle: { width: 3, color },
      itemStyle: { color },
      emphasis: { focus: "series", lineStyle: { width: 5 } },
      blur: { lineStyle: { opacity: 0.15 }, label: { opacity: 0.25 } },
      data: [
        {
          value: d[START],
          label: {
            show: true,
            position: "left",
            distance: 16,
            formatter: () => `${d[DEPARTMENT]}  ${d[START]}`,
            color: t.ink,
            fontSize: 16,
          },
        },
        {
          value: d[END],
          label: {
            show: true,
            position: "right",
            distance: 16,
            formatter: () => `${d[END]}  ${d[DEPARTMENT]}`,
            color: t.ink,
            fontSize: 16,
          },
        },
      ],
    };
  }),
});
