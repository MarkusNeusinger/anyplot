// anyplot.ai
// burndown-sprint: Agile Sprint Burndown Chart
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-14
//# anyplot-orientation: landscape

const THEME = window.ANYPLOT_THEME || "light";
const t = window.ANYPLOT_TOKENS;

// Constants
const WEEKEND_DAYS = [0, 6]; // UTC weekday numbers of Sunday and Saturday

// Columns: set these to your data's column names
const DAY = "Sprint day"; // role: day
const REMAINING = "Remaining Story Points"; // role: remaining
const IDEAL = "Ideal Burndown"; // role: ideal
const SCOPE_CHANGE = "Scope change (story points)"; // role: scope_change

// Data: replace this block with your own records, one object per row.
// First row is the sprint start (40 points committed); +8 added end of Jun 5.
const data = [
  { [DAY]: "2025-06-01", [REMAINING]: 40, [IDEAL]: 40, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-02", [REMAINING]: 37, [IDEAL]: 36, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-03", [REMAINING]: 33, [IDEAL]: 32, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-04", [REMAINING]: 30, [IDEAL]: 28, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-05", [REMAINING]: 34, [IDEAL]: 24, [SCOPE_CHANGE]: 8 },
  { [DAY]: "2025-06-06", [REMAINING]: 30, [IDEAL]: 20, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-07", [REMAINING]: 30, [IDEAL]: 20, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-08", [REMAINING]: 30, [IDEAL]: 20, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-09", [REMAINING]: 24, [IDEAL]: 16, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-10", [REMAINING]: 18, [IDEAL]: 12, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-11", [REMAINING]: 10, [IDEAL]: 8, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-12", [REMAINING]: 5, [IDEAL]: 4, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-13", [REMAINING]: 0, [IDEAL]: 0, [SCOPE_CHANGE]: null },
];

// Plot: reads only data and the constants above
const categories = data.map((d, i) =>
  i === 0
    ? "Start"
    : new Date(d[DAY]).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" })
);

// Weekend bands: runs of Saturday/Sunday rows after the sprint-start row
const isWeekend = data.map((d, i) => i > 0 && WEEKEND_DAYS.includes(new Date(d[DAY]).getUTCDay()));
const weekendColor = THEME === "light" ? "rgba(26,26,23,0.06)" : "rgba(240,239,232,0.08)";
const plotBands = [];
isWeekend.forEach((weekend, i) => {
  if (!weekend) return;
  if (i > 0 && isWeekend[i - 1]) {
    plotBands[plotBands.length - 1].to = i + 0.5;
    return;
  }
  plotBands.push({
    from: i - 0.5,
    to: i + 0.5,
    color: weekendColor,
    label: {
      text: "Weekend",
      style: { color: t.inkSoft, fontSize: "12px" },
      align: "center",
      verticalAlign: "top",
      y: 15,
    },
  });
});

// Scope-change lines on the rows where the total scope shifts
const plotLines = data.flatMap((d, i) =>
  d[SCOPE_CHANGE] == null || d[SCOPE_CHANGE] === 0
    ? []
    : [
        {
          value: i,
          color: "#DDCC77",
          dashStyle: "ShortDash",
          width: 2,
          zIndex: 5,
          label: {
            text: `Scope ${d[SCOPE_CHANGE] > 0 ? "+" : ""}${d[SCOPE_CHANGE]} pts`,
            style: { color: "#DDCC77", fontSize: "12px", fontWeight: "600" },
            align: "left",
            rotation: 0,
            x: 5,
            y: 80,
          },
        },
      ]
);

Highcharts.chart("container", {
  palette: { colorScheme: THEME },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacingBottom: 20,
    spacingRight: 40,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "burndown-sprint · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 20,
  },
  xAxis: {
    categories,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, rotation: -30 },
    title: {
      text: DAY,
      style: { color: t.inkSoft, fontSize: "16px" },
      margin: 15,
    },
    plotBands,
    plotLines,
  },
  yAxis: {
    title: {
      text: REMAINING,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: 0,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    backgroundColor: "transparent",
    borderWidth: 0,
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false },
    },
  },
  series: [
    {
      name: "Actual Remaining",
      data: data.map((d) => d[REMAINING]),
      type: "line",
      step: "left",
      color: t.palette[0],
      lineWidth: 2.5,
      zIndex: 2,
    },
    {
      name: IDEAL,
      data: data.map((d) => d[IDEAL]),
      type: "line",
      color: t.inkSoft,
      dashStyle: "ShortDash",
      lineWidth: 2,
      zIndex: 1,
    },
  ],
});
