// anyplot.ai
// pdp-basic: Partial Dependence Plot
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-18

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 70, bottom: 100, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const FEATURE = "Living Area (sq ft)"; // role: feature_values
const PDP = "Partial Dependence (Δ Predicted Price, $k)"; // role: partial_dependence
const CI_LOWER = "Lower bound"; // role: ci_lower
const CI_UPPER = "Upper bound"; // role: ci_upper

// Data: replace this block with your own records, one object per grid value
// PDP of house price on living area from a gradient boosting model.
const data = (() => {
  const xMin = 800;
  const xMax = 4000;
  const gridSize = 70;
  const grid = d3.range(gridSize).map((i) => xMin + (i / (gridSize - 1)) * (xMax - xMin));
  // Saturating price response with a mild boosting-style wiggle, then centered at zero.
  const raw = grid.map((x) => 165 * Math.log(x / xMin) + 4 * Math.sin((x - xMin) / 240));
  const baseline = d3.mean(raw);
  const centerX = (xMin + xMax) / 2;
  const halfRange = (xMax - xMin) / 2;
  return grid.map((x, i) => {
    // Lower and upper bound are the ends of the 95% confidence interval of the average prediction;
    // the band widens toward the sparser edges of the feature range.
    const halfWidth = 3 + 22 * Math.pow(Math.abs(x - centerX) / halfRange, 1.8);
    const pd = raw[i] - baseline;
    return { [FEATURE]: x, [PDP]: pd, [CI_LOWER]: pd - halfWidth, [CI_UPPER]: pd + halfWidth };
  });
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FEATURE] != null);
const [xMin, xMax] = d3.extent(rows, (d) => d[FEATURE]);
const x = d3.scaleLinear().domain([xMin, xMax]).range([0, iw]);
const yLow = d3.min(rows, (d) => d[CI_LOWER] ?? d[PDP]);
const yHigh = d3.max(rows, (d) => d[CI_UPPER] ?? d[PDP]);
const y = d3.scaleLinear().domain([Math.min(yLow, 0), Math.max(yHigh, 0)]).nice().range([ih, 0]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Zero reference line: the curve is centered, so zero marks "no effect vs. average"
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", y(0))
  .attr("y2", y(0))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,5");

// Confidence band, behind the curve
const band = rows.filter((d) => d[CI_LOWER] != null && d[CI_UPPER] != null);
const hasBand = rows.some((d) => d[CI_LOWER] != null && d[CI_UPPER] != null);
if (hasBand) {
  const area = d3
    .area()
    .x((d) => x(d[FEATURE]))
    .y0((d) => y(d[CI_LOWER]))
    .y1((d) => y(d[CI_UPPER]))
    .curve(d3.curveMonotoneX);
  g.append("path").datum(band).attr("d", area).attr("fill", t.palette[0]).attr("fill-opacity", 0.16);
}

// Partial dependence curve
const line = d3
  .line()
  .defined((d) => d[PDP] != null)
  .x((d) => x(d[FEATURE]))
  .y((d) => y(d[PDP]))
  .curve(d3.curveMonotoneX);
g.append("path")
  .datum(rows)
  .attr("d", line)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 4);

// Hover targets: transparent circles at each grid value carry the tooltip text
g.selectAll("circle.hover")
  .data(rows.filter((d) => d[PDP] != null))
  .join("circle")
  .attr("class", "hover")
  .attr("cx", (d) => x(d[FEATURE]))
  .attr("cy", (d) => y(d[PDP]))
  .attr("r", 14)
  .attr("fill", "transparent")
  .append("title")
  .text((d) => {
    const fmt = d3.format("+,.1f");
    const interval = d[CI_LOWER] != null && d[CI_UPPER] != null ? `\n95% CI: ${fmt(d[CI_LOWER])} to ${fmt(d[CI_UPPER])}` : "";
    return `${FEATURE}: ${d3.format(",.0f")(d[FEATURE])}\n${PDP}: ${fmt(d[PDP])}${interval}`;
  });

// Direct label for the shaded band (single series, so no legend)
if (hasBand) {
  const last = band[band.length - 1];
  g.append("text")
    .attr("x", iw)
    .attr("y", y(last[CI_UPPER]) - 18)
    .attr("text-anchor", "end")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text("95% confidence interval");
}

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickFormat(d3.format(",")));
const yAxis = g.append("g").call(
  d3
    .axisLeft(y)
    .ticks(6)
    .tickFormat((d) => (d > 0 ? "+" : "") + d3.format(",")(d))
);
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.grid);
  axis.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll(".tick line").attr("y2", 0);
yAxis.selectAll(".tick line").attr("x2", 0);

// Axis titles
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 58)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(FEATURE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(PDP);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("pdp-basic · javascript · d3 · anyplot.ai");
