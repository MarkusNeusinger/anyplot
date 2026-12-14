// anyplot.ai
// histogram-epidemic: Epidemic Curve (Epi Curve)
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ONSET_DATE = "Onset Date"; // role: onset_date
const CASE_COUNT = "New Cases"; // role: case_count
const CASE_TYPE = "Case type"; // role: case_type
const EVENT = "Event"; // role: events

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
const DAY_MS = 24 * 3600 * 1000;
const outbreakStart = Date.UTC(2024, 0, 1);
const numDays = 90;
const gaussian = (x, mu, sigma, amplitude) => amplitude * Math.exp(-((x - mu) ** 2) / (2 * sigma * sigma));

// Two overlapping gaussian bumps: a sharp point-source wave, followed by a
// broader propagated wave once mitigation measures loosen.
const rows = [];
for (let day = 0; day < numDays; day++) {
  const total = Math.max(0, Math.round(gaussian(day, 16, 5.5, 46) + gaussian(day, 54, 11, 30) + (rand() - 0.5) * 6));
  const confirmed = Math.round(total * 0.55);
  const probable = Math.round(total * 0.3);
  const iso = new Date(outbreakStart + day * DAY_MS).toISOString();
  // an intervention is named on the first row of its day; every other row has null
  const event = { 21: "Lockdown Start", 58: "Vaccination Campaign" }[day] ?? null;
  rows.push({ [ONSET_DATE]: iso, [CASE_TYPE]: "Confirmed", [CASE_COUNT]: confirmed, [EVENT]: event });
  rows.push({ [ONSET_DATE]: iso, [CASE_TYPE]: "Probable", [CASE_COUNT]: probable, [EVENT]: null });
  rows.push({
    [ONSET_DATE]: iso,
    [CASE_TYPE]: "Suspect",
    [CASE_COUNT]: Math.max(0, total - confirmed - probable),
    [EVENT]: null,
  });
}
const data = rows;

// Plot: reads only data and the constants above
const toMs = (iso) => new Date(iso).getTime();
const classes = [...new Set(data.map((d) => d[CASE_TYPE]))];
const days = [...new Set(data.map((d) => d[ONSET_DATE]))];
const dailyTotals = days.map((day) =>
  data.filter((d) => d[ONSET_DATE] === day).reduce((sum, d) => sum + d[CASE_COUNT], 0),
);
let running = 0;
const cumulativeData = days.map((day, i) => {
  running += dailyTotals[i];
  return [toMs(day), running];
});
const events = data.filter((d) => d[EVENT] != null && d[ONSET_DATE] != null);
const eventMs = events.map((e) => toMs(e[ONSET_DATE]));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "histogram-epidemic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Daily symptom-onset counts by case classification",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { format: "{value:%b %d}", style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: ONSET_DATE, style: { color: t.inkSoft, fontSize: "16px" } },
    plotBands:
      eventMs.length > 1
        ? [{ from: Math.min(...eventMs), to: Math.max(...eventMs), color: t.grid, zIndex: 0 }]
        : [],
    plotLines: events.map((e, i) => ({
      value: eventMs[i],
      color: t.amber,
      width: 2,
      dashStyle: "Dash",
      zIndex: 5,
      label: {
        text: e[EVENT],
        rotation: 0,
        y: 20 + 20 * i,
        x: 4,
        style: { color: t.ink, fontSize: "14px" },
      },
    })),
  },
  yAxis: [
    {
      title: { text: CASE_COUNT, style: { color: t.inkSoft, fontSize: "16px" } },
      gridLineColor: t.grid,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
    },
    {
      title: {
        text: "Cumulative Cases",
        style: { color: t.inkSoft, fontSize: "16px" },
      },
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineWidth: 0,
      opposite: true,
    },
  ],
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    shared: true,
    xDateFormat: "%b %d, %Y",
  },
  plotOptions: {
    series: { animation: false },
    column: {
      stacking: "normal",
      borderWidth: 0,
      groupPadding: 0.06,
      pointPadding: 0.02,
    },
  },
  series: [
    ...classes.map((cls, i) => ({
      name: cls,
      type: "column",
      color: t.palette[i],
      data: data.filter((d) => d[CASE_TYPE] === cls).map((d) => [toMs(d[ONSET_DATE]), d[CASE_COUNT]]),
    })),
    {
      name: "Cumulative Cases",
      type: "line",
      yAxis: 1,
      data: cumulativeData,
      color: t.ink,
      lineWidth: 2.5,
      marker: { enabled: false },
    },
  ],
});
