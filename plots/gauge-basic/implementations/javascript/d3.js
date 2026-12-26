// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: extra
const VALUE = "Value"; // role: value
const MIN_VALUE = "Min value"; // role: min_value
const MAX_VALUE = "Max value"; // role: max_value
const THRESHOLDS = ["Limit 1", "Limit 2"]; // role: threshold_
const ZONE_1 = "Zone 1"; // role: extra
const ZONE_2 = "Zone 2"; // role: extra
const ZONE_3 = "Zone 3"; // role: extra
const ZONE_NAMES = [ZONE_1, ZONE_2, ZONE_3];
const GOOD_ZONE = "Good zone"; // role: extra

// Data: replace this block with your own record. Pool water pH: 7.5 lies in the good zone.
// The limits 7.0 and 7.8 are the range usually recommended for pools.
const data = [
  {
    [METRIC]: "Pool water pH",
    [VALUE]: 7.5,
    [MIN_VALUE]: 6.4,
    [MAX_VALUE]: 8.4,
    [THRESHOLDS[0]]: 7.0,
    [THRESHOLDS[1]]: 7.8,
    [ZONE_NAMES[0]]: "Too low",
    [ZONE_NAMES[1]]: "Good",
    [ZONE_NAMES[2]]: "Too high",
    [GOOD_ZONE]: "Good",
  },
];

// Plot: reads only data and the constants above
const row = data[0];
const metric = row[METRIC];
const num = (v) => (Number.isFinite(v) ? v : null);
const limits = THRESHOLDS.map((c) => num(row[c])).filter((v) => v != null);
// A missing scale end falls back to the lowest or highest known number
const known = [num(row[VALUE]), ...limits].filter((v) => v != null);
const minValue = num(row[MIN_VALUE]) ?? Math.min(...known);
const maxValue = num(row[MAX_VALUE]) ?? Math.max(...known);
const value = num(row[VALUE]) == null ? null : Math.min(maxValue, Math.max(minValue, row[VALUE]));

// Number format with as many decimals as the scale values carry
const decimals = d3.max([minValue, maxValue, ...limits, row[VALUE]], (v) => (String(v).split(".")[1] || "").length);
const fmt = d3.format(`.${decimals}f`);

// Geometry: the half circle fills the width-limited landscape canvas
const cx = width / 2;
const cy = height * 0.69;
const outerR = height * 0.58;
const innerR = outerR * 0.62;

// D3 arc angles: 0 = 12 o'clock, clockwise; minimum at 9 o'clock, maximum at 3 o'clock
const startAngle = -Math.PI / 2;
const endAngle = Math.PI / 2;
const angleScale = d3.scaleLinear().domain([minValue, maxValue]).range([startAngle, endAngle]);

// Zones follow the limits: n limits make n + 1 zones
const bounds = [minValue, ...limits, maxValue];
const goodName = row[GOOD_ZONE];
const zones = bounds.slice(0, -1).map((start, i) => ({
  start,
  end: bounds[i + 1],
  name: row[ZONE_NAMES[i]] ?? `Zone ${i + 1}`,
}));
const goodIndex = zones.findIndex((z) => goodName != null && z.name === goodName);
// Green for the good zone, amber then red with growing distance from it, so neighbors differ;
// without a good zone the zones alternate amber and red; without limits the track is one gray
zones.forEach((z, i) => {
  z.color =
    zones.length === 1 ? t.inkSoft
    : i === goodIndex ? t.palette[0]
    : goodIndex < 0 ? (i % 2 === 0 ? t.amber : t.palette[4])
    : Math.abs(i - goodIndex) % 2 === 1 ? t.amber : t.palette[4];
  z.range = `${z.name}: ${fmt(z.start)} to ${fmt(z.end)}`;
});

const arcGen = d3.arc().innerRadius(innerR).outerRadius(outerR);

// SVG
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
svg.style("font-family", "'Inter', 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// Zone arcs; hovering one reads its name and range
const tip = svg.append("g").attr("pointer-events", "none").style("display", "none");
const tipBox = tip.append("rect").attr("rx", 10).attr("fill", t.elevatedBg).attr("stroke", t.grid).attr("stroke-width", 2);
const tipText = tip.append("text").attr("fill", t.ink).attr("dominant-baseline", "middle")
  .attr("text-anchor", "middle").style("font-size", "44px").style("font-weight", "700");

g.selectAll("path.zone").data(zones).join("path")
  .attr("class", "zone")
  .attr("d", (z) => arcGen({ startAngle: angleScale(z.start), endAngle: angleScale(z.end) }))
  .attr("fill", (z) => z.color)
  .attr("opacity", zones.length === 1 ? 0.35 : 1)
  .style("cursor", "pointer")
  .on("mousemove mouseover", (event, z) => {
    const [px, py] = d3.pointer(event, svg.node());
    tipText.text(z.range);
    const w = tipText.node().getComputedTextLength() + 48;
    const x = Math.min(width - w / 2 - 8, Math.max(w / 2 + 8, px));
    const y = Math.max(50, py - 60);
    tipBox.attr("x", x - w / 2).attr("y", y - 36).attr("width", w).attr("height", 72);
    tipText.attr("x", x).attr("y", y);
    tip.style("display", null);
  })
  .on("mouseout", () => tip.style("display", "none"))
  .append("title").text((z) => z.range);

// Page-colored separators at the zone boundaries
bounds.slice(1, -1).forEach((v) => {
  const a = angleScale(v);
  g.append("line")
    .attr("x1", Math.sin(a) * (innerR - 1)).attr("y1", -Math.cos(a) * (innerR - 1))
    .attr("x2", Math.sin(a) * (outerR + 1)).attr("y2", -Math.cos(a) * (outerR + 1))
    .attr("stroke", t.pageBg).attr("stroke-width", 4).attr("pointer-events", "none");
});

// Inner background fill, a clean donut center behind the needle
g.append("path")
  .attr("d", d3.arc().innerRadius(0).outerRadius(innerR - 1)({ startAngle, endAngle }))
  .attr("fill", t.pageBg).attr("pointer-events", "none");

// Scale numbers at the ends and the limits, just outside the ring
bounds.forEach((v) => {
  const a = angleScale(v);
  const sa = Math.sin(a);
  const ca = Math.cos(a);
  g.append("text")
    .attr("x", sa * (outerR + 18)).attr("y", -ca * (outerR + 18))
    .attr("text-anchor", sa < -0.2 ? "end" : sa > 0.2 ? "start" : "middle")
    .attr("dominant-baseline", sa < -0.2 || sa > 0.2 ? "middle" : "auto")
    .attr("fill", t.inkSoft)
    .style("font-size", "30px")
    .style("font-weight", "500")
    .text(fmt(v));
});

// Needle with a page-colored edge, stopped at the scale ends
if (value != null) {
  const na = angleScale(value);
  const nsa = Math.sin(na);
  const nca = Math.cos(na);
  const needleLen = (innerR + outerR) / 2;
  const halfBase = 16;
  g.append("path")
    .attr("d", `M ${nca * halfBase},${nsa * halfBase} L ${nsa * needleLen},${-nca * needleLen} L ${-nca * halfBase},${-nsa * halfBase} Z`)
    .attr("fill", t.ink).attr("stroke", t.pageBg).attr("stroke-width", 3).attr("stroke-linejoin", "round")
    .attr("pointer-events", "none");
}

// Pivot
g.append("circle").attr("r", 24).attr("fill", t.ink).attr("stroke", t.pageBg).attr("stroke-width", 3);
g.append("circle").attr("r", 9).attr("fill", t.pageBg);

// Value display, clear of the needle
svg.append("text")
  .attr("x", cx).attr("y", cy + 48)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "hanging")
  .attr("fill", t.ink)
  .style("font-size", "96px")
  .style("font-weight", "700")
  .text(num(row[VALUE]) != null ? fmt(row[VALUE]) : "–");

// Metric label
svg.append("text")
  .attr("x", cx).attr("y", cy + 160)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "hanging")
  .attr("fill", t.inkSoft)
  .style("font-size", "34px")
  .style("font-weight", "500")
  .text(metric);

// Zone key: name and range of each zone
const lY = cy + 235;
const dotR = 12;
const dotGap = 10;
const itemGap = 56;
const legendItems = zones.length === 1 ? [] : zones.map((z) => {
  const label = svg.append("text")
    .attr("y", lY)
    .attr("dominant-baseline", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "26px")
    .text(z.range);
  const dot = svg.append("circle").attr("cy", lY).attr("r", dotR).attr("fill", z.color);
  return { dot, label, w: 2 * dotR + dotGap + label.node().getComputedTextLength() };
});
let lx = cx - (d3.sum(legendItems, (it) => it.w) + itemGap * (legendItems.length - 1)) / 2;
legendItems.forEach((it) => {
  it.dot.attr("cx", lx + dotR);
  it.label.attr("x", lx + 2 * dotR + dotGap);
  lx += it.w + itemGap;
});

// Title
svg.append("text")
  .attr("x", cx).attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("gauge-basic · javascript · d3 · anyplot.ai");

// Hover readout stays on top of everything else
tip.raise();
