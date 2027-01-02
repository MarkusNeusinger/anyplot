// anyplot.ai
// bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const PARAMETER = "Parameter";  // role: parameter
const LOW = "Low scenario NPV ($M)";  // role: low_value
const HIGH = "High scenario NPV ($M)";  // role: high_value
const BASE = "Base case NPV ($M)";  // role: base_value

// Data: NPV sensitivity of a capital project, values in $M
const data = [
  { [PARAMETER]: "Revenue Growth Rate", [LOW]: 5.5, [HIGH]: 15.0, [BASE]: 10.0 },
  { [PARAMETER]: "Discount Rate", [LOW]: 14.0, [HIGH]: 7.0, [BASE]: 10.0 },
  { [PARAMETER]: "Operating Costs", [LOW]: 13.5, [HIGH]: 7.0, [BASE]: 10.0 },
  { [PARAMETER]: "Market Size", [LOW]: 7.0, [HIGH]: 13.0, [BASE]: 10.0 },
  { [PARAMETER]: "Tax Rate", [LOW]: 12.5, [HIGH]: 8.5, [BASE]: 10.0 },
  { [PARAMETER]: "Material Costs", [LOW]: 12.0, [HIGH]: 8.5, [BASE]: 10.0 },
  { [PARAMETER]: "Labour Efficiency", [LOW]: 8.5, [HIGH]: 11.5, [BASE]: 10.0 },
  { [PARAMETER]: "Customer Retention", [LOW]: 9.0, [HIGH]: 11.0, [BASE]: 10.0 },
];

// Plot
// Sort by absolute range descending: widest bar at top (tornado shape)
const sorted = data.filter((d) => d[LOW] != null && d[HIGH] != null)
  .sort((a, b) => Math.abs(b[HIGH] - b[LOW]) - Math.abs(a[HIGH] - a[LOW]));

const BASE_NPV = d3.mean(sorted, (d) => d[BASE]);

const margin = { top: 110, right: 150, bottom: 100, left: 234 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container")
  .append("svg").attr("width", width).attr("height", height);
const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const xMin = Math.min(d3.min(sorted, (d) => d[LOW]), BASE_NPV) - 1.5;
const xMax = Math.max(d3.max(sorted, (d) => d[HIGH]), BASE_NPV) + 2;
const x = d3.scaleLinear().domain([xMin, xMax]).nice().range([0, iw]);
const y = d3.scaleBand()
  .domain(sorted.map((d) => d[PARAMETER]))
  .range([0, ih]).padding(0.38);
const bh = y.bandwidth();

// Imprint palette: high scenario = brand green, low = semantic red (loss side)
const COLOR_HIGH = t.palette[0];
const COLOR_LOW = t.palette[4];

// Gridlines (vertical, subtle)
x.ticks(7).forEach((v) => {
  g.append("line")
    .attr("x1", x(v)).attr("x2", x(v))
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// Base case reference line (dashed), ends at the plot bottom
const baseX = x(BASE_NPV);
g.append("line")
  .attr("x1", baseX).attr("x2", baseX)
  .attr("y1", -14).attr("y2", ih)
  .attr("stroke", t.inkSoft).attr("stroke-width", 2)
  .attr("stroke-dasharray", "10 6");

g.append("text")
  .attr("x", baseX + 8).attr("y", -22)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(`Base: $${BASE_NPV}M`);

// Bars (one row group per parameter)
const rows = g.selectAll(".row").data(sorted).join("g")
  .attr("class", "row")
  .attr("transform", (d) => `translate(0,${y(d[PARAMETER])})`);

// Low-scenario segment: from its low value to the base
rows.append("rect")
  .attr("x", (d) => Math.min(x(d[LOW]), baseX))
  .attr("y", 0)
  .attr("width", (d) => Math.abs(baseX - x(d[LOW])))
  .attr("height", bh)
  .attr("fill", COLOR_LOW)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .attr("opacity", 0.88)
  .append("title").text((d) => `${d[PARAMETER]}, low case: $${d[LOW]}M NPV`);

// High-scenario segment: from the base to its high value
rows.append("rect")
  .attr("x", (d) => Math.min(x(d[HIGH]), baseX))
  .attr("y", 0)
  .attr("width", (d) => Math.abs(x(d[HIGH]) - baseX))
  .attr("height", bh)
  .attr("fill", COLOR_HIGH)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .attr("opacity", 0.88)
  .append("title").text((d) => `${d[PARAMETER]}, high case: $${d[HIGH]}M NPV`);

// Value labels at bar ends, on the outer side of each end
[[LOW], [HIGH]].forEach(([key]) => {
  rows.append("text")
    .attr("x", (d) => x(d[key]) + (d[key] < BASE_NPV ? -7 : 7))
    .attr("y", bh / 2).attr("dy", "0.35em")
    .attr("text-anchor", (d) => (d[key] < BASE_NPV ? "end" : "start"))
    .attr("fill", t.inkSoft).style("font-size", "14px")
    .style("pointer-events", "none")
    .text((d) => `$${d[key]}M`);
});

// Callout over the widest bar, set to the right of the base line
const top = sorted[0];
const topBarTopY = y(top[PARAMETER]);
g.append("line")
  .attr("x1", x(top[LOW]) + 6).attr("x2", x(top[HIGH]) - 6)
  .attr("y1", topBarTopY - 10).attr("y2", topBarTopY - 10)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1).attr("stroke-dasharray", "4 3");
g.append("text")
  .attr("x", baseX + 14).attr("y", topBarTopY - 16)
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft).style("font-size", "13px").style("font-style", "italic")
  .text("highest impact");

// Y-axis (parameter names)
const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0).tickPadding(14));
yAxis.selectAll("text").attr("fill", t.ink).style("font-size", "16px");
yAxis.select(".domain").attr("stroke", "none");

// X-axis
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(7).tickSize(0).tickPadding(8).tickFormat((d) => `$${d}M`));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.select(".domain").attr("stroke", "none");

g.append("text")
  .attr("x", iw / 2).attr("y", ih + 72)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px")
  .text("Net Present Value ($ Millions)");

// Legend in the right margin
const lgX = iw + 20;
const lgY = Math.round(ih / 2) - 30;
[{ label: "High Scenario", color: COLOR_HIGH },
 { label: "Low Scenario", color: COLOR_LOW }].forEach((item, i) => {
  g.append("rect")
    .attr("x", lgX).attr("y", lgY + i * 34)
    .attr("width", 16).attr("height", 16)
    .attr("fill", item.color).attr("opacity", 0.88);
  g.append("text")
    .attr("x", lgX + 22).attr("y", lgY + i * 34 + 12)
    .attr("fill", t.inkSoft).style("font-size", "14px")
    .text(item.label);
});

// Chart title
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("bar-tornado-sensitivity · javascript · d3 · anyplot.ai");
