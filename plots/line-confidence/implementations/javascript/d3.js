// anyplot.ai
// line-confidence: Line Plot with Confidence Interval
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 80, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: x
const UNITS = "Units Sold (forecast)"; // role: y
const LOWER = "Lower bound (90% interval)"; // role: y_lower
const UPPER = "Upper bound (90% interval)"; // role: y_upper

// Constants
const INTERVAL_LABEL = "90% Prediction Interval";

// Data: replace this block with your own records, one object per row
// Monthly demand forecast; a small fixed-seed LCG keeps the noise reproducible.
let seed = 42;
const data = Array.from({ length: 24 }, (_, i) => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  const noise = seed / 4294967296;
  const forecast = 480 + 9.5 * i + 40 * Math.sin((2 * Math.PI * i) / 12);
  const spread = Math.abs(25 + 2.2 * i + 30 * (noise - 0.5));
  return {
    [MONTH]: new Date(Date.UTC(2025, i, 1)).toISOString().slice(0, 10),
    [UNITS]: forecast,
    [LOWER]: forecast - spread,
    [UPPER]: forecast + spread,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[MONTH] != null && d[UNITS] != null && d[LOWER] != null && d[UPPER] != null);
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleUtc()
  .domain(d3.extent(rows, (d) => new Date(d[MONTH])))
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([d3.min(rows, (d) => d[LOWER]) - 20, d3.max(rows, (d) => d[UPPER]) + 20])
  .nice()
  .range([ih, 0]);

// Gridlines (y-axis only)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Confidence band: gradient fill (lighter to stronger left-to-right) makes the
// growing forecast uncertainty a visual cue, never dropping below alpha 0.2.
const bandGradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "band-gradient")
  .attr("gradientUnits", "userSpaceOnUse")
  .attr("x1", margin.left)
  .attr("x2", margin.left + iw)
  .attr("y1", 0)
  .attr("y2", 0);
bandGradient.append("stop").attr("offset", "0%").attr("stop-color", t.palette[0]).attr("stop-opacity", 0.2);
bandGradient.append("stop").attr("offset", "100%").attr("stop-color", t.palette[0]).attr("stop-opacity", 0.4);

const band = d3
  .area()
  .x((d) => x(new Date(d[MONTH])))
  .y0((d) => y(d[LOWER]))
  .y1((d) => y(d[UPPER]))
  .curve(d3.curveMonotoneX);

g.append("path").datum(rows).attr("d", band).attr("fill", "url(#band-gradient)").attr("stroke", "none");

// Central forecast line
const line = d3
  .line()
  .x((d) => x(new Date(d[MONTH])))
  .y((d) => y(d[UNITS]))
  .curve(d3.curveMonotoneX);

g.append("path")
  .datum(rows)
  .attr("d", line)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 4)
  .attr("stroke-linejoin", "round")
  .attr("stroke-linecap", "round");

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMonth.every(3)).tickFormat(d3.utcFormat("%b '%y")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat((d) => d3.format(",")(d)));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(MONTH);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(UNITS);

// Annotation: drawn only when the interval is wider at the end than at the start
const widthOf = (d) => d[UPPER] - d[LOWER];
if (rows.length > 5 && widthOf(rows[rows.length - 1]) > widthOf(rows[0])) {
  const target = rows[rows.length - 5];
  const annoX = x(new Date(target[MONTH]));
  const annoTopY = y(target[UPPER]);
  const labelY = annoTopY - 46;

  g.append("line")
    .attr("x1", annoX)
    .attr("y1", labelY + 14)
    .attr("x2", annoX)
    .attr("y2", annoTopY - 6)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "3,3");

  g.append("text")
    .attr("x", annoX)
    .attr("y", labelY)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .style("font-style", "italic")
    .text("Interval widens as the forecast horizon grows");
}

// Legend
const legend = svg.append("g").attr("transform", `translate(${margin.left + 10},${margin.top - 22})`);

legend.append("line").attr("x1", 0).attr("x2", 36).attr("y1", 0).attr("y2", 0).attr("stroke", t.palette[0]).attr("stroke-width", 4);
legend
  .append("text")
  .attr("x", 46)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Forecast");

legend
  .append("rect")
  .attr("x", 180)
  .attr("y", -9)
  .attr("width", 36)
  .attr("height", 18)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.3)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 1);
legend
  .append("text")
  .attr("x", 226)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(INTERVAL_LABEL);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "40px")
  .style("font-weight", "600")
  .text("line-confidence · javascript · d3 · anyplot.ai");
