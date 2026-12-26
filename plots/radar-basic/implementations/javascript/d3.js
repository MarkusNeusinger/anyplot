// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DOMAIN = "Practice area"; // role: category
const PROFILES = ["Last year", "This year"]; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [DOMAIN]: "Governance", "Last year": 1.2, "This year": 2.0 },
  { [DOMAIN]: "Design", "Last year": 0.8, "This year": 1.1 },
  { [DOMAIN]: "Implementation", "Last year": 1.6, "This year": 2.4 },
  { [DOMAIN]: "Verification", "Last year": 0.7, "This year": 1.8 },
  { [DOMAIN]: "Operations", "Last year": 1.3, "This year": 1.6 },
];

// Plot: reads only data and the constants above
const SCALE_MAX = 3; // maturity level 3 = mastered
const RING_STEP = 0.5;
const categories = data.map((d) => d[DOMAIN]);
const color = d3.scaleOrdinal().domain(PROFILES).range(t.palette);
const series = PROFILES.map((name) => ({ name, values: data.map((d) => d[name] ?? null) }));

// Layout
const titleSpace = 120;
const legendSpace = 70;
const cx = width / 2;
const cy = titleSpace + (height - titleSpace - legendSpace) / 2;
const radius = Math.min(width, height - titleSpace - legendSpace) / 2 - 85;
const angleSlice = (2 * Math.PI) / categories.length;
const rScale = d3.scaleLinear().domain([0, SCALE_MAX]).range([0, radius]);
const maxValue = rScale.domain()[1];
const gridLevels = d3.range(RING_STEP, SCALE_MAX + RING_STEP / 2, RING_STEP);

const angleFor = (i) => i * angleSlice - Math.PI / 2;
const point = (i, value) => {
  const a = angleFor(i);
  return [cx + rScale(value) * Math.cos(a), cy + rScale(value) * Math.sin(a)];
};
const anchorFor = (i) => {
  const cos = Math.cos(angleFor(i));
  return cos > 0.15 ? "start" : cos < -0.15 ? "end" : "middle";
};

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Category axis labels
svg.selectAll(".cat-label")
  .data(categories)
  .join("text")
  .attr("class", "cat-label")
  .attr("x", (_, i) => point(i, maxValue * 1.14)[0])
  .attr("y", (_, i) => point(i, maxValue * 1.14)[1])
  .attr("text-anchor", (_, i) => anchorFor(i))
  .attr("dominant-baseline", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text((d) => d);

// Data fills first, so rings and spokes draw above them with the same strength inside and outside
const radarLine = d3.line().defined((d) => d[0] != null).x((d) => d[0]).y((d) => d[1]).curve(d3.curveLinearClosed);
const vertex = (i, v) => (v == null ? [null, null] : point(i, v));

const fillGroups = svg.append("g").selectAll("g").data(series).join("g");

fillGroups.append("path")
  .attr("class", "series-fill")
  .attr("d", (d) => radarLine(d.values.map((v, i) => vertex(i, v))))
  .attr("fill", (d) => color(d.name))
  .attr("fill-opacity", 0.25);

// Grid: concentric polygons, all rings equally strong
svg.selectAll(".grid-ring")
  .data(gridLevels)
  .join("polygon")
  .attr("class", "grid-ring")
  .attr("points", (level) => categories.map((_, i) => point(i, level).join(",")).join(" "))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// Spokes
svg.selectAll(".spoke")
  .data(categories)
  .join("line")
  .attr("class", "spoke")
  .attr("x1", cx).attr("y1", cy)
  .attr("x2", (_, i) => point(i, maxValue)[0])
  .attr("y2", (_, i) => point(i, maxValue)[1])
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// Ring values in the gap between the last and the first axis: each value takes the spot
// along its ring, inside the gap, that lies farthest from every data outline
const distToSegment = ([px, py], [ax, ay], [bx, by]) => {
  const t = Math.max(0, Math.min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)));
  return Math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay));
};
const outlineEdges = series.flatMap((s) => s.values.map((v, i) => [point(i, v), point((i + 1) % categories.length, s.values[(i + 1) % categories.length])]));
const gapPosition = (level) => {
  const spots = d3.range(0.12, 0.881, 0.02).map((f) => {
    const a = angleFor(categories.length - 1) + f * angleSlice;
    return [cx + rScale(level) * Math.cos(a), cy + rScale(level) * Math.sin(a)];
  });
  return d3.greatest(spots, (p) => d3.min(outlineEdges, (e) => distToSegment(p, e[0], e[1])));
};
svg.selectAll(".tick-label")
  .data(gridLevels)
  .join("text")
  .attr("class", "tick-label")
  .attr("x", (level) => gapPosition(level)[0])
  .attr("y", (level) => gapPosition(level)[1])
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", t.inkSoft)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 6)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", "18px")
  .text((level) => d3.format(".1f")(level));

// Outlines and vertex markers, above every fill, ring and value
const seriesGroups = svg.append("g").selectAll("g").data(series).join("g");

seriesGroups.append("path")
  .attr("d", (d) => radarLine(d.values.map((v, i) => vertex(i, v))))
  .attr("fill", "none")
  .attr("stroke", (d) => color(d.name))
  .attr("stroke-width", 3);

seriesGroups.selectAll("circle")
  .data((d) => d.values.flatMap((v, i) => (v == null ? [] : [{ x: point(i, v)[0], y: point(i, v)[1], name: d.name }])))
  .join("circle")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", 5)
  .attr("fill", (d) => color(d.name))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("radar-basic · javascript · d3 · anyplot.ai");

svg.append("text")
  .attr("x", width / 2).attr("y", 86)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "20px")
  .text("Software security at one firm: self-assessed maturity level, 0 (not started) to 3 (mastered)");

// Legend
const legendY = height - 36;
const legendGap = 56;

const legendGroups = svg.selectAll(".legend-item")
  .data(series)
  .join("g")
  .attr("class", "legend-item");

legendGroups.append("rect")
  .attr("x", 0).attr("y", legendY - 12)
  .attr("width", 16).attr("height", 16)
  .attr("fill", (d) => color(d.name));

legendGroups.append("text")
  .attr("x", 24).attr("y", legendY)
  .attr("fill", t.inkSoft)
  .attr("dominant-baseline", "middle")
  .style("font-size", "18px")
  .text((d) => d.name);

// Center the row of entries under the web, measuring each entry
const legendWidths = legendGroups.nodes().map((n) => n.getBBox().width);
const legendTotal = d3.sum(legendWidths) + legendGap * (series.length - 1);
let legendX = width / 2 - legendTotal / 2;
legendGroups.attr("transform", (_, i) => {
  const x = legendX;
  legendX += legendWidths[i] + legendGap;
  return `translate(${x},0)`;
});
