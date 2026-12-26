// anyplot.ai
// swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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

Highcharts.SVGRenderer.prototype.symbols.cross = function (x, y, w, h) {
  const k = 0.2;
  const cx = x + w / 2;
  const cy = y + h / 2;
  const d = (Math.min(w, h) * k) / 1.4142;
  return [
    ["M", x + d, y], ["L", cx, cy - d], ["L", x + w - d, y], ["L", x + w, y + d],
    ["L", cx + d, cy], ["L", x + w, y + h - d], ["L", x + w - d, y + h], ["L", cx, cy + d],
    ["L", x + d, y + h], ["L", x, y + h - d], ["L", cx - d, cy], ["L", x, y + d], ["Z"],
  ];
};

// Constants: how each event type of the study is drawn, in legend order
const EVENT_STYLES = {
  engraftment: { name: "Engraftment", color: t.palette[5], symbol: "star", radius: 9 },
  gvhd: { name: "Graft-versus-host disease", color: t.amber, symbol: "triangle", radius: 7 },
  relapse: { name: "Relapse", color: t.palette[4], symbol: "diamond", radius: 7 },
  death: { name: "Death", color: t.ink, symbol: "cross", radius: 8 },
  ongoing: { name: "Still followed at data cutoff", color: t.ink, symbol: "arrow", radius: 9 },
};

// Columns: set these to your data's column names
const PATIENT = "Patient ID"; // role: patient_id
const DURATION = "Time since transplant (weeks)"; // role: duration
const EVENT_TIME = "Event time (weeks)"; // role: event_time
const EVENT_TYPE = "Event type"; // role: event_type
const GROUP = "Donor type"; // role: group

// Data: replace this block with your own records, one object per event
// (a patient without events has one row with null event fields)
const rows = [];
const donorTypes = ["Matched sibling", "Matched unrelated", "Half-matched relative"];
let seed = 7;
const nextRandom = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const between = (lo, hi) => lo + Math.floor(nextRandom() * (hi - lo + 1));
const DEATHS = new Set([2, 5, 8, 11, 14, 19]);
for (let i = 0; i < 24; i += 1) {
  const donor = donorTypes[i % 3];
  const died = DEATHS.has(i);
  let weeks = died ? between(19, 45) : between(5, 51);
  if (i === 0) weeks = 5;
  if (i === 1) weeks = 51;
  const id = `PT-${String(i + 1).padStart(3, "0")}`;
  const events = [];
  // Every event lies at least two weeks after the one before it and two weeks before the bar's end
  const engraft = between(2, Math.min(4, weeks - 2));
  events.push({ time: engraft, type: "engraftment" });
  let last = engraft;
  if (weeks >= 9 && nextRandom() < 0.6) {
    const gvhd = between(Math.max(5, last + 2), Math.min(weeks - 2, 30));
    if (gvhd >= Math.max(5, last + 2)) {
      events.push({ time: gvhd, type: "gvhd" });
      last = gvhd;
    }
  }
  if (weeks >= 19 && (died || nextRandom() < 0.3)) {
    const lo = Math.max(15, last + 2);
    if (weeks - 2 >= lo) events.push({ time: between(lo, weeks - 2), type: "relapse" });
  }
  events.push({ time: weeks, type: died ? "death" : "ongoing" });
  events.forEach((e) => {
    rows.push({ [PATIENT]: id, [DURATION]: weeks, [EVENT_TIME]: e.time, [EVENT_TYPE]: e.type, [GROUP]: donor });
  });
}

const data = rows;

// Plot: reads only data and the constants above
// One row per patient, sorted so the longest-followed patient lands at the
// bottom of the inverted axis.
const patients = [...new Map(data.map((d) => [d[PATIENT], d])).values()].sort((a, b) => a[DURATION] - b[DURATION]);
const patientIndex = new Map(patients.map((p, i) => [p[PATIENT], i]));
const categories = patients.map((p) => p[PATIENT]);
const donors = [...new Set(data.map((d) => d[GROUP]))];

// Subtle zebra banding across the patient rows aids scanning without
// competing with the data (kept within the grid-opacity range).
const rowBandColor = t.theme === "dark" ? "rgba(255,255,255,0.035)" : "rgba(0,0,0,0.035)";
const rowBands = categories
  .map((_, i) => i)
  .filter((i) => i % 2 === 1)
  .map((i) => ({ from: i - 0.5, to: i + 0.5, color: rowBandColor }));

const donorSeries = donors.map((donor, i) => ({
  type: "column",
  name: donor,
  data: patients.filter((p) => p[GROUP] === donor).map((p) => ({ x: patientIndex.get(p[PATIENT]), y: p[DURATION] })),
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
    text: `First year after stem cell transplant · ${patients.length} patients · ${donors.length} donor types`,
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
    tickInterval: 5,
    max: 53,
    endOnTick: false,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "13px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: {
      borderWidth: 0,
      grouping: false,
      pointWidth: 12,
      // A legend click hides an event type only; a donor type stays drawn
      events: { legendItemClick: () => false },
    },
    scatter: { marker: { lineColor: t.pageBg, lineWidth: 1.5 } },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    headerFormat: "<b>{point.key}</b><br/>",
    pointFormat: "{series.name}: {point.y} wk",
  },
  series: [...donorSeries, ...eventSeries],
});
