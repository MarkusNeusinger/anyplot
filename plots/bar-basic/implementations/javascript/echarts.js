// anyplot.ai
// bar-basic: Basic Bar Chart
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: category
const LOANS = "Loans (thousands)";  // role: value

// Data: monthly book loans at a city library (thousands)
const data = [
  { [MONTH]: "Jan", [LOANS]: 18.4 },
  { [MONTH]: "Feb", [LOANS]: 21.7 },
  { [MONTH]: "Mar", [LOANS]: 26.2 },
  { [MONTH]: "Apr", [LOANS]: 31.5 },
  { [MONTH]: "May", [LOANS]: 35.8 },
  { [MONTH]: "Jun", [LOANS]: 41.3 },
  { [MONTH]: "Jul", [LOANS]: 47.1 },
  { [MONTH]: "Aug", [LOANS]: 44.6 },
  { [MONTH]: "Sep", [LOANS]: 35.9 },
  { [MONTH]: "Oct", [LOANS]: 29.8 },
  { [MONTH]: "Nov", [LOANS]: 24.2 },
  { [MONTH]: "Dec", [LOANS]: 27.6 },
];

// Plot: reads only data and the constants above
// Highlight the seasonal peak; the other bars are the same green at lower alpha,
// set on the fill so the value labels keep full opacity
const values = data.map((d) => d[LOANS]);
const peakIdx = values.indexOf(Math.max(...values));
const fade = t.palette[0] + "8C";
const bars = values.map((v, i) => ({
  value: v,
  itemStyle: {
    color: i === peakIdx ? t.palette[0] : fade,
    borderRadius: [4, 4, 0, 0],
  },
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Books Borrowed per Month · bar-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 30, fontWeight: 500 },
  },
  grid: { left: 110, right: 60, top: 130, bottom: 100, containLabel: false },
  xAxis: {
    type: "category",
    data: data.map((d) => d[MONTH]),
    name: MONTH,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 24 },
    axisLabel: { color: t.inkSoft, fontSize: 20, margin: 16 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: LOANS,
    nameLocation: "middle",
    nameGap: 78,
    nameTextStyle: { color: t.ink, fontSize: 24 },
    axisLabel: { color: t.inkSoft, fontSize: 20, margin: 12 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid, width: 1 } },
  },
  series: [{
    type: "bar",
    data: bars,
    barWidth: "62%",
    label: {
      show: true,
      position: "top",
      color: t.inkSoft,
      fontSize: 18,
      formatter: (p) => p.value.toFixed(1),
    },
  }],
});

window.addEventListener("resize", () => chart.resize());
chart.on("finished", () => { window.__anyplotReady = true; });
