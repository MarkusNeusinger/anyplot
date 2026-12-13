// anyplot.ai
// line-styled: Styled Line Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 220, bottom: 80, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: x
const REGIONS = ["North America", "Europe", "Asia-Pacific", "Latin America"];  // role: y_

// Fixed-seed LCG — the browser has no seeded RNG.
let seed = 42;
function rand() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}

// Data: replace this block with your own records, one object per row
const params = [
  { start: 82, drift: 0.55, noise: 2.2 },
  { start: 68, drift: 0.35, noise: 2.0 },
  { start: 45, drift: 0.9, noise: 2.6 },
  { start: 30, drift: 0.4, noise: 1.6 },
];
const levels = params.map((s) => {
  let value = s.start;
  return d3.range(36).map(() => (value = Math.max(5, value + s.drift + (rand() - 0.5) * s.noise)));
});
const data = d3.range(36).map((i) => ({
  [MONTH]: i,
  ...Object.fromEntries(REGIONS.map((name, k) => [name, levels[k][i]])),
}));

// Plot: reads only data and the constants above
// Line styles in series order: solid, dashed, dotted, dash-dot (cycled for more series)
const dashes = [null, "8,6", "1,7", "10,5,3,5"];
const VOLUME = "Shipment Volume (thousand units)";
const names = REGIONS;
const seriesList = names.map((name, i) => ({
  name,
  dash: dashes[i % dashes.length],
  points: data
    .filter((d) => Number.isFinite(d[name]) && Number.isFinite(d[MONTH]))
    .map((d) => ({ [MONTH]: d[MONTH], [VOLUME]: d[name] }))
    .sort((a, b) => a[MONTH] - b[MONTH]),
}));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain(d3.extent(data, (d) => d[MONTH])).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(seriesList, (s) => d3.max(s.points, (p) => p[VOLUME]))])
  .nice()
  .range([ih, 0]);

// Gridlines (y-axis only, subtle)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .ticks(9)
      .tickFormat((d) => `M${d}`),
  );
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(d3.format(",.0f")));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(MONTH);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -62)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(VOLUME);

// Lines — distinguished by style, not just color
const color = d3.scaleOrdinal().domain(names).range(t.palette);
const line = d3
  .line()
  .x((d) => x(d[MONTH]))
  .y((d) => y(d[VOLUME]))
  .curve(d3.curveMonotoneX);

g.selectAll(".series-line")
  .data(seriesList)
  .join("path")
  .attr("class", "series-line")
  .attr("fill", "none")
  .attr("stroke", (d) => color(d.name))
  .attr("stroke-width", 3.5)
  .attr("stroke-dasharray", (d) => d.dash)
  .attr("stroke-linecap", "round")
  .attr("d", (d) => line(d.points));

// Data-driven focal annotation: the series that grew fastest relative to its own start
const relativeGrowth = (s) => (s.points[s.points.length - 1][VOLUME] - s.points[0][VOLUME]) / s.points[0][VOLUME];
const focalSeries = d3.greatest(seriesList, relativeGrowth);
const focalEnd = focalSeries.points[focalSeries.points.length - 1];
const focalColor = color(focalSeries.name);

// Soft halo behind the focal line only; the stroke width of the lines stays equal
g.insert("path", ".series-line")
  .attr("fill", "none")
  .attr("stroke", focalColor)
  .attr("stroke-opacity", 0.18)
  .attr("stroke-width", 11)
  .attr("d", line(focalSeries.points));

g.append("circle")
  .attr("cx", x(focalEnd[MONTH]))
  .attr("cy", y(focalEnd[VOLUME]))
  .attr("r", 5)
  .attr("fill", focalColor);

// Callout sits in the open band below the focal endpoint, so its short leader crosses no other line
const lowerEnds = seriesList
  .map((s) => s.points[s.points.length - 1][VOLUME])
  .filter((v) => v < focalEnd[VOLUME]);
const calloutY = y((focalEnd[VOLUME] + (d3.max(lowerEnds) ?? 0)) / 2);
g.append("line")
  .attr("x1", x(focalEnd[MONTH]))
  .attr("y1", y(focalEnd[VOLUME]) + 12)
  .attr("x2", x(focalEnd[MONTH]))
  .attr("y2", calloutY - 22)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "2,3");

g.append("text")
  .attr("x", x(focalEnd[MONTH]))
  .attr("y", calloutY)
  .attr("text-anchor", "end")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(`Fastest growth: ${focalSeries.name} +${Math.round(relativeGrowth(focalSeries) * 100)}%`);

// Legend (style + color mapping)
const legend = svg
  .append("g")
  .attr("transform", `translate(${margin.left + iw + 40},${margin.top + 20})`);

const legendRows = legend
  .selectAll(".legend-row")
  .data(seriesList)
  .join("g")
  .attr("class", "legend-row")
  .attr("transform", (d, i) => `translate(0,${i * 44})`);

legendRows
  .append("line")
  .attr("x1", 0)
  .attr("x2", 40)
  .attr("y1", 0)
  .attr("y2", 0)
  .attr("stroke", (d) => color(d.name))
  .attr("stroke-width", 3.5)
  .attr("stroke-dasharray", (d) => d.dash)
  .attr("stroke-linecap", "round");

legendRows
  .append("text")
  .attr("x", 52)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d.name);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("line-styled · javascript · d3 · anyplot.ai");
