// anyplot.ai
// strip-basic: Basic Strip Plot
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Seeded generator: the browser has no seeded RNG
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}

// Columns: set these to your data's column names
const BATCH = "Production Batch"; // role: category
const DIAMETER = "Shaft Diameter (mm)"; // role: value

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const batches = [
  { name: "Batch 1", mean: 12.0, std: 0.04 },
  { name: "Batch 2", mean: 12.02, std: 0.05 },
  { name: "Batch 3", mean: 11.97, std: 0.09 },
  { name: "Batch 4", mean: 12.01, std: 0.03 },
];
const data = batches.flatMap((b) =>
  Array.from({ length: 60 }, () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    return { [BATCH]: b.name, [DIAMETER]: b.mean + z * b.std };
  }),
);

// Plot: reads only data and the constants above
const margin = { top: 120, right: 60, bottom: 110, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleBand()
  .domain(new Set(data.map((d) => d[BATCH])))
  .range([0, iw])
  .padding(0.4);
const y = d3
  .scaleLinear()
  .domain(d3.extent(data, (d) => d[DIAMETER]))
  .nice()
  .range([ih, 0]);
const color = d3.scaleOrdinal().domain(x.domain()).range(t.palette);

// Gridlines (value axis only)
const grid = g.append("g").call(d3.axisLeft(y).tickSize(-iw).tickFormat(""));
grid.select(".domain").remove();
grid.selectAll("line").attr("stroke", t.grid);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat(d3.format(".2f")).tickSizeOuter(0));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Jittered points: random sideways offset, true value stays on y
const jitterRand = makeLcg(7);
const jitterWidth = x.bandwidth() * 0.5;
g.selectAll("circle")
  .data(data.filter((d) => d[DIAMETER] != null))
  .join("circle")
  .attr("cx", (d) => x(d[BATCH]) + x.bandwidth() / 2 + (jitterRand() - 0.5) * jitterWidth)
  .attr("cy", (d) => y(d[DIAMETER]))
  .attr("r", 4.5)
  .attr("fill", (d) => color(d[BATCH]))
  .attr("fill-opacity", 0.55)
  .attr("stroke", (d) => color(d[BATCH]))
  .attr("stroke-opacity", 0.9)
  .attr("stroke-width", 0.8);

// Per-batch mean lines
for (const [name, mean] of d3.rollup(
  data.filter((d) => d[DIAMETER] != null),
  (v) => d3.mean(v, (d) => d[DIAMETER]),
  (d) => d[BATCH],
)) {
  g.append("line")
    .attr("x1", x(name) + x.bandwidth() * 0.08)
    .attr("x2", x(name) + x.bandwidth() * 0.92)
    .attr("y1", y(mean))
    .attr("y2", y(mean))
    .attr("stroke", t.ink)
    .attr("stroke-width", 2)
    .attr("stroke-dasharray", "6,4")
    .attr("opacity", 0.85);
}

g.append("text")
  .attr("x", 0)
  .attr("y", -16)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .style("font-style", "italic")
  .text("Dashed line = batch mean");

// Axis titles
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(BATCH);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -90)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(DIAMETER);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("strip-basic · javascript · d3 · anyplot.ai");
