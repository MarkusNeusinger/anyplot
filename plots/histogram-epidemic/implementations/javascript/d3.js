// anyplot.ai
// histogram-epidemic: Epidemic Curve (Epi Curve)
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 120, bottom: 80, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const ONSET = "Onset date"; // role: onset_date
const CASE_TYPE = "Case type"; // role: case_type
const CASES = "New cases"; // role: case_count
const EVENT = "Intervention"; // role: events

// Data: replace this block with your own records, one object per row
// Fixed-seed LCG — the browser has no seeded Math.random().
let seed = 42;
function nextRandom() {
  seed = (seed * 9301 + 49297) % 233280;
  return seed / 233280;
}

const NUM_DAYS = 60;
const PEAK_DAY = 15;
const data = d3.range(NUM_DAYS).flatMap((i) => {
  const onset = new Date(Date.UTC(2024, 2, 1 + i)).toISOString().slice(0, 10);

  // Gamma-shaped epidemic curve: fast rise to a peak, slower decay after the
  // lockdown intervention — typical point-source-then-controlled outbreak.
  const shape =
    i < PEAK_DAY ? Math.pow(i / PEAK_DAY, 2.1) : Math.pow(Math.max(0, 1 - (i - PEAK_DAY) / 50), 1.5);
  const base = 72 * shape;
  const total = Math.max(0, Math.round(base + (nextRandom() - 0.5) * base * 0.3));

  const confirmed = Math.round(total * (0.55 + nextRandom() * 0.1));
  const probable = Math.round(total * (0.25 + nextRandom() * 0.08));
  const suspect = Math.max(0, total - confirmed - probable);

  // The intervention is carried on the rows of its date; null elsewhere.
  const event = i === 17 ? "Lockdown announced" : null;
  return [
    { [ONSET]: onset, [CASE_TYPE]: "Confirmed", [CASES]: confirmed, [EVENT]: event },
    { [ONSET]: onset, [CASE_TYPE]: "Probable", [CASES]: probable, [EVENT]: event },
    { [ONSET]: onset, [CASE_TYPE]: "Suspect", [CASES]: suspect, [EVENT]: event },
  ];
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[ONSET] != null);
const groups = Array.from(new Set(rows.map((d) => d[CASE_TYPE])));
const dayKey = (iso) => new Date(iso).toISOString().slice(0, 10);
const perDay = d3.rollup(
  rows,
  (v) => new Map(v.map((d) => [d[CASE_TYPE], d[CASES] ?? 0])),
  (d) => dayKey(d[ONSET]),
);
const days = Array.from(perDay.keys()).sort();
const records = days.map((day) => {
  const byType = perDay.get(day);
  const rec = { day, total: d3.sum(groups, (k) => byType.get(k) ?? 0) };
  for (const k of groups) rec[k] = byType.get(k) ?? 0;
  return rec;
});
let runningTotal = 0;
for (const r of records) {
  runningTotal += r.total;
  r.cumulative = runningTotal;
}

const seriesColor = d3.scaleOrdinal().domain(groups).range(t.palette);
const stackedSeries = d3.stack().keys(groups)(records);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: one band per day, no padding so adjacent bars touch
const x = d3.scaleBand().domain(days).range([0, iw]).padding(0);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(records, (r) => r.total) || 1])
  .nice()
  .range([ih, 0]);
const yCumulative = d3
  .scaleLinear()
  .domain([0, d3.max(records, (r) => r.cumulative) || 1])
  .nice()
  .range([ih, 0]);

// Gridlines
g.append("g")
  .selectAll("line.grid")
  .data(y.ticks(6))
  .join("line")
  .attr("class", "grid")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (v) => y(v))
  .attr("y2", (v) => y(v))
  .attr("stroke", t.grid);

// Stacked bars, a thin page-colored outline separates neighbouring days
g.append("g")
  .selectAll("g.series")
  .data(stackedSeries)
  .join("g")
  .attr("class", "series")
  .attr("fill", (series) => seriesColor(series.key))
  .selectAll("rect")
  .data((series) => series)
  .join("rect")
  .attr("x", (d) => x(d.data.day))
  .attr("y", (d) => y(d[1]))
  .attr("width", x.bandwidth())
  .attr("height", (d) => Math.max(0, y(d[0]) - y(d[1])))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1);

// Cumulative case line on the secondary axis (neutral/baseline role)
const cumulativeLine = d3
  .line()
  .x((r) => x(r.day) + x.bandwidth() / 2)
  .y((r) => yCumulative(r.cumulative))
  .curve(d3.curveMonotoneX);

g.append("path")
  .datum(records)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 3)
  .attr("d", cumulativeLine);

// Intervention events: dashed vertical line with a label
const events = Array.from(
  new Map(rows.filter((d) => d[EVENT] != null).map((d) => [dayKey(d[ONSET]), d[EVENT]])),
);
for (const [evDay, evLabel] of events) {
  const ex = x(evDay) + x.bandwidth() / 2;
  g.append("line")
    .attr("x1", ex)
    .attr("x2", ex)
    .attr("y1", 0)
    .attr("y2", ih)
    .attr("stroke", t.amber)
    .attr("stroke-width", 2)
    .attr("stroke-dasharray", "7,5");
  g.append("text")
    .attr("x", ex + 12)
    .attr("y", 22)
    .attr("fill", t.amber)
    .style("font-size", "15px")
    .style("font-weight", "600")
    .text(evLabel);
}

// Axes
const tickDays = days.filter((_, i) => i % 7 === 0);
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(tickDays)
      .tickFormat((day) => d3.utcFormat("%b %d")(new Date(day))),
  );
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
const yCumulativeAxis = g
  .append("g")
  .attr("transform", `translate(${iw},0)`)
  .call(d3.axisRight(yCumulative).ticks(6));

for (const axis of [xAxis, yAxis, yCumulativeAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.grid);
  axis.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("text").attr("dy", "1em");

g.append("text")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("transform", "rotate(-90)")
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(CASES);

g.append("text")
  .attr("x", -ih / 2)
  .attr("y", iw + 90)
  .attr("transform", "rotate(-90)")
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Cumulative cases");

// Legend
const legendItems = [
  ...groups.map((k) => ({ label: k, color: seriesColor(k), type: "swatch" })),
  { label: "Cumulative cases", color: t.ink, type: "line" },
];
const legend = svg.append("g").attr("transform", `translate(${margin.left},${margin.top - 60})`);
let legendX = 0;
for (const item of legendItems) {
  const entry = legend.append("g").attr("transform", `translate(${legendX},0)`);
  if (item.type === "swatch") {
    entry.append("rect").attr("width", 16).attr("height", 16).attr("fill", item.color);
  } else {
    entry
      .append("line")
      .attr("x1", 0)
      .attr("x2", 16)
      .attr("y1", 8)
      .attr("y2", 8)
      .attr("stroke", item.color)
      .attr("stroke-width", 3);
  }
  const label = entry
    .append("text")
    .attr("x", 24)
    .attr("y", 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
  legendX += 24 + label.node().getComputedTextLength() + 36;
}

// Title
const TITLE = "COVID-19 Outbreak by Symptom Onset · histogram-epidemic · javascript · d3 · anyplot.ai";
const TITLE_FONT_SIZE = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)));

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${TITLE_FONT_SIZE}px`)
  .style("font-weight", "600")
  .text(TITLE);
