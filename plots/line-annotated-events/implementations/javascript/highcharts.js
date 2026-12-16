// anyplot.ai
// line-annotated-events: Annotated Line Plot with Event Markers
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Tiny fixed-seed LCG — the browser has no seeded RNG.
let lcgState = 42;
function lcgRandom() {
  lcgState = (lcgState * 1103515245 + 12345) & 0x7fffffff;
  return lcgState / 0x7fffffff;
}

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const USERS = "Daily Active Users"; // role: value
const EVENT_DATE = "Event date"; // role: event_date
const EVENT = "Event"; // role: event_label
const EVENT_TYPE = "Event type"; // groups the events in the legend

// Data: replace this block with your own records, one object per day
const startDate = Date.UTC(2024, 0, 1);
const dayMs = 24 * 60 * 60 * 1000;
const milestones = {
  18: { label: "v2.0 Launch", type: "Milestone", stepGain: 55 },
  52: { label: "Referral Program", type: "Milestone", stepGain: 35 },
  88: { label: "Server Outage", type: "Incident", stepGain: -70 },
  124: { label: "Marketing Campaign", type: "Milestone", stepGain: 60 },
  158: { label: "Holiday Surge", type: "Milestone", stepGain: 40 },
};
let growthRate = 20;
let level = 9800;
const data = Array.from({ length: 180 }, (_, day) => {
  const milestone = milestones[day];
  if (milestone) growthRate += milestone.stepGain > 0 ? 6 : -4;
  const weeklySeasonality = Math.sin((day / 7) * 2 * Math.PI) * 220;
  const noise = (lcgRandom() - 0.5) * 260;
  level += growthRate + (lcgRandom() - 0.5) * 8;
  if (milestone) level += milestone.stepGain;
  const date = new Date(startDate + day * dayMs).toISOString().slice(0, 10);
  return {
    [DATE]: date,
    [USERS]: Math.round(level + weeklySeasonality + noise),
    [EVENT_DATE]: milestone ? date : null,
    [EVENT]: milestone ? milestone.label : null,
    [EVENT_TYPE]: milestone ? milestone.type : null,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null);
const eventRows = rows.filter((d) => d[EVENT_DATE] != null && d[EVENT] != null);
const eventTypes = [...new Set(eventRows.map((d) => d[EVENT_TYPE]))];
// First type keeps the brand lavender; the next type takes the Imprint red anchor.
const typeColors = [t.palette[1], t.palette[4], ...t.palette.slice(5)];
const typeColor = (type) => typeColors[eventTypes.indexOf(type) % typeColors.length];
const toX = (d) => new Date(d[DATE]).getTime();

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    spacingTop: 4,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-annotated-events · javascript · highcharts · anyplot.ai",
    margin: 10,
    style: { color: t.ink, fontSize: "27px", fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
    plotLines: eventRows.map((d, i) => ({
      value: new Date(d[EVENT_DATE]).getTime(),
      color: typeColor(d[EVENT_TYPE]),
      dashStyle: "Dash",
      width: 1.5,
      zIndex: 1,
      label: {
        text: d[EVENT],
        rotation: 0,
        align: "left",
        x: 6,
        y: i % 2 === 0 ? 22 : 42,
        style: { color: t.inkSoft, fontSize: "12px" },
      },
    })),
  },
  yAxis: {
    title: { text: USERS, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { format: "{value:,.0f}", style: { color: t.inkSoft, fontSize: "14px" } },
    maxPadding: 0.04,
    endOnTick: false,
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    line: { lineWidth: 3, marker: { enabled: false } },
  },
  series: [
    {
      name: USERS,
      data: rows.map((d) => [toX(d), d[USERS]]),
      color: t.palette[0],
      zIndex: 1,
    },
    ...eventTypes.map((type) => ({
      type: "scatter",
      name: type,
      data: eventRows
        .filter((d) => d[EVENT_TYPE] === type)
        .map((d) => ({ x: toX(d), y: d[USERS] })),
      color: typeColor(type),
      marker: { radius: 7, symbol: "circle", lineWidth: 1.5, lineColor: t.pageBg },
      zIndex: 10,
    })),
  ],
});
