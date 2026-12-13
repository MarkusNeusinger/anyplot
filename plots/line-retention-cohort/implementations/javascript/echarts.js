// anyplot.ai
// line-retention-cohort: User Retention Curve by Cohort
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COHORT = "Cohort"; // role: cohort
const COHORT_SIZE = "Cohort size"; // role: cohort_size
const WEEK = "Week since signup"; // role: time_period
const RETENTION = "Retention (%)"; // role: retention_rate

// Data: monthly sign-up cohorts tracked weekly for 12 weeks (improving retention over time)
const profiles = [
  { label: "Jan 2025", size: 1245, decay: 0.28, floor: 12 },
  { label: "Feb 2025", size: 1389, decay: 0.24, floor: 15 },
  { label: "Mar 2025", size: 1502, decay: 0.21, floor: 18 },
  { label: "Apr 2025", size: 1678, decay: 0.18, floor: 22 },
  { label: "May 2025", size: 1834, decay: 0.15, floor: 26 },
];
const data = profiles.flatMap((p) =>
  Array.from({ length: 13 }, (_, week) => ({
    [COHORT]: p.label,
    [COHORT_SIZE]: p.size,
    [WEEK]: week,
    [RETENTION]: Math.round((p.floor + (100 - p.floor) * Math.exp(-p.decay * week)) * 10) / 10,
  })),
);

// Plot: reads only data and the constants above
const cohorts = [...new Set(data.map((d) => d[COHORT]))];
const weeks = [...new Set(data.map((d) => d[WEEK]))];
const BENCHMARK = 20; // retention threshold the reference line marks

// Older cohorts: thinner + less opaque; newer cohorts: thicker + more prominent
const series = cohorts.map((cohort, i) => {
  const rows = data.filter((d) => d[COHORT] === cohort);
  const lineWidth = 2 + i * 0.5;
  const opacity = Math.min(0.55 + i * 0.12, 1);
  const obj = {
    name: cohort + " (n=" + rows[0][COHORT_SIZE].toLocaleString("en-US") + ")",
    type: "line",
    data: weeks.map((w) => rows.find((d) => d[WEEK] === w)?.[RETENTION] ?? null),
    lineStyle: { color: t.palette[i], width: lineWidth, opacity: opacity },
    itemStyle: { color: t.palette[i] },
    symbol: "circle",
    symbolSize: 5 + i,
    smooth: 0.3,
    endLabel: {
      show: true,
      formatter: () => cohort,
      color: t.palette[i],
      fontSize: 13,
      fontWeight: "bold",
      distance: 8,
      // lift a label that would sit on the benchmark line
      offset: [0, Math.abs(rows[rows.length - 1][RETENTION] - BENCHMARK) < 3 ? -14 : 0],
    },
    emphasis: {
      focus: "series",
      lineStyle: { width: lineWidth + 2, opacity: 1 },
    },
  };
  // Attach the benchmark reference line to the newest cohort only
  if (i === cohorts.length - 1) {
    obj.markLine = {
      silent: true,
      symbol: "none",
      data: [{ yAxis: BENCHMARK }],
      lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5 },
      label: {
        position: "insideStartTop",
        formatter: BENCHMARK + "% benchmark",
        color: t.inkSoft,
        fontSize: 14,
      },
    };
  }
  return obj;
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-retention-cohort · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },
  legend: {
    bottom: 22,
    orient: "horizontal",
    textStyle: { color: t.inkSoft, fontSize: 14 },
    icon: "circle",
    itemWidth: 12,
    itemHeight: 12,
    itemGap: 28,
  },
  tooltip: {
    trigger: "axis",
    formatter: (params) =>
      "<b>Week " + params[0].axisValue + "</b><br/>" +
      params.map((p) => p.marker + " " + p.seriesName + ": <b>" + p.value + "%</b>").join("<br/>"),
  },
  grid: {
    left: 90,
    right: 130,
    top: 88,
    bottom: 110,
  },
  xAxis: {
    type: "category",
    name: WEEK,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    data: weeks.map(String),
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: RETENTION,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    min: 0,
    max: 100,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      formatter: "{value}%",
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid, width: 1 } },
  },
  series: series,
});
