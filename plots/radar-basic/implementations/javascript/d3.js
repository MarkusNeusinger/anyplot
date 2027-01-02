// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const PRACTICE = "Practice"; // role: category
const PROFILES = ["Last year", "This year"]; // role: value

// Constants: scale bounds, ring spacing and subtitle
const SCALE_MIN = 0;
const SCALE_MAX = 3;
const RING_STEP = 0.5;
const SUBTITLE = "Software security at one firm: self-assessed maturity level, 0 (not started) to 3 (mastered)";

// Data: replace this block with your own records, one object per row
const data = [
  { [PRACTICE]: "Governance", "Last year": 1.2, "This year": 2.0 },
  { [PRACTICE]: "Design", "Last year": 0.8, "This year": 1.1 },
  { [PRACTICE]: "Implementation", "Last year": 1.6, "This year": 2.4 },
  { [PRACTICE]: "Verification", "Last year": 0.7, "This year": 1.8 },
  { [PRACTICE]: "Operations", "Last year": 1.3, "This year": 1.6 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[PRACTICE]);
const color = d3.scaleOrdinal().domain(PROFILES).range(t.palette);
const series = PROFILES.map((name) => ({ name, values: data.map((d) => d[name] ?? null) }));

// Layout
const titleSpace = 130;
const legendSpace = 70;
const cx = width / 2;
const cy = titleSpace + (height - titleSpace - legendSpace) / 2;
const radius = Math.min(width, height - titleSpace - legendSpace) / 2 - 90;
const angleSlice = (2 * Math.PI) / categories.length;
const rScale = d3.scaleLinear().domain([SCALE_MIN, SCALE_MAX]).range([0, radius]);
const maxValue = SCALE_MAX;
const gridLevels = d3.range(SCALE_MIN + RING_STEP, SCALE_MAX + RING_STEP / 2, RING_STEP);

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

// Data fills first, so rings and spokes stay equally visible inside and outside them
const radarLine = d3.line().defined((d) => d[0] != null).x((d) => d[0]).y((d) => d[1]).curve(d3.curveLinearClosed);
const vertex = (i, v) => (v == null ? [null, null] : point(i, v));
const outlinePath = (d) => radarLine(d.values.map((v, i) => vertex(i, v)));

svg.selectAll(".fill")
  .data(series)
  .join("path")
  .attr("class", "fill")
  .attr("d", outlinePath)
  .attr("fill", (d) => color(d.name))
  .attr("fill-opacity", 0.25);

// Grid: concentric polygons, all rings equally strong, drawn over the fills
svg.selectAll(".grid-ring")
  .data(gridLevels)
  .join("polygon")
  .attr("class", "grid-ring")
  .attr("points", (level) => categories.map((_, i) => point(i, level).join(",")).join(" "))
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-opacity", 0.55);

// Spokes
svg.selectAll(".spoke")
  .data(categories)
  .join("line")
  .attr("class", "spoke")
  .attr("x1", cx).attr("y1", cy)
  .attr("x2", (_, i) => point(i, maxValue)[0])
  .attr("y2", (_, i) => point(i, maxValue)[1])
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.55)
  .attr("stroke-width", 1.5);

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

// Outlines + point markers
const seriesGroups = svg.selectAll(".series-group")
  .data(series)
  .join("g")
  .attr("class", "series-group");

seriesGroups.append("path")
  .attr("d", outlinePath)
  .attr("fill", "none")
  .attr("stroke", (d) => color(d.name))
  .attr("stroke-width", 3);

seriesGroups.selectAll("circle")
  .data((d) => d.values.flatMap((v, i) => (v == null ? [] : [{ x: point(i, v)[0], y: point(i, v)[1], name: d.name, axis: categories[i], value: v }])))
  .join("circle")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", 5)
  .attr("fill", (d) => color(d.name))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((d) => `${d.name} · ${d.axis}: ${d.value.toFixed(1)} of ${SCALE_MAX}`);

// Ring values: on each ring, in the gap between the last and the first spoke
const gapAngle = angleFor(0) - angleSlice / 2;
const apothem = Math.cos(angleSlice / 2); // the gap bisector meets each ring polygon at its side's midpoint
svg.selectAll(".tick-label")
  .data(gridLevels)
  .join("text")
  .attr("class", "tick-label")
  .attr("x", (level) => cx + rScale(level) * apothem * Math.cos(gapAngle))
  .attr("y", (level) => cy + rScale(level) * apothem * Math.sin(gapAngle))
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 6)
  .attr("paint-order", "stroke")
  .style("font-size", "18px")
  .text((level) => level.toFixed(1));

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("radar-basic · javascript · d3 · anyplot.ai");

svg.append("text")
  .attr("x", width / 2).attr("y", 90)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "20px")
  .text(SUBTITLE);

// Legend
const legendY = height - 36;
const legendItemWidth = 260;
const legendStartX = width / 2 - (series.length * legendItemWidth) / 2;

const legendGroups = svg.selectAll(".legend-item")
  .data(series)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (_, i) => `translate(${legendStartX + i * legendItemWidth},0)`);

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
