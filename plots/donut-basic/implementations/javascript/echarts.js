// anyplot.ai
// donut-basic: Basic Donut Chart
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category
const SHARE = "Share of budget (%)"; // role: value

// Data: technology company annual budget allocation, one object per row
const data = [
  { [DEPARTMENT]: "R&D", [SHARE]: 34 },
  { [DEPARTMENT]: "Marketing", [SHARE]: 22 },
  { [DEPARTMENT]: "Operations", [SHARE]: 18 },
  { [DEPARTMENT]: "HR & Admin", [SHARE]: 12 },
  { [DEPARTMENT]: "Infrastructure", [SHARE]: 9 },
  { [DEPARTMENT]: "Legal & Finance", [SHARE]: 5 },
];

// Plot: reads only data and the constants above
const segments = data.map((d) => ({ name: d[DEPARTMENT], value: d[SHARE] }));

const cx = size.width * 0.50;
const cy = size.height * 0.46;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "donut-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22 },
  },

  legend: {
    orient: "horizontal",
    bottom: "4%",
    left: "center",
    itemWidth: 14,
    itemHeight: 14,
    itemGap: 20,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },

  graphic: [
    {
      type: "text",
      style: {
        text: "Budget",
        x: cx,
        y: cy - 22,
        textAlign: "center",
        fill: t.ink,
        fontSize: 26,
        fontWeight: "bold",
      },
    },
    {
      type: "text",
      style: {
        text: "Allocation",
        x: cx,
        y: cy + 12,
        textAlign: "center",
        fill: t.inkSoft,
        fontSize: 18,
      },
    },
  ],

  series: [
    {
      type: "pie",
      radius: ["38%", "65%"],
      center: ["50%", "46%"],
      avoidLabelOverlap: true,
      data: segments,
      label: {
        show: true,
        position: "outside",
        formatter: "{d}%",
        color: t.ink,
        fontSize: 16,
        fontWeight: "bold",
      },
      labelLine: {
        lineStyle: { color: t.inkSoft, width: 1.5 },
        length: 15,
        length2: 25,
      },
      itemStyle: {
        borderWidth: 3,
        borderColor: t.pageBg,
        borderRadius: 3,
      },
      emphasis: { disabled: true },
    },
  ],
});
