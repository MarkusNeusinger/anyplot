// anyplot.ai
// errorbar-basic: Basic Error Bar Plot
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-06-30

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 85, right: 55, bottom: 95, left: 105 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const TREATMENT = "Fertilizer Treatment";  // role: x
const YIELD = "Crop Yield (t/ha)";  // role: y
const SD = "Standard Deviation (t/ha)";  // role: error

// Data: crop yield by fertilizer treatment, field trial with n=20 plots per group
const data = [
  { [TREATMENT]: "Control",    [YIELD]: 3.2, [SD]: 0.38 },
  { [TREATMENT]: "Nitrogen",   [YIELD]: 4.8, [SD]: 0.52 },
  { [TREATMENT]: "Phosphorus", [YIELD]: 4.1, [SD]: 0.45 },
  { [TREATMENT]: "Potassium",  [YIELD]: 3.9, [SD]: 0.41 },
  { [TREATMENT]: "NPK",        [YIELD]: 5.7, [SD]: 0.61 },
  { [TREATMENT]: "Organic",    [YIELD]: 4.4, [SD]: 0.49 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[YIELD] != null);
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Ordinal color scale: each treatment takes its Imprint palette position
const color = d3.scaleOrdinal()
  .domain(new Set(rows.map((d) => d[TREATMENT])))
  .range(t.palette);

// Scales
const x = d3.scaleBand()
  .domain(color.domain())
  .range([0, iw])
  .padding(0.35);

const lo = d3.min(rows, (d) => d[YIELD] - d[SD]);
const hi = d3.max(rows, (d) => d[YIELD] + d[SD]);
const y = d3.scaleLinear()
  .domain([lo - (hi - lo) * 0.1, hi + (hi - lo) * 0.08])
  .nice()
  .range([ih, 0]);

const cx = (d) => x(d[TREATMENT]) + x.bandwidth() / 2;
const capHalf = x.bandwidth() * 0.22;

// Horizontal gridlines (y-axis only)
const gridG = g.append("g").attr("class", "grid");
gridG.call(d3.axisLeft(y).tickSize(-iw).tickFormat("").ticks(7));
gridG.selectAll("line").attr("stroke", t.grid).attr("stroke-width", 1);
gridG.select(".domain").remove();

// Axes
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSizeOuter(0));

const yAxis = g.append("g")
  .call(d3.axisLeft(y).ticks(7).tickFormat((d) => d.toFixed(1)).tickSizeOuter(0));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Error bar stems
g.selectAll(".errbar").data(rows).join("line")
  .attr("class", "errbar")
  .attr("x1", cx).attr("x2", cx)
  .attr("y1", (d) => y(d[YIELD] - d[SD]))
  .attr("y2", (d) => y(d[YIELD] + d[SD]))
  .attr("stroke", (d) => color(d[TREATMENT]))
  .attr("stroke-width", 2.5);

// Upper caps
g.selectAll(".cap-top").data(rows).join("line")
  .attr("class", "cap-top")
  .attr("x1", (d) => cx(d) - capHalf).attr("x2", (d) => cx(d) + capHalf)
  .attr("y1", (d) => y(d[YIELD] + d[SD])).attr("y2", (d) => y(d[YIELD] + d[SD]))
  .attr("stroke", (d) => color(d[TREATMENT])).attr("stroke-width", 2.5);

// Lower caps
g.selectAll(".cap-bot").data(rows).join("line")
  .attr("class", "cap-bot")
  .attr("x1", (d) => cx(d) - capHalf).attr("x2", (d) => cx(d) + capHalf)
  .attr("y1", (d) => y(d[YIELD] - d[SD])).attr("y2", (d) => y(d[YIELD] - d[SD]))
  .attr("stroke", (d) => color(d[TREATMENT])).attr("stroke-width", 2.5);

// Mean markers, drawn on top of the stems
g.selectAll("circle").data(rows).join("circle")
  .attr("cx", cx)
  .attr("cy", (d) => y(d[YIELD]))
  .attr("r", 9)
  .attr("fill", (d) => color(d[TREATMENT]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// Mean value labels beside each marker, clear of the stem
g.selectAll(".mean-val").data(rows).join("text")
  .attr("class", "mean-val")
  .attr("x", (d) => cx(d) + 20)
  .attr("y", (d) => y(d[YIELD]) + 5)
  .attr("text-anchor", "start")
  .attr("fill", (d) => color(d[TREATMENT]))
  .style("font-size", "14px")
  .style("font-weight", "500")
  .text((d) => d[YIELD].toFixed(1));

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(TREATMENT);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -75)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(YIELD);

// Title
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("errorbar-basic · javascript · d3 · anyplot.ai");
