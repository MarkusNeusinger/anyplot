// anyplot.ai
// burndown-sprint: Agile Sprint Burndown Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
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
// First row is the sprint start (40 points committed); +8 added end of Jun 5 (25 → 31 after 2 burned).
const data = [
  { [DAY]: "2025-06-01", [REMAINING]: 40, [IDEAL]: 40, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-02", [REMAINING]: 34, [IDEAL]: 36.67, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-03", [REMAINING]: 28, [IDEAL]: 33.33, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-04", [REMAINING]: 25, [IDEAL]: 30, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-05", [REMAINING]: 31, [IDEAL]: 26.67, [SCOPE_CHANGE]: 8 },
  { [DAY]: "2025-06-06", [REMAINING]: 28, [IDEAL]: 23.33, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-07", [REMAINING]: 28, [IDEAL]: 20, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-08", [REMAINING]: 28, [IDEAL]: 16.67, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-09", [REMAINING]: 24, [IDEAL]: 13.33, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-10", [REMAINING]: 18, [IDEAL]: 10, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-11", [REMAINING]: 10, [IDEAL]: 6.67, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-06-12", [REMAINING]: 5, [IDEAL]: 3.33, [SCOPE_CHANGE]: null },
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
            style: { color: t.ink, fontSize: "14px", fontWeight: "600" },
            align: "left",
            rotation: 0,
            x: 5,
            y: 80,
          },
        },
      ]
);

// Ahead/behind: each step holds its value over one interval; split it where it crosses the ideal line
// (green while on or below the ideal, ochre while above)
const BEHIND_COLOR = t.palette[3];
const zones = data.slice(0, -1).flatMap((d, i) => {
  const v = d[REMAINING];
  const a = d[IDEAL];
  const b = data[i + 1][IDEAL];
  const colorOf = (gap) => (gap > 0 ? BEHIND_COLOR : t.palette[0]);
  const startGap = v - a !== 0 ? v - a : v - b;
  const crossing = (v - a) * (v - b) < 0 ? (v - a) / (b - a) : null;
  return crossing === null
    ? [{ value: i + 1, color: colorOf(startGap) }]
    : [
        { value: i + crossing, color: colorOf(startGap) },
        { value: i + 1, color: colorOf(-startGap) },
      ];
});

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
    margin: 12,
  },
  subtitle: {
    useHTML: true,
    text:
      `<span style="color:${t.palette[0]}">Green: on or ahead of the ideal line</span>` +
      ` &nbsp;·&nbsp; <span style="color:${BEHIND_COLOR}">Ochre: above the ideal line, behind schedule</span>`,
    style: { fontSize: "16px", fontWeight: "600" },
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
      zoneAxis: "x",
      zones,
      lineWidth: 3,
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
