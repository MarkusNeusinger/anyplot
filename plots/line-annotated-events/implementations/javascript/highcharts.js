// anyplot.ai
// line-annotated-events: Annotated Line Plot with Event Markers
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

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

// Value axis: nice ticks that stop at the highest value, so the label rows above stay free of gridlines.
const values = rows.map((d) => d[USERS]);
const [dataMin, dataMax] = [Math.min(...values), Math.max(...values)];
const rawStep = (dataMax - dataMin) / 6;
const pow = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 2.5, 5, 10].map((m) => m * pow).find((s) => s >= rawStep);
const ticks = [];
for (let v = Math.floor(dataMin / step) * step; v <= dataMax; v += step) ticks.push(v);

// Event names sit in rows above the highest value. Each name goes right beside its own line
// (left of it near the right edge), in the first row where no other name overlaps it and no
// other event line, which reaches up to its own name's row, crosses it.
const FONT = 14;
const ROW_PX = 24;
const plotW = window.ANYPLOT_SIZE.width - 120;
const plotH = window.ANYPLOT_SIZE.height - 200;
const [xMin, xMax] = [toX(rows[0]), toX(rows[rows.length - 1])];
const px = (x) => ((x - xMin) / (xMax - xMin)) * plotW;
const maxRows = Math.floor(plotH / 2 / ROW_PX);
const placed = [];
eventRows
  .map((d) => ({ d, x: px(toX(d)), w: d[EVENT].length * FONT * 0.62 + 16 }))
  .forEach((e) => {
    const spans = [
      { side: "right", from: e.x, to: e.x + e.w },
      { side: "left", from: e.x - e.w, to: e.x },
    ].filter((s) => s.from >= 0 && s.to <= plotW);
    const clash = (s, row, o) =>
      (o.x > s.from - 6 && o.x < s.to + 6 && o.row <= row) ||
      (e.x > o.from - 6 && e.x < o.to + 6 && row <= o.row) ||
      (row === o.row && s.from < o.to + 6 && s.to > o.from - 6);
    for (let row = 0; e.row === undefined && row < maxRows; row++) {
      const span = spans.find((s) => !placed.some((o) => clash(s, row, o)));
      if (span) Object.assign(e, { row, ...span });
    }
    if (e.row === undefined) Object.assign(e, { row: maxRows - 1, ...spans[0] });
    placed.push(e);
  });
const bandPx = (Math.max(...placed.map((e) => e.row)) + 1) * ROW_PX + 14;
const yMin = ticks[0];
const yMax = yMin + (dataMax - yMin) / (1 - bandPx / plotH);
const rowY = (row) => yMax - ((row + 0.5) * ROW_PX * (yMax - yMin)) / plotH;
const dateInWords = (x) => Highcharts.dateFormat("%b %e, %Y", x);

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
    min: xMin,
    max: xMax,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    title: { text: USERS, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { format: "{value:,.0f}", style: { color: t.inkSoft, fontSize: "14px" } },
    tickPositions: ticks,
    min: yMin,
    max: yMax,
    startOnTick: false,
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
      zIndex: 2,
    },
    // Dashed event lines: each rises from the axis to its own name's row only.
    ...eventTypes.map((type) => ({
      type: "line",
      name: `${type} lines`,
      showInLegend: false,
      enableMouseTracking: false,
      lineWidth: 1.5,
      dashStyle: "Dash",
      color: typeColor(type),
      zIndex: 1,
      data: placed
        .filter((e) => e.d[EVENT_TYPE] === type)
        .flatMap((e) => [[toX(e.d), yMin], [toX(e.d), rowY(e.row)], null]),
    })),
    // Event names: full ink, as large as the tick labels, beside the top of their own line.
    {
      type: "scatter",
      name: EVENT,
      showInLegend: false,
      enableMouseTracking: false,
      marker: { enabled: false },
      zIndex: 3,
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        verticalAlign: "middle",
        y: 0,
        style: { color: t.ink, fontSize: `${FONT}px`, fontWeight: "normal", textOutline: "none" },
      },
      data: placed.map((e) => ({
        x: toX(e.d),
        y: rowY(e.row),
        name: e.d[EVENT],
        dataLabels: { format: "{point.name}", align: e.side === "right" ? "left" : "right", x: e.side === "right" ? 8 : -8 },
      })),
    },
    ...eventTypes.map((type) => ({
      type: "scatter",
      name: type,
      data: eventRows
        .filter((d) => d[EVENT_TYPE] === type)
        .map((d) => ({ x: toX(d), y: d[USERS], name: d[EVENT] })),
      color: typeColor(type),
      marker: { radius: 7, symbol: "circle", lineWidth: 1.5, lineColor: t.pageBg },
      tooltip: {
        headerFormat: "",
        pointFormatter() {
          return `<b>${this.name}</b><br/>${dateInWords(this.x)}<br/>${USERS}: ${Highcharts.numberFormat(this.y, 0, ".", ",")}`;
        },
      },
      zIndex: 10,
    })),
  ],
});
