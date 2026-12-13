// anyplot.ai
// radar-multi: Multi-Series Radar Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-20

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const CATEGORY = "Criterion"; // role: category
const VALUE = "Score (0–100)"; // role: value
const SERIES = "Headphone model"; // role: series

// Data: wireless headphone models scored 0-100 across shared review criteria
const scores = {
  "Aria Pro": [88, 76, 82, 91, 79, 62],
  "Sonic Wave": [72, 94, 68, 58, 71, 85],
  "Bass Nova": [65, 60, 90, 74, 88, 70],
};
const criteria = ["Sound Quality", "Battery Life", "Comfort", "Noise Cancel.", "Build Quality", "Value"];
const data = Object.entries(scores).flatMap(([model, values]) =>
  criteria.map((c, i) => ({ [SERIES]: model, [CATEGORY]: c, [VALUE]: values[i] }))
);

// Plot: reads only data and the constants above
const axes = Array.from(new Set(data.map((d) => d[CATEGORY])));
const seriesNames = Array.from(new Set(data.map((d) => d[SERIES])));
const series = seriesNames.map((name) => ({
  name,
  values: axes.map((a) => {
    const row = data.find((d) => d[SERIES] === name && d[CATEGORY] === a);
    return row ? row[VALUE] : null;
  }),
}));

const n = axes.length;
const angleSlice = (2 * Math.PI) / n;
const maxValue = Math.ceil(d3.max(data, (d) => d[VALUE]) / 20) * 20;
const levels = d3.range(20, maxValue + 1, 20);

// --- Layout -------------------------------------------------------------
const cx = width / 2;
const cy = height / 2;
const radius = Math.min(width, height) / 2 - 180;

const radiusScale = d3.scaleLinear().domain([0, maxValue]).range([0, radius]);
const color = d3.scaleOrdinal().domain(seriesNames).range(t.palette);

// Emphasize the highest-scoring series as a visual focal point among the
// overlapping polygons, computed from the data rather than hardcoded.
const topSeriesName = series.reduce((top, s) =>
  d3.mean(s.values) > d3.mean(top.values) ? s : top
).name;

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Grid: concentric level circles + radial spokes ------------------------
const gridGroup = g.append("g");
gridGroup
  .selectAll("circle")
  .data(levels)
  .join("circle")
  .attr("r", (d) => radiusScale(d))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

const axisAngle = (i) => i * angleSlice - Math.PI / 2;

// Place gridline value labels in the gap between the last and first axis
// spokes, well clear of any axis's data markers regardless of data values.
const levelLabelAngle = axisAngle(0) - angleSlice / 2;
const levelLabelCos = Math.cos(levelLabelAngle);
const levelLabelSin = Math.sin(levelLabelAngle);

gridGroup
  .selectAll(".level-label")
  .data(levels)
  .join("text")
  .attr("class", "level-label")
  .attr("x", (d) => (radiusScale(d) + 6) * levelLabelCos)
  .attr("y", (d) => (radiusScale(d) + 6) * levelLabelSin)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d);

g.append("text")
  .attr("class", "level-caption")
  .attr("x", (radius + 24) * levelLabelCos)
  .attr("y", (radius + 24) * levelLabelSin)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-style", "italic")
  .text(VALUE);

g.append("g")
  .selectAll("line")
  .data(axes)
  .join("line")
  .attr("x1", 0)
  .attr("y1", 0)
  .attr("x2", (d, i) => radiusScale(maxValue) * Math.cos(axisAngle(i)))
  .attr("y2", (d, i) => radiusScale(maxValue) * Math.sin(axisAngle(i)))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Axis labels --------------------------------------------------------
const labelRadius = radius + 34;
g.append("g")
  .selectAll("text")
  .data(axes)
  .join("text")
  .attr("x", (d, i) => labelRadius * Math.cos(axisAngle(i)))
  .attr("y", (d, i) => labelRadius * Math.sin(axisAngle(i)))
  .attr("text-anchor", (d, i) => {
    const c = Math.cos(axisAngle(i));
    if (c > 0.15) return "start";
    if (c < -0.15) return "end";
    return "middle";
  })
  .attr("dominant-baseline", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "500")
  .text((d) => d);

// --- Data polygons --------------------------------------------------------
const radarLine = d3
  .lineRadial()
  .defined((d) => d != null)
  .angle((d, i) => i * angleSlice)
  .radius((d) => radiusScale(d))
  .curve(d3.curveLinearClosed);

const seriesGroup = g.append("g");

seriesGroup
  .selectAll(".radar-area")
  .data(series)
  .join("path")
  .attr("class", "radar-area")
  .attr("d", (d) => radarLine(d.values))
  .attr("fill", (d) => color(d.name))
  .attr("fill-opacity", (d) => (d.name === topSeriesName ? 0.3 : 0.18))
  .attr("stroke", (d) => color(d.name))
  .attr("stroke-width", (d) => (d.name === topSeriesName ? 4 : 2.5))
  .attr("stroke-linejoin", "round");

seriesGroup
  .selectAll(".radar-dots")
  .data(series)
  .join("g")
  .attr("class", "radar-dots")
  .attr("fill", (d) => color(d.name))
  .each(function (d) {
    d3.select(this)
      .selectAll("circle")
      .data(d.values.map((v, i) => ({ v, i })).filter((p) => p.v != null))
      .join("circle")
      .attr("cx", (p) => radiusScale(p.v) * Math.cos(axisAngle(p.i)))
      .attr("cy", (p) => radiusScale(p.v) * Math.sin(axisAngle(p.i)))
      .attr("r", d.name === topSeriesName ? 7 : 5.5)
      .attr("stroke", t.pageBg)
      .attr("stroke-width", 1.5);
  });

// Level labels sit above the polygons, with a page-colored halo so crossing edges never cut a digit
gridGroup
  .selectAll(".level-label")
  .attr("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("stroke-linejoin", "round")
  .each(function () {
    g.node().appendChild(this);
  });

// --- Legend -----------------------------------------------------------------
const legendItemWidth = 190;
const legendWidth = series.length * legendItemWidth;
const legend = svg
  .append("g")
  .attr("transform", `translate(${cx - legendWidth / 2},${height - 56})`);

const legendItems = legend
  .selectAll(".legend-item")
  .data(series)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (d, i) => `translate(${i * legendItemWidth},0)`);

legendItems
  .append("rect")
  .attr("width", 18)
  .attr("height", 18)
  .attr("y", -14)
  .attr("rx", 3)
  .attr("fill", (d) => color(d.name));

legendItems
  .append("text")
  .attr("x", 26)
  .attr("y", 0)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text((d) => d.name);

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("radar-multi · javascript · d3 · anyplot.ai");
