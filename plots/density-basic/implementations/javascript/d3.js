// anyplot.ai
// density-basic: Basic Density Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 70, bottom: 100, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Seeded generator so the sample is the same on every render
function lcg(seed) {
  let state = seed % 2147483647;
  if (state <= 0) state += 2147483646;
  return function () {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
}

// Columns: set these to your data's column names
const FINISH_TIME = "Marathon Finish Time (minutes)"; // role: values

// Data: marathon finish times of competitive and recreational runners; replace with your own records
const rand = lcg(42);
const randomNormal = (mean, sd) => {
  const u1 = rand();
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
};
const data = Array.from({ length: 600 }, () => {
  const isCompetitive = rand() < 0.3;
  const time = isCompetitive ? randomNormal(195, 15) : randomNormal(258, 32);
  return { [FINISH_TIME]: Math.max(120, time) };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[FINISH_TIME]).filter((v) => v != null);

// Kernel density estimate (Gaussian kernel, Silverman bandwidth)
const bandwidth = 1.06 * d3.deviation(values) * Math.pow(values.length, -1 / 5);
const kernel = (v) => Math.exp(-0.5 * (v / bandwidth) ** 2) / (bandwidth * Math.sqrt(2 * Math.PI));
const domainMin = d3.min(values) - 3 * bandwidth;
const domainMax = d3.max(values) + 3 * bandwidth;
const grid = d3.range(domainMin, domainMax, (domainMax - domainMin) / 400);
const density = grid.map((xv) => [xv, d3.mean(values, (v) => kernel(xv - v))]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain([domainMin, domainMax]).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(density, (d) => d[1]) * 1.15])
  .range([ih, 0]);

// Y grid (subtle, y-axis only)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .call((sel) => sel.selectAll("line").attr("stroke", t.grid).attr("stroke-opacity", 0.6));

// Area with a vertical gradient (denser near the curve, fading toward the baseline) + line
const gradientId = "density-fill-gradient";
svg
  .append("defs")
  .append("linearGradient")
  .attr("id", gradientId)
  .attr("x1", "0%")
  .attr("y1", "0%")
  .attr("x2", "0%")
  .attr("y2", "100%")
  .call((grad) => {
    grad.append("stop").attr("offset", "0%").attr("stop-color", t.palette[0]).attr("stop-opacity", 0.45);
    grad.append("stop").attr("offset", "100%").attr("stop-color", t.palette[0]).attr("stop-opacity", 0.05);
  });

const area = d3
  .area()
  .x((d) => x(d[0]))
  .y0(ih)
  .y1((d) => y(d[1]));

const line = d3
  .line()
  .x((d) => x(d[0]))
  .y((d) => y(d[1]));

g.append("path").datum(density).attr("d", area).attr("fill", `url(#${gradientId})`);
g.append("path")
  .datum(density)
  .attr("d", line)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3);

// Rug plot: individual observations along the baseline
g.append("g")
  .selectAll("line")
  .data(values)
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", ih)
  .attr("y2", ih - 12)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 1.4)
  .attr("stroke-opacity", 0.5);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(5).tickFormat(d3.format(".3f")));
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.inkSoft);
  axis.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(FINISH_TIME);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Density");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("density-basic · javascript · d3 · anyplot.ai");
