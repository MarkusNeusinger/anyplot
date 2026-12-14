// anyplot.ai
// circos-basic: Circos Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-04
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source service"; // role: source
const TARGET = "Target service"; // role: target
const VALUE = "Calls (K/day)"; // role: value
const LATENCY = "Avg. latency (ms)"; // role: track_data

// Data: replace this block with your own records, one object per row.
// Microservice dependency graph: a row with a target is a connection
// (ring size and ribbons encode its call volume); a row without a target
// holds the service's average latency (inner ring).
const edge = (s, g, v) => ({ [SOURCE]: s, [TARGET]: g, [VALUE]: v, [LATENCY]: null });
const node = (s, l) => ({ [SOURCE]: s, [TARGET]: null, [VALUE]: null, [LATENCY]: l });
const data = [
  node("Gateway", 30),
  node("Auth", 45),
  node("Users", 60),
  node("Orders", 85),
  node("Payments", 120),
  node("Inventory", 55),
  node("Search", 70),
  node("Notify", 25),
  edge("Gateway", "Auth", 42),
  edge("Gateway", "Users", 38),
  edge("Gateway", "Orders", 34),
  edge("Gateway", "Search", 22),
  edge("Gateway", "Notify", 9),
  edge("Auth", "Users", 18),
  edge("Auth", "Payments", 7),
  edge("Orders", "Payments", 30),
  edge("Orders", "Inventory", 24),
  edge("Orders", "Notify", 13),
  edge("Orders", "Users", 16),
  edge("Payments", "Notify", 8),
  edge("Users", "Notify", 14),
  edge("Users", "Search", 11),
  edge("Inventory", "Search", 10),
  edge("Inventory", "Notify", 6),
  edge("Search", "Notify", 5),
  edge("Payments", "Inventory", 9),
];

// Plot: reads only data and the constants above
const connections = data.filter((d) => d[TARGET] != null && d[VALUE] != null);
const modules = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]).filter((m) => m != null))];
const avgLatencyMs = {};
data.forEach((d) => {
  if (d[LATENCY] != null) avgLatencyMs[d[SOURCE]] = d[LATENCY];
});

// --- Layout math (chord-diagram style, no add-on module required) ----------
const segmentTotal = {};
modules.forEach((m) => {
  segmentTotal[m] = 0;
});
connections.forEach((d) => {
  segmentTotal[d[SOURCE]] += d[VALUE];
  segmentTotal[d[TARGET]] += d[VALUE];
});
const grandTotal = modules.reduce((sum, m) => sum + segmentTotal[m], 0);

const gapRad = (2.2 * Math.PI) / 180;
const availableRad = 2 * Math.PI - gapRad * modules.length;

const segAngles = {};
let angleCursor = 0;
modules.forEach((m) => {
  const span = (segmentTotal[m] / grandTotal) * availableRad;
  segAngles[m] = { start: angleCursor, end: angleCursor + span };
  angleCursor += span + gapRad;
});

const ribbonCursor = {};
modules.forEach((m) => {
  ribbonCursor[m] = segAngles[m].start;
});

const latencyValues = Object.values(avgLatencyMs);
const minLatency = Math.min(...latencyValues);
const maxLatency = Math.max(...latencyValues);

// --- Chart shell (title/subtitle only — the diagram is custom-drawn) -------
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "circos-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    y: 28,
  },
  subtitle: {
    text: "Outer ring &amp; ribbons: call volume (K/day) · Inner ring: avg. latency (ms)",
    style: { color: t.inkSoft, fontSize: "14px" },
    y: 54,
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, enableMouseTracking: false } },
  series: [],
});

const W = chart.chartWidth;
const H = chart.chartHeight;
const cx = W / 2;
const cy = H / 2 + H * 0.035;
const outerR = Math.min(W, H) / 2 - H * 0.14;
const ringThickness = outerR * 0.06;
const ringInnerR = outerR - ringThickness;
const trackOuterR = ringInnerR - outerR * 0.025;
const trackBaseR = trackOuterR - outerR * 0.15;
const ribbonR = trackBaseR - outerR * 0.02;

// --- Geometry helpers --------------------------------------------------------
function polar(r, angle) {
  return { x: cx + r * Math.sin(angle), y: cy - r * Math.cos(angle) };
}

function wedgePath(rOuter, rInner, a1, a2) {
  const large = a2 - a1 > Math.PI ? 1 : 0;
  const p1 = polar(rOuter, a1);
  const p2 = polar(rOuter, a2);
  const p3 = polar(rInner, a2);
  const p4 = polar(rInner, a1);
  return (
    `M ${p1.x} ${p1.y} A ${rOuter} ${rOuter} 0 ${large} 1 ${p2.x} ${p2.y} ` +
    `L ${p3.x} ${p3.y} A ${rInner} ${rInner} 0 ${large} 0 ${p4.x} ${p4.y} Z`
  );
}

function ribbonPath(r, s1, s2, t1, t2) {
  const largeS = s2 - s1 > Math.PI ? 1 : 0;
  const largeT = t2 - t1 > Math.PI ? 1 : 0;
  const pS1 = polar(r, s1);
  const pS2 = polar(r, s2);
  const pT1 = polar(r, t1);
  const pT2 = polar(r, t2);
  return (
    `M ${pS1.x} ${pS1.y} A ${r} ${r} 0 ${largeS} 1 ${pS2.x} ${pS2.y} ` +
    `C ${cx} ${cy} ${cx} ${cy} ${pT1.x} ${pT1.y} ` +
    `A ${r} ${r} 0 ${largeT} 1 ${pT2.x} ${pT2.y} ` +
    `C ${cx} ${cy} ${cx} ${cy} ${pS1.x} ${pS1.y} Z`
  );
}

// Color on an Imprint ramp given as [position, hex] stops
function rampColor(stops, ratio) {
  const i = Math.max(1, stops.findIndex(([pos]) => pos >= ratio));
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const k = Math.min(1, Math.max(0, (ratio - p0) / (p1 - p0)));
  const a = parseInt(c0.slice(1), 16);
  const b = parseInt(c1.slice(1), 16);
  const ch = (shift) => Math.round(((a >> shift) & 255) + ((((b >> shift) & 255) - ((a >> shift) & 255)) * k));
  return `rgb(${ch(16)}, ${ch(8)}, ${ch(0)})`;
}

// --- Ribbons (drawn first, innermost layer) ---------------------------------
connections.forEach((d) => {
  const [source, target, value] = [d[SOURCE], d[TARGET], d[VALUE]];
  const spanS =
    (value / segmentTotal[source]) *
    (segAngles[source].end - segAngles[source].start);
  const aS1 = ribbonCursor[source];
  const aS2 = aS1 + spanS;
  ribbonCursor[source] = aS2;

  const spanT =
    (value / segmentTotal[target]) *
    (segAngles[target].end - segAngles[target].start);
  const aT1 = ribbonCursor[target];
  const aT2 = aT1 + spanT;
  ribbonCursor[target] = aT2;

  const color = t.palette[modules.indexOf(source)];
  chart.renderer
    .path()
    .attr({
      d: ribbonPath(ribbonR, aS1, aS2, aT1, aT2),
      fill: Highcharts.color(color).setOpacity(0.55).get(),
      stroke: Highcharts.color(color).setOpacity(0.8).get(),
      "stroke-width": 0.75,
    })
    .add();
});

// --- Inner track: average latency per module --------------------------------
modules.forEach((m) => {
  const { start, end } = segAngles[m];
  const ratio = (avgLatencyMs[m] - minLatency) / (maxLatency - minLatency);
  const barR = trackBaseR + ratio * (trackOuterR - trackBaseR);
  chart.renderer
    .path()
    .attr({
      d: wedgePath(barR, trackBaseR, start, end),
      fill: rampColor(t.seqMarks, ratio),
      stroke: t.pageBg,
      "stroke-width": 1.5,
    })
    .add();
});

// --- Outer ring: one wedge per module ----------------------------------------
modules.forEach((m, i) => {
  const { start, end } = segAngles[m];
  chart.renderer
    .path()
    .attr({
      d: wedgePath(outerR, ringInnerR, start, end),
      fill: t.palette[i],
      stroke: t.pageBg,
      "stroke-width": 2,
    })
    .add();
});

// --- Module labels ------------------------------------------------------------
modules.forEach((m) => {
  const { start, end } = segAngles[m];
  const mid = (start + end) / 2;
  const pos = polar(outerR + 26, mid);
  let rotation = (mid * 180) / Math.PI - 90;
  let align = "left";
  if (mid > Math.PI) {
    rotation += 180;
    align = "right";
  }
  chart.renderer
    .text(m, pos.x, pos.y)
    .attr({ rotation, align })
    .css({ color: t.ink, fontSize: "14px", fontWeight: "600" })
    .add();
});

// --- Latency color-scale legend -----------------------------------------------
const legendW = W * 0.16;
const legendH = 12;
const legendX = cx - legendW / 2;
const legendY = H - 46;

chart.renderer
  .text(LATENCY, cx, legendY - 10)
  .attr({ align: "center" })
  .css({ color: t.inkSoft, fontSize: "12px" })
  .add();

chart.renderer
  .rect(legendX, legendY, legendW, legendH, 2)
  .attr({
    fill: {
      linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 },
      stops: t.seqMarks,
    },
  })
  .add();

chart.renderer
  .text(`${minLatency} ms`, legendX - 10, legendY + legendH)
  .attr({ align: "right" })
  .css({ color: t.inkSoft, fontSize: "12px" })
  .add();

chart.renderer
  .text(`${maxLatency} ms`, legendX + legendW + 10, legendY + legendH)
  .attr({ align: "left" })
  .css({ color: t.inkSoft, fontSize: "12px" })
  .add();
