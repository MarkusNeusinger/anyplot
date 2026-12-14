// anyplot.ai
// line-annotated-events: Annotated Line Plot with Event Markers
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const USERS = "Daily Active Users"; // role: value
const EVENT = "Event"; // role: event_label
const EVENT_KIND = "Event kind"; // role: event_label

// Data: replace this block with your own records, one object per row
const data = (() => {
  const rows = [];
  // Tiny fixed-seed LCG — the browser has no seeded RNG.
  let lcgState = 42;
  const lcgRandom = () => {
    lcgState = (lcgState * 1103515245 + 12345) & 0x7fffffff;
    return lcgState / 0x7fffffff;
  };
  const dayMs = 24 * 60 * 60 * 1000;
  const startDate = Date.UTC(2024, 0, 1);
  // Milestones that shift the daily-active-users trajectory.
  const milestones = [
    { day: 18, label: "v2.0 Launch", stepGain: 55 },
    { day: 52, label: "Referral Program", stepGain: 35 },
    { day: 88, label: "Server Outage", stepGain: -70 },
    { day: 124, label: "Marketing Campaign", stepGain: 60 },
    { day: 158, label: "Holiday Surge", stepGain: 40 },
  ];
  let growthRate = 20;
  let level = 9800;
  for (let day = 0; day < 180; day++) {
    const milestone = milestones.find((m) => m.day === day);
    if (milestone) growthRate += milestone.stepGain > 0 ? 6 : -4;
    const weeklySeasonality = Math.sin((day / 7) * 2 * Math.PI) * 220;
    const noise = (lcgRandom() - 0.5) * 260;
    level += growthRate + (lcgRandom() - 0.5) * 8;
    if (milestone) level += milestone.stepGain;
    rows.push({
      [DATE]: new Date(startDate + day * dayMs).toISOString().slice(0, 10),
      [USERS]: Math.round(level + weeklySeasonality + noise),
      [EVENT]: milestone ? milestone.label : null,
      [EVENT_KIND]: milestone ? (milestone.stepGain < 0 ? "negative" : "positive") : null,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const series = data
  .filter((d) => d[DATE] != null)
  .map((d) => ({ ...d, ms: new Date(d[DATE]).getTime() }));
const events = series.filter((d) => d[EVENT] != null);

// Positive milestones stay brand-lavender; a negative event gets the Imprint
// semantic-red anchor so color reinforces the up/down story.
const eventColor = (d) => (d[EVENT_KIND] === "negative" ? t.palette[4] : t.palette[1]);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "spline",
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
    plotLines: events.map((d, i) => ({
      value: d.ms,
      color: eventColor(d),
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
    title: {
      text: USERS,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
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
    spline: { lineWidth: 3, marker: { enabled: false } },
  },
  series: [
    {
      name: USERS,
      data: series.map((d) => [d.ms, d[USERS]]),
      color: t.palette[0],
      zIndex: 1,
    },
    {
      type: "scatter",
      name: "Milestones",
      data: events.map((d) => ({ x: d.ms, y: d[USERS], color: eventColor(d) })),
      color: t.palette[1],
      marker: { radius: 7, symbol: "circle", lineWidth: 1.5, lineColor: t.pageBg },
      zIndex: 10,
    },
  ],
});
