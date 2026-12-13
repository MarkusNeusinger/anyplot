// anyplot.ai
// lollipop-basic: Basic Lollipop Chart
// Library: echarts 5.5.1 | JavaScript 22.23.0
// Quality: pending | Created: 2026-07-01

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PROFESSION = "Profession";  // role: category
const SALARY = "Avg. annual salary (USD thousands)";  // role: value

// Data: replace this block with your own records, one object per row (sorted by value, descending)
const data = [
  { [PROFESSION]: "Software Eng.", [SALARY]: 125 },
  { [PROFESSION]: "Data Scientist", [SALARY]: 118 },
  { [PROFESSION]: "Physician", [SALARY]: 115 },
  { [PROFESSION]: "Financial Analyst", [SALARY]: 95 },
  { [PROFESSION]: "UX Designer", [SALARY]: 88 },
  { [PROFESSION]: "Project Manager", [SALARY]: 85 },
  { [PROFESSION]: "Mechanical Eng.", [SALARY]: 82 },
  { [PROFESSION]: "Marketing Mgr.", [SALARY]: 75 },
  { [PROFESSION]: "Nurse", [SALARY]: 68 },
  { [PROFESSION]: "Teacher", [SALARY]: 58 },
];

// Plot: reads only data and the constants above
const professions = data.map((d) => d[PROFESSION]);
const salaries = data.map((d) => d[SALARY]);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "lollipop-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" }
  },
  grid: { left: 90, right: 60, top: 90, bottom: 120 },
  xAxis: {
    type: "category",
    data: professions,
    name: PROFESSION,
    nameLocation: "middle",
    nameGap: 85,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, rotate: 30, interval: 0 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false }
  },
  yAxis: {
    type: "value",
    name: SALARY,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } }
  },
  series: [
    {
      type: "bar",
      data: salaries,
      barWidth: 2,
      itemStyle: { color: t.palette[0] },
      z: 1
    },
    {
      type: "scatter",
      data: salaries,
      symbolSize: 16,
      itemStyle: { color: t.palette[0] },
      label: {
        show: true,
        position: "top",
        formatter: "{c}K",
        color: t.inkSoft,
        fontSize: 13
      },
      z: 2
    }
  ]
});
