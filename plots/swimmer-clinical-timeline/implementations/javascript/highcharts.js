// anyplot.ai
// swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;
// ANYPLOT_TOKENS has no "muted" anchor — derive it the same way the style
// guide's INK_MUTED reference snippet does (tertiary text / disabled tone).
const inkMuted = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

// --- Custom markers (core Highcharts has no star/arrow symbol) -------------
Highcharts.SVGRenderer.prototype.symbols.star = function (x, y, w, h) {
  const cx = x + w / 2;
  const cy = y + h / 2;
  const outerR = w / 2;
  const innerR = outerR * 0.45;
  const path = [];
  for (let i = 0; i < 10; i += 1) {
    const r = i % 2 === 0 ? outerR : innerR;
    const angle = (Math.PI / 5) * i - Math.PI / 2;
    const px = cx + r * Math.cos(angle);
    const py = cy + r * Math.sin(angle);
    path.push(i === 0 ? ["M", px, py] : ["L", px, py]);
  }
  path.push(["Z"]);
  return path;
};

Highcharts.SVGRenderer.prototype.symbols.arrow = function (x, y, w, h) {
  const midY = y + h / 2;
  return [
    ["M", x, midY - h * 0.28],
    ["L", x + w * 0.55, midY - h * 0.28],
    ["L", x + w * 0.55, y],
    ["L", x + w, midY],
    ["L", x + w * 0.55, y + h],
    ["L", x + w * 0.55, midY + h * 0.28],
    ["L", x, midY + h * 0.28],
    ["Z"],
  ];
};

// Constants: how each event type of the study is drawn, in legend order
const EVENT_STYLES = {
  partial_response: { name: "Partial response", color: t.amber, symbol: "triangle", radius: 7 },
  complete_response: { name: "Complete response", color: t.palette[0], symbol: "star", radius: 8 },
  progressive_disease: { name: "Progressive disease", color: t.palette[4], symbol: "diamond", radius: 7 },
  adverse_event: { name: "Adverse event", color: inkMuted, symbol: "square", radius: 6 },
  ongoing: { name: "Ongoing (censored)", color: t.ink, symbol: "arrow", radius: 9 },
};

// Columns: set these to your data's column names
const PATIENT = "Patient ID"; // role: patient_id
const DURATION = "Time on Study (weeks)"; // role: duration
const EVENT_TIME = "Event time (weeks)"; // role: event_time
const EVENT_TYPE = "Event type"; // role: event_type
const GROUP = "Treatment arm"; // role: group

// Data: replace this block with your own records, one object per event
// (a patient without events has one row with null event fields)
const rows = [];
let seed = 42;
const nextRandom = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
for (let i = 0; i < 25; i += 1) {
  const arm = nextRandom() < 0.52 ? "Arm A" : "Arm B";
  const weeks = Math.round(6 + nextRandom() * 52);
  const ongoing = nextRandom() < 0.28;
  const id = `PT-${String(i + 1).padStart(3, "0")}`;
  const events = [];

  if (nextRandom() < 0.7) {
    events.push({ time: Math.round(weeks * (0.15 + nextRandom() * 0.2)), type: "partial_response" });
  }
  const outcomeRoll = nextRandom();
  if (!ongoing && outcomeRoll < 0.35) {
    const time = Math.round(weeks * (0.55 + nextRandom() * 0.35));
    events.push({ time: Math.min(time, weeks), type: "complete_response" });
  } else if (!ongoing && outcomeRoll < 0.65) {
    events.push({ time: weeks, type: "progressive_disease" });
  }
  if (nextRandom() < 0.3) {
    events.push({ time: Math.round(weeks * (0.1 + nextRandom() * 0.7)), type: "adverse_event" });
  }
  if (ongoing) events.push({ time: weeks, type: "ongoing" });

  if (events.length === 0) events.push({ time: null, type: null });
  events.forEach((e) => {
    rows.push({ [PATIENT]: id, [DURATION]: weeks, [EVENT_TIME]: e.time, [EVENT_TYPE]: e.type, [GROUP]: arm });
  });
}

const data = rows;

// Plot: reads only data and the constants above
// One row per patient, sorted so the longest-running patient lands at the
// bottom of the inverted axis.
const patients = [...new Map(data.map((d) => [d[PATIENT], d])).values()].sort((a, b) => a[DURATION] - b[DURATION]);
const patientIndex = new Map(patients.map((p, i) => [p[PATIENT], i]));
const categories = patients.map((p) => p[PATIENT]);
const arms = [...new Set(patients.map((p) => p[GROUP]))].sort();

// Cohort median duration: a data-derived focal point for the cohort
const medianDuration = patients[Math.floor(patients.length / 2)][DURATION];

// Subtle zebra banding across the patient rows aids scanning without
// competing with the data (kept within the grid-opacity range).
const rowBandColor = t.theme === "dark" ? "rgba(255,255,255,0.035)" : "rgba(0,0,0,0.035)";
const rowBands = categories
  .map((_, i) => i)
  .filter((i) => i % 2 === 1)
  .map((i) => ({ from: i - 0.5, to: i + 0.5, color: rowBandColor }));

const armSeries = arms.map((arm, i) => ({
  type: "column",
  name: arm,
  data: patients.filter((p) => p[GROUP] === arm).map((p) => ({ x: patientIndex.get(p[PATIENT]), y: p[DURATION] })),
  color: t.palette[i],
}));

const eventSeries = Object.entries(EVENT_STYLES)
  .map(([type, style]) => ({
    type: "scatter",
    name: style.name,
    data: data
      .filter((d) => d[EVENT_TYPE] === type)
      .map((d) => ({ x: patientIndex.get(d[PATIENT]), y: d[EVENT_TIME] })),
    color: style.color,
    marker: { symbol: style.symbol, radius: style.radius },
  }))
  .filter((s) => s.data.length > 0);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    inverted: true,
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "swimmer-clinical-timeline · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "23px", fontWeight: "700", letterSpacing: "-0.2px" },
  },
  subtitle: {
    text: `Phase II oncology trial · ${patients.length} patients · ${arms.length} treatment arms`,
    style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", letterSpacing: "0.3px" },
  },
  xAxis: {
    categories,
    plotBands: rowBands,
    title: { text: PATIENT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "12px", fontWeight: "500" } },
  },
  yAxis: {
    title: { text: DURATION, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: 0,
    plotLines: [
      {
        value: medianDuration,
        color: t.inkSoft,
        width: 1.5,
        dashStyle: "Dash",
        zIndex: 5,
        label: {
          text: `Cohort median: ${medianDuration} wk`,
          rotation: 0,
          align: "left",
          verticalAlign: "top",
          x: 6,
          y: 16,
          style: { color: t.inkSoft, fontSize: "12px", fontStyle: "italic" },
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "13px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: { borderWidth: 0, pointWidth: 12, pointPadding: 0.15, groupPadding: 0.05 },
    scatter: { marker: { lineColor: t.pageBg, lineWidth: 1.5 } },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    headerFormat: "<b>{point.key}</b><br/>",
    pointFormat: "{series.name}: {point.y} wk",
  },
  series: [...armSeries, ...eventSeries],
});
