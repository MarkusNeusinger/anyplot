// anyplot.ai
// timeline-basic: Event Timeline
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const EVENT = "Event";  // role: event
const CATEGORY = "Kind";  // role: category

// Data: replace this block with your own records, one object per row
const data = [
  { [DATE]: "2006-03-18", [EVENT]: "First Concert", [CATEGORY]: "Concert" },
  { [DATE]: "2007-05-12", [EVENT]: "Debut EP", [CATEGORY]: "Record" },
  { [DATE]: "2008-02-09", [EVENT]: "Drummer Joins", [CATEGORY]: "Line-up" },
  { [DATE]: "2009-10-03", [EVENT]: "Club Tour Sells Out", [CATEGORY]: "Concert" },
  { [DATE]: "2010-08-21", [EVENT]: "Second Album", [CATEGORY]: "Record" },
  { [DATE]: "2017-02-25", [EVENT]: "Reunion Show", [CATEGORY]: "Concert" },
  { [DATE]: "2018-10-05", [EVENT]: "Comeback Album", [CATEGORY]: "Record" },
  { [DATE]: "2019-07-13", [EVENT]: "New Bassist", [CATEGORY]: "Line-up" },
  { [DATE]: "2021-04-16", [EVENT]: "Live Album", [CATEGORY]: "Record" },
  { [DATE]: "2022-08-27", [EVENT]: "Festival Headliner", [CATEGORY]: "Concert" },
  { [DATE]: "2024-05-18", [EVENT]: "Farewell Tour Starts", [CATEGORY]: "Concert" },
];

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const DATE_LABEL = new Intl.DateTimeFormat("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
const FULL_DATE_LABEL = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const points = data
  .filter((d) => d[DATE] != null)
  .map((d, i) => ({
    timestamp: new Date(d[DATE]).getTime(),
    name: d[EVENT],
    category: d[CATEGORY],
    dateLabel: DATE_LABEL.format(new Date(d[DATE])),
    fullDate: FULL_DATE_LABEL.format(new Date(d[DATE])),
    side: i % 2 === 0 ? 1 : -1,
  }));

const dayMs = 24 * 60 * 60 * 1000;
const minTime = Math.min(...points.map((p) => p.timestamp)) - 200 * dayMs;
const maxTime = Math.max(...points.map((p) => p.timestamp)) + 200 * dayMs;

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
const titleText = "Career of The Tin Herons · timeline-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / titleText.length));
const TEXT_SIZE = 16; // the year labels and the printed dates share one size

const labelRich = {
  name: { color: t.ink, fontSize: 18, fontWeight: "bold", lineHeight: 26 },
  date: { color: t.ink, fontSize: TEXT_SIZE, lineHeight: 22 },
};

// Each kind is one scatter series; its markers, labels and connectors (markLine)
// live in that series, so one legend click hides all three together.
const categorySeries = categories.map((cat, i) => {
  const own = points.filter((p) => p.category === cat);
  return {
    name: cat,
    type: "scatter",
    data: own.map((p) => ({
      value: [p.timestamp, p.side],
      name: p.name,
      dateLabel: p.fullDate,
      label: {
        show: true,
        position: p.side > 0 ? "top" : "bottom",
        distance: 12,
        formatter: `{name|${p.name}}\n{date|${p.dateLabel}}`,
        rich: labelRich,
        align: "center",
        opacity: 1,
      },
    })),
    symbolSize: 20,
    itemStyle: { color: t.palette[i], opacity: 1 },
    markLine: {
      z: 2,
      silent: true,
      symbol: "none",
      animation: false,
      label: { show: false },
      lineStyle: { color: t.inkSoft, width: 1.5, type: "solid", opacity: 1 },
      data: own.map((p) => [{ coord: [p.timestamp, 0] }, { coord: [p.timestamp, p.side] }]),
    },
    z: 3,
  };
});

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
    icon: "circle",
    itemStyle: { opacity: 1 },
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) =>
      params.data && params.data.name
        ? `<b>${params.data.name}</b><br/>${params.seriesName} &middot; ${params.data.dateLabel}`
        : "",
  },
  grid: { left: 80, right: 80, top: 150, bottom: 90 },
  xAxis: {
    type: "time",
    min: minTime,
    max: maxTime,
    minInterval: 365 * dayMs,
    splitNumber: 20,
    axisLabel: { color: t.inkSoft, fontSize: TEXT_SIZE, formatter: "{yyyy}", margin: 16 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft, width: 2 } },
    axisTick: { show: true, length: 8, lineStyle: { color: t.inkSoft, width: 2 } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: -1.55,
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
    ...categorySeries,
  ],
});
