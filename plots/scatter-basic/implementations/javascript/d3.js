// anyplot.ai
// scatter-basic: Basic Scatter Plot
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Updated: 2026-06-25

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 60, bottom: 100, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const SPEND = "Marketing Spend ($K)"; // role: x
const SALES = "Sales Revenue ($M)"; // role: y

// Seeded generator: the browser has no seeded RNG
let seed = 42;
function lcgRand() {
  seed = (1664525 * seed + 1013904223) >>> 0;
  return seed / 4294967296;
}
function lcgRandn() {
  const u1 = lcgRand() + 1e-10;
  const u2 = lcgRand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 100 }, () => {
  const spend = 10 + lcgRand() * 140;
  const sales = Math.max(0.3, 0.8 + spend * 0.035 + lcgRandn() * 1.2);
  return { [SPEND]: spend, [SALES]: sales };
});

// Plot: reads only data and the constants above
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const rows = data.filter((d) => d[SPEND] != null && d[SALES] != null);
const x = d3.scaleLinear()
  .domain([0, d3.max(rows, (d) => d[SPEND]) * 1.04]).nice().range([0, iw]);
const y = d3.scaleLinear()
  .domain([0, d3.max(rows, (d) => d[SALES]) * 1.04]).nice().range([ih, 0]);

// Grid lines (both axes, no domain line)
g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickSize(-ih).tickFormat(""))
  .call((ax) => ax.select(".domain").remove())
  .call((ax) => ax.selectAll("line").attr("stroke", t.grid));

g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((ax) => ax.select(".domain").remove())
  .call((ax) => ax.selectAll("line").attr("stroke", t.grid));

// Scatter markers
g.selectAll("circle").data(rows).join("circle")
  .attr("cx", (d) => x(d[SPEND]))
  .attr("cy", (d) => y(d[SALES]))
  .attr("r", 7)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.7)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Axes
g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat((d) => `${d}K`))
  .call((ax) => ax.select(".domain").remove())
  .call((ax) => ax.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "15px"))
  .call((ax) => ax.selectAll(".tick line").remove());

g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickFormat((d) => `$${d.toFixed(1)}M`))
  .call((ax) => ax.select(".domain").remove())
  .call((ax) => ax.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "15px"))
  .call((ax) => ax.selectAll(".tick line").remove());

// Axis labels
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 18)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft)
  .style("font-size", "22px").text(SPEND);

svg.append("text")
  .attr("transform", `translate(33,${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft)
  .style("font-size", "22px").text(SALES);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "28px").style("font-weight", "600")
  .text("scatter-basic · javascript · d3 · anyplot.ai");
