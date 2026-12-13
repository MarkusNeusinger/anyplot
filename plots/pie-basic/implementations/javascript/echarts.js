// anyplot.ai
// pie-basic: Basic Pie Chart
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-02
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department";  // role: category
const SHARE = "Share of budget (%)";  // role: value

// Data: replace this block with your own records, one object per row
// (FY25 operating budget allocation by department, % of total)
const data = [
  { [DEPARTMENT]: "Engineering", [SHARE]: 42 },
  { [DEPARTMENT]: "Sales & Marketing", [SHARE]: 23 },
  { [DEPARTMENT]: "Operations", [SHARE]: 14 },
  { [DEPARTMENT]: "Customer Success", [SHARE]: 11 },
  { [DEPARTMENT]: "R&D", [SHARE]: 7 },
  { [DEPARTMENT]: "General & Admin", [SHARE]: 3 },
];

// Plot: reads only data and the constants above
// Pull out the largest slice for emphasis (per the spec).
const values = data.map((d) => d[SHARE]);
const largestIndex = values.indexOf(Math.max(...values));

// Per-slice overrides: tiny wedges (under 5% of the total) get outside labels
// with a leader line so the percentage doesn't get squeezed against the border.
const total = values.reduce((a, b) => a + b, 0);
const SMALL_SLICE_SHARE = 0.05;
const slices = data.map((d, i) => {
  const item = { name: d[DEPARTMENT], value: d[SHARE], selected: i === largestIndex };
  if (d[SHARE] / total < SMALL_SLICE_SHARE) {
    item.label = {
      position: "outside",
      color: t.inkSoft,
      fontSize: 22,
      fontWeight: 600,
      formatter: "{d}%",
    };
    item.labelLine = {
      show: true,
      length: 14,
      length2: 18,
      lineStyle: { color: t.inkSoft, width: 1.5 },
    };
  }
  return item;
});

// Init — fill the pre-sized #container; the harness handles size + DPR.
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "pie-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 32, fontWeight: 500 },
  },
  legend: {
    orient: "horizontal",
    bottom: 32,
    left: "center",
    icon: "roundRect",
    itemWidth: 26,
    itemHeight: 16,
    itemGap: 28,
    textStyle: { color: t.inkSoft, fontSize: 22 },
  },
  tooltip: {
    trigger: "item",
    formatter: "{b}: {d}%",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 18 },
  },
  series: [
    {
      name: SHARE,
      type: "pie",
      radius: ["0%", "60%"],
      center: ["50%", "52%"],
      startAngle: 90,
      selectedMode: "single",
      selectedOffset: 40,
      avoidLabelOverlap: true,
      data: slices,
      label: {
        position: "inside",
        color: "#FFFDF6",
        fontSize: 24,
        fontWeight: 600,
        formatter: "{d}%",
      },
      labelLine: { show: false },
      itemStyle: {
        borderColor: t.pageBg,
        borderWidth: 3,
      },
      emphasis: { disabled: true },
    },
  ],
});

// Signal render-complete to the harness so the screenshot is taken
// only after ECharts finishes drawing.
window.__anyplotReady = false;
chart.on("finished", () => { window.__anyplotReady = true; });
