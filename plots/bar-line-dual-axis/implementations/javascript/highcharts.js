// anyplot.ai
// bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const BAR_COLOR = t.palette[0];
const LINE_COLOR = t.palette[1];

// Columns: set these to your data's column names
const MONTH = "Month";  // role: period
const CHECK_INS = "Check-ins (thousand)";  // role: bar_value
const SESSION_LENGTH = "Average session length (min)";  // role: line_value

// Data: replace this block with your own records, one object per row
// A bouldering gym's 2025 season: monthly check-ins and the average time a visitor stays
const data = [
  { [MONTH]: "2025-01", [CHECK_INS]: 14.2, [SESSION_LENGTH]: 104 },
  { [MONTH]: "2025-02", [CHECK_INS]: 13.6, [SESSION_LENGTH]: 106 },
  { [MONTH]: "2025-03", [CHECK_INS]: 12.9, [SESSION_LENGTH]: 101 },
  { [MONTH]: "2025-04", [CHECK_INS]: 11.0, [SESSION_LENGTH]: 97 },
  { [MONTH]: "2025-05", [CHECK_INS]: 9.4, [SESSION_LENGTH]: 92 },
  { [MONTH]: "2025-06", [CHECK_INS]: 8.1, [SESSION_LENGTH]: 88 },
  { [MONTH]: "2025-07", [CHECK_INS]: 7.6, [SESSION_LENGTH]: 86 },
  { [MONTH]: "2025-08", [CHECK_INS]: 7.9, [SESSION_LENGTH]: 89 },
  { [MONTH]: "2025-09", [CHECK_INS]: 10.3, [SESSION_LENGTH]: 95 },
  { [MONTH]: "2025-10", [CHECK_INS]: 12.4, [SESSION_LENGTH]: 99 },
  { [MONTH]: "2025-11", [CHECK_INS]: 13.8, [SESSION_LENGTH]: 103 },
  { [MONTH]: "2025-12", [CHECK_INS]: 12.1, [SESSION_LENGTH]: 108 },
];

// Plot: reads only data and the constants above
const periods = data.map((d) => d[MONTH]);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    alignTicks: false,
    spacing: [24, 32, 20, 24],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-line-dual-axis · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: periods,
    title: { text: MONTH, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickLength: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: [
    {
      min: 0,
      title: { text: CHECK_INS, style: { color: BAR_COLOR, fontSize: "16px", fontWeight: "600" } },
      labels: { style: { color: BAR_COLOR, fontSize: "14px" } },
      gridLineColor: t.grid,
      gridLineWidth: 1,
      lineWidth: 2,
      lineColor: BAR_COLOR,
    },
    {
      opposite: true,
      title: { text: SESSION_LENGTH, style: { color: LINE_COLOR, fontSize: "16px", fontWeight: "600" } },
      labels: { style: { color: LINE_COLOR, fontSize: "14px" } },
      gridLineWidth: 0,
      lineWidth: 2,
      lineColor: LINE_COLOR,
    },
  ],
  legend: {
    align: "center",
    verticalAlign: "top",
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "500" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { shared: true },
  plotOptions: {
    series: { animation: false },
    column: { borderWidth: 0, borderRadius: 3, pointPadding: 0.08, groupPadding: 0.12 },
    line: { lineWidth: 3.5, marker: { enabled: true, radius: 7, lineWidth: 2, lineColor: t.pageBg } },
  },
  series: [
    {
      type: "column",
      name: CHECK_INS,
      yAxis: 0,
      color: BAR_COLOR,
      data: data.map((d) => d[CHECK_INS]),
    },
    {
      type: "line",
      name: SESSION_LENGTH,
      yAxis: 1,
      color: LINE_COLOR,
      data: data.map((d) => d[SESSION_LENGTH]),
    },
  ],
});
