// anyplot.ai
// swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const PATIENT = "Patient";  // role: patient_id
const DURATION = "Months on Treatment";  // role: duration
const EVENT_TIME = "Event month";  // role: event_time
const EVENT_TYPE = "Event type";  // role: event_type
const ARM = "Treatment arm";  // role: group

// Constants
// Event display config — Imprint palette positions + amber semantic anchor
const ONGOING = "ongoing";  // event type of a patient still on treatment at data cutoff
const EVENT_ORDER =["partial_response", "complete_response", "progressive_disease", "adverse_event"];
const eventColors = {
  partial_response: t.palette[2],  // blue  — Partial Response
  complete_response: t.palette[3],  // ochre — Complete Response
  progressive_disease: t.palette[4],  // red   — Progressive Disease (semantic: bad)
  adverse_event: t.amber,  // amber — Adverse Event (semantic: warning)
};
const eventLabels = {
  partial_response: "Partial Response",
  complete_response: "Complete Response",
  progressive_disease: "Progressive Disease",
  adverse_event: "Adverse Event",
};
const eventSymbolTypes = {
  partial_response: d3.symbolTriangle,  // up-triangle = improvement
  complete_response: d3.symbolStar,  // star = best outcome
  progressive_disease: d3.symbolDiamond,  // diamond = deterioration marker
  adverse_event: d3.symbolCircle,  // circle = safety event
};

// Data: replace with your own rows, one per clinical event of a patient
// (a patient without events has one row with empty event fields); an
// ongoing patient has an "ongoing" row at the end of the bar.
const data = [
  ["PT-001", "Arm A", 28, true,  [[3, "pr"], [10, "cr"]]],
  ["PT-002", "Arm B", 26, true,  [[4, "pr"], [14, "cr"]]],
  ["PT-003", "Arm A", 24, false, [[5, "pr"], [20, "pd"]]],
  ["PT-004", "Arm B", 22, true,  [[6, "pr"]]],
  ["PT-005", "Arm A", 20, false, [[4, "ae"], [18, "pd"]]],
  ["PT-006", "Arm B", 20, true,  [[5, "pr"], [12, "cr"]]],
  ["PT-007", "Arm A", 18, false, [[3, "pr"], [14, "cr"], [17, "ae"]]],
  ["PT-008", "Arm B", 16, false, [[5, "pr"], [14, "pd"]]],
  ["PT-009", "Arm A", 16, true,  [[4, "pr"]]],
  ["PT-010", "Arm B", 14, false, [[4, "ae"], [12, "pd"]]],
  ["PT-011", "Arm A", 13, false, [[3, "pr"], [10, "cr"]]],
  ["PT-012", "Arm B", 12, false, [[3, "pr"], [10, "pd"]]],
  ["PT-013", "Arm A", 10, false, [[4, "ae"], [8, "pd"]]],
  ["PT-014", "Arm B", 10, true,  [[3, "pr"]]],
  ["PT-015", "Arm A", 8,  false, [[2, "ae"], [7, "pd"]]],
  ["PT-016", "Arm B", 8,  false, [[3, "cr"]]],
  ["PT-017", "Arm A", 6,  false, [[2, "ae"], [5, "pd"]]],
  ["PT-018", "Arm B", 5,  false, [[2, "pr"], [4, "ae"]]],
  ["PT-019", "Arm A", 4,  false, [[2, "pd"]]],
  ["PT-020", "Arm B", 3,  false, [[2, "ae"]]],
].flatMap(([id, arm, duration, ongoing, events]) => {
  const names = { pr: "partial_response", cr: "complete_response", pd: "progressive_disease", ae: "adverse_event" };
  const rows = events.map(([time, type]) => ({ [PATIENT]: id, [ARM]: arm, [DURATION]: duration, [EVENT_TIME]: time, [EVENT_TYPE]: names[type] }));
  if (ongoing) rows.push({ [PATIENT]: id, [ARM]: arm, [DURATION]: duration, [EVENT_TIME]: duration, [EVENT_TYPE]: ONGOING });
  return rows;
});

// Plot: reads only data and the constants above
// One record per patient, sorted longest-bar-first (top of chart)
const patients = Array.from(
  d3.group(data, (d) => d[PATIENT]),
  ([id, rows]) => ({
    id,
    arm: rows[0][ARM],
    duration: rows[0][DURATION],
    ongoing: rows.some((d) => d[EVENT_TYPE] === ONGOING),
    events: rows.filter((d) => d[EVENT_TIME] != null && d[EVENT_TYPE] != null && d[EVENT_TYPE] !== ONGOING),
  }),
).filter((p) => p.duration != null).sort((a, b) => b.duration - a.duration);

// Event types: the known ones in their order, then any others in order of appearance
const presentTypes = new Set(data.map((d) => d[EVENT_TYPE]).filter((v) => v != null && v !== ONGOING));
const eventTypes = [...EVENT_ORDER.filter((e) => presentTypes.has(e)), ...[...presentTypes].filter((e) => !EVENT_ORDER.includes(e))];
const eventColor = (type) => eventColors[type] ?? t.palette[eventTypes.indexOf(type) % t.palette.length];
const eventSymbol = (type) => eventSymbolTypes[type] ?? d3.symbols[eventTypes.indexOf(type) % d3.symbols.length];
const eventLabel = (type) => eventLabels[type] ?? type;

// Arms in order of appearance, one Imprint position each
const arms = Array.from(new Set(data.map((d) => d[ARM])));
const armColor = (arm) => t.palette[arms.indexOf(arm)];

// Marker outline: page color in light, ink in dark so symbols clear the dimmed bars
const markerStroke = window.ANYPLOT_THEME === "dark" ? t.ink : t.pageBg;

// --- Layout ---
const margin = { top: 88, right: 250, bottom: 78, left: 100 };
const iw = width  - margin.left - margin.right;
const ih = height - margin.top  - margin.bottom;

// --- SVG mount ---
const svg = d3.select("#container").append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---
const x = d3.scaleLinear().domain([0, d3.max(patients, d => d.duration) * 1.15]).range([0, iw]);

const y = d3.scaleBand()
  .domain(patients.map(d => d.id))
  .range([0, ih])
  .padding(0.35);

const barH = y.bandwidth();
const symSize = Math.max(60, barH * barH * 0.12); // scale symbols with bar height

// --- Vertical gridlines (behind bars) ---
x.ticks(8).forEach(v => {
  g.append("line")
    .attr("x1", x(v)).attr("x2", x(v))
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.grid)
    .attr("stroke-width", 1);
});

// --- Median reference line ---
const medianDuration = d3.median(patients, d => d.duration);
g.append("line")
  .attr("x1", x(medianDuration)).attr("x2", x(medianDuration))
  .attr("y1", -18).attr("y2", ih)
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,4")
  .attr("opacity", 0.55);
g.append("text")
  .attr("x", x(medianDuration) + 6)
  .attr("y", -4)
  .attr("fill", t.ink)
  .style("font-size", "12px")
  .style("font-style", "italic")
  .text(`Median: ${d3.format(".1f")(medianDuration)} mo`);

// --- Horizontal bars (treatment duration) ---
g.selectAll(".bar")
  .data(patients)
  .join("rect")
  .attr("x", 0)
  .attr("y", d => y(d.id) + barH * 0.05)
  .attr("width", d => Math.max(x(d.duration), 3))
  .attr("height", barH * 0.9)
  .attr("fill", d => armColor(d.arm))
  .attr("fill-opacity", 0.72)
  .attr("rx", 3);

// --- Ongoing arrows (right-pointing triangle at bar end) ---
patients.filter(d => d.ongoing).forEach(d => {
  const cx = x(d.duration);
  const cy = y(d.id) + barH / 2;
  const ah = barH * 0.45;
  const aw = barH * 0.60;
  g.append("path")
    .attr("d", `M ${cx} ${cy - ah} L ${cx + aw} ${cy} L ${cx} ${cy + ah} Z`)
    .attr("fill", armColor(d.arm));
});

// --- Event markers (on top of bars) ---
patients.forEach(p => {
  p.events.forEach(ev => {
    g.append("path")
      .attr("transform", `translate(${x(ev[EVENT_TIME])},${y(p.id) + barH / 2})`)
      .attr("d", d3.symbol().type(eventSymbol(ev[EVENT_TYPE])).size(symSize)())
      .attr("fill", eventColor(ev[EVENT_TYPE]))
      .attr("stroke", markerStroke)
      .attr("stroke-width", 1.5);
  });
});

// --- X-axis ---
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickSize(5));

xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll(".tick line").attr("stroke", t.inkSoft);
xAxis.select(".domain").attr("stroke", "none");

// --- Y-axis (patient IDs) ---
const yAxis = g.append("g")
  .call(d3.axisLeft(y).tickSize(0));

yAxis.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .attr("dx", "-5px");
yAxis.select(".domain").attr("stroke", "none");

// --- Axis label ---
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(DURATION);

// --- Legend (right side) ---
const lx = margin.left + iw + 28;
let ly = margin.top + 12;

// helper: draw a filled callout pill behind a legend section header
function legendHeader(svgEl, x, y, label) {
  svgEl.append("rect")
    .attr("x", x - 4).attr("y", y - 15)
    .attr("width", 140).attr("height", 21).attr("rx", 3)
    .attr("fill", t.elevatedBg || (window.ANYPLOT_THEME === "dark" ? "#242420" : "#FFFDF6"))
    .attr("opacity", 0.9);
  svgEl.append("text").attr("x", x).attr("y", y)
    .attr("fill", t.ink).style("font-size", "14px").style("font-weight", "600")
    .text(label);
}

// Treatment arms
legendHeader(svg, lx, ly, "Treatment Arm");

arms.forEach(arm => {
  ly += 22;
  svg.append("rect")
    .attr("x", lx).attr("y", ly - 8)
    .attr("width", 22).attr("height", 13).attr("rx", 2)
    .attr("fill", armColor(arm)).attr("fill-opacity", 0.72);
  svg.append("text").attr("x", lx + 28).attr("y", ly + 3)
    .attr("fill", t.inkSoft).style("font-size", "14px").text(arm);
});

// Status (ongoing indicator)
ly += 30;
legendHeader(svg, lx, ly, "Status");

ly += 22;
const arH = 8;
svg.append("path")
  .attr("d", `M ${lx} ${ly - arH} L ${lx + 16} ${ly} L ${lx} ${ly + arH} Z`)
  .attr("fill", t.inkSoft);
svg.append("text").attr("x", lx + 22).attr("y", ly + 4)
  .attr("fill", t.inkSoft).style("font-size", "14px").text("Ongoing");

// Events
ly += 30;
legendHeader(svg, lx, ly, "Events");

eventTypes.forEach(type => {
  ly += 22;
  svg.append("path")
    .attr("transform", `translate(${lx + 10},${ly})`)
    .attr("d", d3.symbol().type(eventSymbol(type)).size(70)())
    .attr("fill", eventColor(type))
    .attr("stroke", markerStroke)
    .attr("stroke-width", 1.5);
  svg.append("text").attr("x", lx + 24).attr("y", ly + 4)
    .attr("fill", t.inkSoft).style("font-size", "14px").text(eventLabel(type));
});

// --- Title ---
const title = "swimmer-clinical-timeline · javascript · d3 · anyplot.ai";
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text(title);
