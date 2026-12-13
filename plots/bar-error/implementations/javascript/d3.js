// anyplot.ai
// bar-error: Bar Chart with Error Bars
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-09-27

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 60, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const TREATMENT = "Annealing Treatment"; // role: category
const STRENGTH = "Tensile Strength (MPa)"; // role: value
const SD = "Standard deviation (MPa)"; // role: error

// Data: mean tensile strength of alloy samples per annealing treatment,
// with the standard deviation as the symmetric error range
const data = [
  { [TREATMENT]: "Untreated", [STRENGTH]: 312, [SD]: 18 },
  { [TREATMENT]: "200°C", [STRENGTH]: 348, [SD]: 14 },
  { [TREATMENT]: "400°C", [STRENGTH]: 401, [SD]: 21 },
  { [TREATMENT]: "600°C", [STRENGTH]: 372, [SD]: 26 },
  { [TREATMENT]: "800°C", [STRENGTH]: 289, [SD]: 33 },
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleBand()
  .domain(new Set(data.map((d) => d[TREATMENT])))
  .range([0, iw])
  .padding(0.35);
const yMax = d3.max(data, (d) => d[STRENGTH] + d[SD]) * 1.08;
const y = d3.scaleLinear().domain([0, yMax]).nice().range([ih, 0]);

// Y axis; its ticks extend across the plot as the gridlines, drawn behind the bars
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickPadding(12).tickSizeOuter(0));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
yAxis.selectAll(".tick line").attr("stroke", t.grid).attr("stroke-width", 1);
yAxis.select(".domain").attr("stroke", t.inkSoft);

// Bars
g.selectAll(".bar")
  .data(data.filter((d) => d[STRENGTH] != null && d[SD] != null))
  .join("rect")
  .attr("class", "bar")
  .attr("x", (d) => x(d[TREATMENT]))
  .attr("y", (d) => y(d[STRENGTH]))
  .attr("width", x.bandwidth())
  .attr("height", (d) => ih - y(d[STRENGTH]))
  .attr("fill", t.palette[0])
  .attr("rx", 4);

// Error bars: one d3.line() path per bar; .defined() gaps split it into
// top cap, stem and bottom cap
const capWidth = Math.min(x.bandwidth() * 0.4, 36);
const errorLine = d3
  .line()
  .defined((p) => p !== null)
  .x((p) => p.x)
  .y((p) => p.y);

g.selectAll(".error")
  .data(data.filter((d) => d[STRENGTH] != null && d[SD] != null))
  .join("path")
  .attr("class", "error")
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2.5)
  .attr("d", (d) => {
    const cx = x(d[TREATMENT]) + x.bandwidth() / 2;
    const top = y(d[STRENGTH] + d[SD]);
    const bottom = y(d[STRENGTH] - d[SD]);
    return errorLine([
      { x: cx - capWidth / 2, y: top },
      { x: cx + capWidth / 2, y: top },
      null,
      { x: cx, y: top },
      { x: cx, y: bottom },
      null,
      { x: cx - capWidth / 2, y: bottom },
      { x: cx + capWidth / 2, y: bottom },
    ]);
  });

// X axis
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).tickSizeOuter(0));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
xAxis.selectAll(".tick line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(TREATMENT);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(STRENGTH);

// Annotation explaining the error bars
g.append("text")
  .attr("x", iw)
  .attr("y", -18)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text("Error bars: ±1 SD (n = 20 samples per group)");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "36px")
  .style("font-weight", "600")
  .text("bar-error · javascript · d3 · anyplot.ai");
