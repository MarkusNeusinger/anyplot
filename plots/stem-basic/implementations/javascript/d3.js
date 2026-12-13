// anyplot.ai
// stem-basic: Basic Stem Plot
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const SAMPLE = "Sample Index (n)"; // role: x
const AMPLITUDE = "Amplitude"; // role: y

// Data: discrete-time impulse response of a damped oscillator, h[n] = e^(-0.15n) * cos(0.5n)
const data = Array.from({ length: 40 }, (_, n) => ({
  [SAMPLE]: n,
  [AMPLITUDE]: Math.exp(-0.15 * n) * Math.cos(0.5 * n),
}));

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleLinear()
  .domain([d3.min(data, (d) => d[SAMPLE]) - 1, d3.max(data, (d) => d[SAMPLE]) + 1])
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain(d3.extent(data, (d) => d[AMPLITUDE]))
  .nice()
  .range([ih, 0]);

// Baseline (y = 0)
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", y(0))
  .attr("y2", y(0))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

// Stems
const valid = data.filter((d) => d[AMPLITUDE] != null);
g.selectAll(".stem")
  .data(valid)
  .join("line")
  .attr("class", "stem")
  .attr("x1", (d) => x(d[SAMPLE]))
  .attr("x2", (d) => x(d[SAMPLE]))
  .attr("y1", y(0))
  .attr("y2", (d) => y(d[AMPLITUDE]))
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5);

// Markers
g.selectAll(".marker")
  .data(valid)
  .join("circle")
  .attr("class", "marker")
  .attr("cx", (d) => x(d[SAMPLE]))
  .attr("cy", (d) => y(d[AMPLITUDE]))
  .attr("r", 8)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(10).tickFormat(d3.format("d")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(8));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(SAMPLE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(AMPLITUDE);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("stem-basic · javascript · d3 · anyplot.ai");
