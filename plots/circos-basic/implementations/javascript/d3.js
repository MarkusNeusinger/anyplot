// anyplot.ai
// circos-basic: Circos Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-04

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SOURCE = "Source service"; // role: source
const TARGET = "Target service"; // role: target
const VALUE = "calls/min"; // role: value
const LATENCY = "avg. latency (ms)"; // role: track_data

// Data: replace this block with your own records, one object per connection
// (LATENCY is the track value of the source segment, repeated on each of its rows)
const data = [
  { [SOURCE]: "Frontend", [TARGET]: "API Gateway", [VALUE]: 85, [LATENCY]: 12 },
  { [SOURCE]: "Frontend", [TARGET]: "Cache", [VALUE]: 15, [LATENCY]: 12 },
  { [SOURCE]: "API Gateway", [TARGET]: "Frontend", [VALUE]: 60, [LATENCY]: 8 },
  { [SOURCE]: "API Gateway", [TARGET]: "Auth Service", [VALUE]: 45, [LATENCY]: 8 },
  { [SOURCE]: "API Gateway", [TARGET]: "User DB", [VALUE]: 30, [LATENCY]: 8 },
  { [SOURCE]: "API Gateway", [TARGET]: "Payment DB", [VALUE]: 22, [LATENCY]: 8 },
  { [SOURCE]: "API Gateway", [TARGET]: "Cache", [VALUE]: 55, [LATENCY]: 8 },
  { [SOURCE]: "API Gateway", [TARGET]: "Message Queue", [VALUE]: 25, [LATENCY]: 8 },
  { [SOURCE]: "Auth Service", [TARGET]: "API Gateway", [VALUE]: 40, [LATENCY]: 15 },
  { [SOURCE]: "Auth Service", [TARGET]: "User DB", [VALUE]: 18, [LATENCY]: 15 },
  { [SOURCE]: "Auth Service", [TARGET]: "Cache", [VALUE]: 8, [LATENCY]: 15 },
  { [SOURCE]: "User DB", [TARGET]: "API Gateway", [VALUE]: 28, [LATENCY]: 25 },
  { [SOURCE]: "User DB", [TARGET]: "Auth Service", [VALUE]: 15, [LATENCY]: 25 },
  { [SOURCE]: "Payment DB", [TARGET]: "API Gateway", [VALUE]: 20, [LATENCY]: 30 },
  { [SOURCE]: "Payment DB", [TARGET]: "Message Queue", [VALUE]: 10, [LATENCY]: 30 },
  { [SOURCE]: "Cache", [TARGET]: "Frontend", [VALUE]: 12, [LATENCY]: 3 },
  { [SOURCE]: "Cache", [TARGET]: "API Gateway", [VALUE]: 50, [LATENCY]: 3 },
  { [SOURCE]: "Cache", [TARGET]: "Auth Service", [VALUE]: 8, [LATENCY]: 3 },
  { [SOURCE]: "Message Queue", [TARGET]: "Payment DB", [VALUE]: 12, [LATENCY]: 18 },
  { [SOURCE]: "Message Queue", [TARGET]: "Analytics", [VALUE]: 35, [LATENCY]: 18 },
  { [SOURCE]: "Analytics", [TARGET]: "Message Queue", [VALUE]: 5, [LATENCY]: 40 },
];

// Plot: reads only data and the constants above
// --- Chord matrix and tracks derived from data ------------------------------
const rows = data.filter((d) => d[VALUE] != null && d[SOURCE] != null && d[TARGET] != null);
const services = Array.from(new Set([...rows.map((d) => d[SOURCE]), ...rows.map((d) => d[TARGET])]));
const serviceIndex = new Map(services.map((name, i) => [name, i]));
// matrix[i][j] = calls/min routed from services[i] to services[j]
const matrix = services.map(() => services.map(() => 0));
for (const d of rows) matrix[serviceIndex.get(d[SOURCE])][serviceIndex.get(d[TARGET])] += d[VALUE];

// Inner track: one latency per service, averaged over its outgoing rows
const latencyBySource = d3.rollup(
  data.filter((d) => d[LATENCY] != null),
  (v) => d3.mean(v, (d) => d[LATENCY]),
  (d) => d[SOURCE],
);
const latencyMs = services.map((name) => latencyBySource.get(name) ?? 0);
const maxLatency = d3.max(latencyMs);

// --- Layout -------------------------------------------------------------
const titleSpace = 70;
const captionSpace = 50;
const sideMargin = 40;
const labelPad = 90;

const drawableW = width - sideMargin * 2;
const drawableH = height - titleSpace - captionSpace;
const outerRadius = Math.min(drawableW, drawableH) / 2 - labelPad;
const cx = width / 2;
const cy = titleSpace + drawableH / 2;

const segmentOuter = outerRadius;
const segmentInner = outerRadius - 34;
const trackOuter = segmentInner - 14;
const trackInner = trackOuter - 50;
const ribbonRadius = trackInner - 20;

const trackScale = d3.scaleLinear().domain([0, maxLatency]).range([0, trackOuter - trackInner]);

// --- Chord layout ------------------------------------------------------
const chordLayout = d3.chord().padAngle(0.04).sortSubgroups(d3.descending);
const chords = chordLayout(matrix);

// --- SVG mount -----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Ribbons (connections between segments) -------------------------------
const ribbon = d3.ribbon().radius(ribbonRadius);
g.append("g")
  .attr("fill-opacity", 0.7)
  .selectAll("path")
  .data(chords)
  .join("path")
  .attr("d", ribbon)
  .attr("fill", (d) => t.palette[d.source.index])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1);

// --- Segment groups ----------------------------------------------------
const group = g.append("g").selectAll("g").data(chords.groups).join("g");

// track background (full-scale reference band)
const trackArc = d3.arc().innerRadius(trackInner).outerRadius(trackOuter);
group.append("path").attr("d", trackArc).attr("fill", t.grid);

// track value (latency, scaled from the shared baseline)
group
  .append("path")
  .attr(
    "d",
    (d) => d3.arc().innerRadius(trackInner).outerRadius(trackInner + trackScale(latencyMs[d.index]))(d),
  )
  .attr("fill", (d) => t.palette[d.index])
  .attr("fill-opacity", 0.85);

// outer segment arc
const segmentArc = d3.arc().innerRadius(segmentInner).outerRadius(segmentOuter);
group
  .append("path")
  .attr("d", segmentArc)
  .attr("fill", (d) => t.palette[d.index])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// segment labels
group
  .append("text")
  .each((d) => {
    d.midAngle = (d.startAngle + d.endAngle) / 2;
  })
  .attr("dy", "0.35em")
  .attr(
    "transform",
    (d) => `
      rotate(${(d.midAngle * 180) / Math.PI - 90})
      translate(${segmentOuter + 14})
      ${d.midAngle > Math.PI ? "rotate(180)" : ""}
    `,
  )
  .attr("text-anchor", (d) => (d.midAngle > Math.PI ? "end" : "start"))
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "500")
  .text((d) => services[d.index]);

// --- Title ---------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("circos-basic · javascript · d3 · anyplot.ai");

// --- Caption (encoding legend) ---------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", height - captionSpace / 2 + 6)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`Ribbon width ∝ ${VALUE} between services · inner ring ∝ ${LATENCY}, 0–${maxLatency}`);
