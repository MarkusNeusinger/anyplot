// anyplot.ai
// ecdf-basic: Basic ECDF Plot
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-25

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 60, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Deterministic LCG: the browser has no seeded RNG
function makeLCG(seed) {
  let s = seed >>> 0;
  return () => { s = (Math.imul(1664525, s) + 1013904223) >>> 0; return s / 0x100000000; };
}

// Columns: set these to your data's column names
const DELIVERY = "Delivery time (days)";  // role: values

// Data: replace this block with your own records, one object per row
const rng = makeLCG(137);
const data = Array.from({ length: 160 }, () => {
  const u1 = Math.max(1e-12, rng());
  const u2 = rng();
  return { [DELIVERY]: 4.8 + 1.3 * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) };
});

// Plot: reads only data and the constants above
const sorted = data.map((d) => d[DELIVERY]).filter((v) => v != null).sort((a, b) => a - b);
const n = sorted.length;
const [vMin, vMax] = d3.extent(sorted);
const pad = (vMax - vMin) * 0.04;

// ECDF: starts at 0 left of the smallest value, steps by 1/n at each observation, ends at 1
const points = [
  { x: vMin - pad, y: 0 },
  ...sorted.map((v, i) => ({ x: v, y: (i + 1) / n })),
  { x: vMax + pad, y: 1 },
];

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain([vMin - pad, vMax + pad]).range([0, iw]);
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);

// Horizontal grid lines at every 25 %
g.selectAll(".hgrid").data([0, 0.25, 0.5, 0.75, 1]).join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => y(d)).attr("y2", (d) => y(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickSize(5));
const yAxis = g.append("g")
  .call(d3.axisLeft(y).tickValues([0, 0.25, 0.5, 0.75, 1]).tickFormat(d3.format(".0%")).tickSize(5));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Step line: curveStepAfter steps up AT each observation
const line = d3.line().x((d) => x(d.x)).y((d) => y(d.y)).curve(d3.curveStepAfter);
g.append("path").datum(points)
  .attr("fill", "none").attr("stroke", t.palette[0]).attr("stroke-width", 3.5)
  .attr("stroke-linejoin", "round").attr("d", line);

// Axis labels
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 24)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "20px")
  .text(DELIVERY);

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2)).attr("y", 28)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "20px")
  .text("Cumulative proportion");

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 44).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "24px").style("font-weight", "600")
  .text("ecdf-basic · javascript · d3 · anyplot.ai");
