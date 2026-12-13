// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-06-30
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const VALUE = "Project Completion (%)";  // role: value
const MIN_VALUE = "Minimum (%)";  // role: min_value
const MAX_VALUE = "Maximum (%)";  // role: max_value
const THRESHOLD_COLS = ["Threshold 1 (%)", "Threshold 2 (%)"];  // role: threshold_

// Data: replace this block with your own record. Project completion: 68%, just entered the "Ahead" zone
const data = [
  { [VALUE]: 68, [MIN_VALUE]: 0, [MAX_VALUE]: 100, [THRESHOLD_COLS[0]]: 33, [THRESHOLD_COLS[1]]: 67 },
];

// Plot: reads only data and the constants above
const row = data[0];
const value = row[VALUE];
const minValue = row[MIN_VALUE];
const maxValue = row[MAX_VALUE];
const thresholds = THRESHOLD_COLS.map((c) => row[c]).filter((v) => v != null);

// Geometry
const cx = width / 2;
const cy = height * 0.60;
const outerR = Math.min(width, height) * 0.33;
const innerR = outerR * 0.60;

// D3 arc angles: 0 = 12 o'clock, clockwise
// Semi-circle: left (9 o'clock, -π/2) → top → right (3 o'clock, +π/2)
const startAngle = -Math.PI / 2;
const endAngle = Math.PI / 2;

const angleScale = d3.scaleLinear()
  .domain([minValue, maxValue])
  .range([startAngle, endAngle]);

// Zones use Imprint semantic tokens: matte red / amber / brand green
const bounds = [minValue, ...thresholds, maxValue];
const zoneColors = [t.palette[4], t.amber, t.palette[0]];
const zones = bounds.slice(1).map((end, i) => ({
  start: bounds[i],
  end,
  color: zoneColors[i % zoneColors.length],
}));

const arcGen = d3.arc().innerRadius(innerR).outerRadius(outerR);

// SVG
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

svg.style("font-family", "'Inter', 'Helvetica Neue', Arial, sans-serif");

const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// Zone arcs
zones.forEach(zone => {
  g.append("path")
    .attr("d", arcGen({
      startAngle: angleScale(zone.start),
      endAngle: angleScale(zone.end),
    }))
    .attr("fill", zone.color)
    .attr("opacity", 0.9);
});

// Outer ring guide
const outerRingArc = d3.arc().innerRadius(outerR + 5).outerRadius(outerR + 11);
g.append("path")
  .attr("d", outerRingArc({ startAngle, endAngle }))
  .attr("fill", t.inkSoft)
  .attr("opacity", 0.25);

// Inner background fill — clean donut center behind the needle
const innerFillArc = d3.arc().innerRadius(0).outerRadius(innerR);
g.append("path")
  .attr("d", innerFillArc({ startAngle, endAngle }))
  .attr("fill", t.pageBg);

// Tick marks and percentage labels
d3.range(5).map(i => minValue + ((maxValue - minValue) * i) / 4).forEach(v => {
  const a = angleScale(v);
  const sa = Math.sin(a);
  const ca = Math.cos(a);

  g.append("line")
    .attr("x1", sa * (outerR + 16)).attr("y1", -ca * (outerR + 16))
    .attr("x2", sa * (outerR + 32)).attr("y2", -ca * (outerR + 32))
    .attr("stroke", t.inkSoft).attr("stroke-width", 3).attr("opacity", 0.6);

  const lx = sa * (outerR + 58);
  const ly = -ca * (outerR + 58);
  g.append("text")
    .attr("x", lx).attr("y", ly)
    .attr("text-anchor", sa < -0.3 ? "end" : sa > 0.3 ? "start" : "middle")
    .attr("dominant-baseline", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "22px")
    .text(`${v}%`);
});

// Needle — triangle pointing from center toward the arc at the current value
const needleAngle = angleScale(value);
const nsa = Math.sin(needleAngle);
const nca = Math.cos(needleAngle);
const needleLen = (innerR + outerR) * 0.52;
const halfBase = 14;
// Direction vector: (nsa, -nca); perpendicular: (nca, nsa)
const tipX = nsa * needleLen;
const tipY = -nca * needleLen;
const bx = nca * halfBase;
const by = nsa * halfBase;

if (Number.isFinite(needleAngle)) {
  g.append("path")
    .attr("d", `M ${bx},${by} L ${tipX},${tipY} L ${-bx},${-by} Z`)
    .attr("fill", t.ink);
}

// Pivot circles
g.append("circle").attr("r", 22).attr("fill", t.ink);
g.append("circle").attr("r", 9).attr("fill", t.pageBg);

// Value display
svg.append("text")
  .attr("x", cx).attr("y", cy + 68)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "hanging")
  .attr("fill", t.ink)
  .style("font-size", "88px")
  .style("font-weight", "700")
  .text(value != null ? `${value}%` : "–");

// Metric label
svg.append("text")
  .attr("x", cx).attr("y", cy + 192)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "hanging")
  .attr("fill", t.inkSoft)
  .style("font-size", "30px")
  .style("font-weight", "500")
  .text(VALUE.replace(/ \(%\)$/, ""));

// Zone legend
const zoneNames = ["Behind", "On Track", "Ahead"];
const legendDefs = zones.map((z, i) => ({
  color: z.color,
  label: i === 0
    ? `${zoneNames[i]} (<${z.end}%)`
    : i === zones.length - 1
      ? `${zoneNames[i % zoneNames.length]} (>${z.start}%)`
      : `${zoneNames[i % zoneNames.length]} (${z.start}–${z.end}%)`,
}));
const lItemW = 230;
const lStartX = cx - (lItemW * (legendDefs.length - 1)) / 2;
const lY = cy + 312;

legendDefs.forEach((item, i) => {
  const lx = lStartX + i * lItemW;
  svg.append("circle")
    .attr("cx", lx).attr("cy", lY)
    .attr("r", 11).attr("fill", item.color);
  svg.append("text")
    .attr("x", lx + 20).attr("y", lY)
    .attr("dominant-baseline", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "22px")
    .text(item.label);
});

// Title
svg.append("text")
  .attr("x", cx).attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("gauge-basic · javascript · d3 · anyplot.ai");
