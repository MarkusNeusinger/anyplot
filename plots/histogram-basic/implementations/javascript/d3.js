// anyplot.ai
// histogram-basic: Basic Histogram
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 60, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const STRENGTH = "Shear Strength (N)"; // role: values

// Seeded generator: the browser has no seeded RNG
let seed = 42;
function lcg() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function gaussian() {
  const u1 = 1 - lcg();
  const u2 = lcg();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Data: bolt shear-strength measurements (N), quality-control sample with a
// slight right skew from occasional over-torqued fasteners
const data = Array.from({ length: 420 }, () => {
  const base = 820 + gaussian() * 45;
  const skewBump = lcg() < 0.12 ? lcg() * 90 : 0;
  return { [STRENGTH]: base + skewBump };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[STRENGTH]).filter((v) => v != null);
// Bin edges sit on whole multiples of the width, so the first and last bins
// are as wide as every other bin and the axis covers them completely
const BIN_WIDTH = 10;
const lo = Math.floor(d3.min(values) / BIN_WIDTH) * BIN_WIDTH;
const hi = Math.max(Math.ceil(d3.max(values) / BIN_WIDTH) * BIN_WIDTH, lo + BIN_WIDTH);
const bins = d3
  .bin()
  .domain([lo, hi])
  .thresholds(d3.range(lo + BIN_WIDTH, hi, BIN_WIDTH))(values);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain([lo, hi]).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(bins, (d) => d.length)])
  .nice()
  .range([ih, 0]);

// Gridlines (y-axis only)
g.append("g")
  .selectAll("line")
  .data(y.ticks(6))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Bars: contiguous bins, thin page-colored edges keep them distinguishable
const bars = g
  .selectAll("rect.bar")
  .data(bins)
  .join("rect")
  .attr("class", "bar")
  .attr("x", (d) => x(d.x0))
  .attr("y", (d) => y(d.length))
  .attr("width", (d) => Math.max(0, x(d.x1) - x(d.x0)))
  .attr("height", (d) => ih - y(d.length))
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(d3.range(Math.ceil(lo / 50) * 50, hi + 1, 50)).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickSizeOuter(0));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("line").remove();
yAxis.selectAll("line").remove();

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(STRENGTH);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Number of Fasteners");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("histogram-basic · javascript · d3 · anyplot.ai");

// Hover tooltips (opacity 0 by default, revealed by mouse events in the HTML)
const tooltip = svg.append("g").style("opacity", 0).style("pointer-events", "none");
const tooltipRect = tooltip.append("rect").attr("fill", t.elevatedBg).attr("stroke", t.inkSoft).attr("rx", 4);
const tooltipText = tooltip.append("text").attr("fill", t.ink).style("font-size", "13px");

bars
  .on("mouseover", function (event, d) {
    tooltipText.text(`${Math.round(d.x0)}–${Math.round(d.x1)} N: ${d.length}`);
    const bbox = tooltipText.node().getBBox();
    tooltipRect.attr("width", bbox.width + 16).attr("height", bbox.height + 10);
    tooltipText.attr("x", 8).attr("y", bbox.height + 1);
    const [mx, my] = d3.pointer(event, svg.node());
    tooltip.attr("transform", `translate(${mx + 12},${my - bbox.height - 20})`);
    tooltip.style("opacity", 1);
  })
  .on("mouseout", () => tooltip.style("opacity", 0));
