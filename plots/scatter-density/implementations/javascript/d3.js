// anyplot.ai
// scatter-density: Scatter Plot Colored by Point Density
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 96, right: 190, bottom: 96, left: 104 };

// Columns: set these to your data's column names
const MEASURED = "Measured yield, combine monitor (t/ha)"; // role: x
const ESTIMATED = "Estimated yield, satellite model (t/ha)"; // role: y

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261223;
  const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const normal = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
  const rows = [];
  for (let i = 0; i < 3200; i++) {
    // Most wheat field zones yield 7-9 t/ha; a drought-hit share sits lower
    const measured = rand() < 0.8 ? 8.1 + 0.75 * normal() : 5.6 + 1.1 * normal();
    // The model tracks the monitor closely, except in cloud-contaminated scenes
    const error = rand() < 0.07 ? 1.6 * normal() : 0.35 * normal() - 0.1;
    rows.push({
      [MEASURED]: +Math.max(1.5, measured).toFixed(2),
      [ESTIMATED]: +Math.max(1.0, measured + error).toFixed(2),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const points = data.filter((d) => d[MEASURED] != null && d[ESTIMATED] != null);
const n = points.length;

// 2-D Gaussian KDE at every point, Scott's bandwidth per axis (scales both axes)
const hx = (d3.deviation(points, (d) => d[MEASURED]) || 1) * n ** (-1 / 6);
const hy = (d3.deviation(points, (d) => d[ESTIMATED]) || 1) * n ** (-1 / 6);
const norm = 1 / (2 * Math.PI * hx * hy);
for (const p of points) {
  let sum = 0;
  for (const q of points) {
    const dx = (p[MEASURED] - q[MEASURED]) / hx;
    const dy = (p[ESTIMATED] - q[ESTIMATED]) / hy;
    sum += Math.exp(-0.5 * (dx * dx + dy * dy));
  }
  p.density = sum * norm; // expected points per (unit x × unit y)
}
points.sort((a, b) => a.density - b.density); // sparse first, dense on top

// One shared scale with equal aspect: both axes hold yield in t/ha
const [lo, hi] = d3.extent(points.flatMap((d) => [d[MEASURED], d[ESTIMATED]]));
const pad = (hi - lo || 1) * 0.04;
const side = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);
const x = d3.scaleLinear().domain([lo - pad, hi + pad]).nice().range([0, side]);
const y = d3.scaleLinear().domain(x.domain()).range([side, 0]);

const [dMin, dMax] = d3.extent(points, (d) => d.density);
const color = d3.scaleLinear()
  .domain(t.seqMarks.map(([p]) => dMin + p * (dMax - dMin)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "Inter, system-ui, sans-serif");
const top = margin.top + (height - margin.top - margin.bottom - side) / 2;
const g = svg.append("g").attr("transform", `translate(${margin.left},${top})`);

// Grid
const ticks = x.ticks(8);
g.append("g").selectAll("line").data(ticks).join("line")
  .attr("x1", (v) => x(v)).attr("x2", (v) => x(v)).attr("y1", 0).attr("y2", side);
g.append("g").selectAll("line").data(ticks).join("line")
  .attr("y1", (v) => y(v)).attr("y2", (v) => y(v)).attr("x1", 0).attr("x2", side);
g.selectAll("line").attr("stroke", t.grid).attr("stroke-width", 1);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${side})`)
  .call(d3.axisBottom(x).tickValues(ticks).tickSize(0).tickPadding(12));
const yAxis = g.append("g").call(d3.axisLeft(y).tickValues(ticks).tickSize(0).tickPadding(12));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.select(".domain").attr("stroke", t.inkSoft);
}
g.append("text").attr("x", side / 2).attr("y", side + 64).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").text(MEASURED);
g.append("text").attr("transform", "rotate(-90)").attr("x", -side / 2).attr("y", -66)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "17px").text(ESTIMATED);

// 1:1 line
const [d0, d1] = x.domain();
g.append("line").attr("x1", x(d0)).attr("y1", y(d0)).attr("x2", x(d1)).attr("y2", y(d1))
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5).attr("stroke-dasharray", "7 5");
const labelX = x(d1) - 30;
const labelY = y(d1) + 50;
g.append("text").attr("x", labelX).attr("y", labelY).attr("text-anchor", "end")
  .attr("transform", `rotate(-45, ${labelX}, ${labelY})`)
  .attr("fill", t.inkSoft).style("font-size", "15px").style("font-style", "italic").text("1:1 line");

// Points, opaque and small, in order of rising density
g.append("g").selectAll("circle").data(points).join("circle")
  .attr("cx", (d) => x(d[MEASURED])).attr("cy", (d) => y(d[ESTIMATED]))
  .attr("r", 2.6).attr("fill", (d) => color(d.density));

// Color bar
const barH = side * 0.6;
const barX = side + 40;
const barY = (side - barH) / 2;
const gradient = svg.append("defs").append("linearGradient").attr("id", "density-ramp")
  .attr("x1", 0).attr("y1", 1).attr("x2", 0).attr("y2", 0);
gradient.selectAll("stop").data(t.seqMarks).join("stop")
  .attr("offset", ([p]) => p).attr("stop-color", ([, c]) => c);
g.append("rect").attr("x", barX).attr("y", barY).attr("width", 22).attr("height", barH)
  .attr("fill", "url(#density-ramp)");
const barScale = d3.scaleLinear().domain([dMin, dMax]).range([barY + barH, barY]);
const barAxis = g.append("g").attr("transform", `translate(${barX + 22},0)`)
  .call(d3.axisRight(barScale).ticks(6).tickSize(6).tickPadding(6));
barAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
barAxis.selectAll("line").attr("stroke", t.inkSoft);
barAxis.select(".domain").remove();
g.append("text").attr("transform", "rotate(-90)").attr("x", -(barY + barH / 2)).attr("y", barX + 96)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px")
  .text("Point density (2-D KDE, points per unit area)");

// Title
svg.append("text").attr("x", width / 2).attr("y", 52).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("scatter-density · javascript · d3 · anyplot.ai");
