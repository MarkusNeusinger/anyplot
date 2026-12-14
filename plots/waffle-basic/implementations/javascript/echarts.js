// anyplot.ai
// waffle-basic: Basic Waffle Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Category"; // role: category
const SHARE = "Share (%)"; // role: value

// Data: annual engineering-org budget allocation, in whole percentage points
// (sums to 100, so each of the 100 squares represents exactly 1%)
const data = [
  { [CATEGORY]: "Product Development", [SHARE]: 32 },
  { [CATEGORY]: "Marketing", [SHARE]: 24 },
  { [CATEGORY]: "Sales Operations", [SHARE]: 18 },
  { [CATEGORY]: "Customer Support", [SHARE]: 14 },
  { [CATEGORY]: "Research & Development", [SHARE]: 12 },
];

// Plot: reads only data and the constants above
// Fill a square grid top-to-bottom, left-to-right, one cell per percentage
// point, in category order.
const total = data.reduce((sum, d) => sum + (d[SHARE] ?? 0), 0);
const GRID = Math.ceil(Math.sqrt(total));
const PLOT_AREA = 1020; // px of the square grid area; margins below are (1200 - PLOT_AREA) / 2
const cellSize = (PLOT_AREA / GRID) * 0.8;
let cursor = 0;
const series = data.map((d, i) => {
  const points = [];
  for (let n = 0; n < (d[SHARE] ?? 0); n += 1) {
    points.push([cursor % GRID, GRID - 1 - Math.floor(cursor / GRID)]);
    cursor += 1;
  }
  return {
    name: `${d[CATEGORY]} — ${d[SHARE]}%`,
    type: "scatter",
    symbol: "rect",
    symbolSize: cellSize,
    data: points,
    itemStyle: {
      color: t.palette[i % t.palette.length],
      borderColor: t.pageBg,
      borderWidth: 3,
      opacity: 1,
    },
  };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "waffle-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    bottom: 16,
    left: "center",
    itemWidth: 16,
    itemHeight: 16,
    icon: "rect",
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemGap: 20,
  },
  grid: { top: 90, bottom: 90, left: 90, right: 90 },
  xAxis: { type: "value", min: -0.5, max: GRID - 0.5, interval: 1, show: false },
  yAxis: { type: "value", min: -0.5, max: GRID - 0.5, interval: 1, show: false },
  series,
});
