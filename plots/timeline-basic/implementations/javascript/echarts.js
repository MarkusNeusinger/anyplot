// anyplot.ai
// timeline-basic: Event Timeline
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const EVENT = "Event";  // role: event
const CATEGORY = "Phase";  // role: category

// Data: replace this block with your own records, one object per row
const data = [
  { [DATE]: "2025-01-15", [EVENT]: "Market Research Complete", [CATEGORY]: "Planning" },
  { [DATE]: "2025-02-20", [EVENT]: "Requirements Finalized", [CATEGORY]: "Planning" },
  { [DATE]: "2025-03-24", [EVENT]: "Design Sprint Wraps", [CATEGORY]: "Planning" },
  { [DATE]: "2025-04-28", [EVENT]: "Core API Built", [CATEGORY]: "Development" },
  { [DATE]: "2025-06-09", [EVENT]: "Beta Feature Freeze", [CATEGORY]: "Development" },
  { [DATE]: "2025-07-14", [EVENT]: "Internal Alpha Test", [CATEGORY]: "Testing" },
  { [DATE]: "2025-08-25", [EVENT]: "Public Beta Launch", [CATEGORY]: "Testing" },
  { [DATE]: "2025-09-29", [EVENT]: "Security Audit Passed", [CATEGORY]: "Testing" },
  { [DATE]: "2025-11-03", [EVENT]: "Marketing Campaign Starts", [CATEGORY]: "Launch" },
  { [DATE]: "2025-12-10", [EVENT]: "General Availability", [CATEGORY]: "Launch" },
];

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const DATE_LABEL = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const points = data
  .filter((d) => d[DATE] != null)
  .map((d, i) => ({
    timestamp: new Date(d[DATE]).getTime(),
    name: d[EVENT],
    category: d[CATEGORY],
    dateLabel: DATE_LABEL.format(new Date(d[DATE])),
    side: i % 2 === 0 ? 1 : -1,
  }));

const dayMs = 24 * 60 * 60 * 1000;
const minTime = Math.min(...points.map((p) => p.timestamp)) - 25 * dayMs;
const maxTime = Math.max(...points.map((p) => p.timestamp)) + 25 * dayMs;

// Vertical stems from the baseline (y=0) to each event marker, broken between
// events via a null-y point so ECharts starts a fresh segment per stem.
const stemData = [];
points.forEach((p) => {
  stemData.push([p.timestamp, 0]);
  stemData.push([p.timestamp, p.side]);
  stemData.push([p.timestamp, null]);
});

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
const titleText = "Product Launch Roadmap · timeline-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / titleText.length));

const labelRich = {
  name: { color: t.ink, fontSize: 14, fontWeight: "bold", lineHeight: 20 },
  date: { color: t.inkSoft, fontSize: 12, lineHeight: 16 },
};

const categorySeries = categories.map((cat, i) => ({
  name: cat,
  type: "scatter",
  data: points
    .filter((p) => p.category === cat)
    .map((p) => ({
      value: [p.timestamp, p.side],
      name: p.name,
      dateLabel: p.dateLabel,
      label: {
        show: true,
        position: p.side > 0 ? "top" : "bottom",
        distance: 14,
        formatter: `{name|${p.name}}\n{date|${p.dateLabel}}`,
        rich: labelRich,
        align: "center",
      },
    })),
  symbolSize: 18,
  itemStyle: { color: t.palette[i], borderColor: t.pageBg, borderWidth: 2 },
  z: 3,
}));

chart.setOption({
  animation: false,
  useUTC: true,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    top: 40,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    data: categories,
    top: 100,
    left: "center",
    itemGap: 32,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) =>
      `<b>${params.data.name}</b><br/>${params.seriesName} &middot; ${params.data.dateLabel}`,
  },
  grid: { left: 80, right: 80, top: 190, bottom: 190 },
  xAxis: {
    type: "time",
    min: minTime,
    max: maxTime,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{MMM} {yyyy}" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: -1.6,
    max: 1.6,
    show: false,
  },
  series: [
    {
      name: "baseline",
      type: "line",
      data: [
        [minTime, 0],
        [maxTime, 0],
      ],
      showSymbol: false,
      silent: true,
      lineStyle: { color: t.inkSoft, width: 2 },
      z: 1,
    },
    {
      name: "stems",
      type: "line",
      data: stemData,
      showSymbol: false,
      silent: true,
      connectNulls: false,
      lineStyle: { color: t.inkSoft, width: 1.5 },
      z: 2,
    },
    ...categorySeries,
  ],
});
