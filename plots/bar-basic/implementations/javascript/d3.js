// anyplot.ai
// bar-basic: Basic Bar Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-06

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 100, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const CATEGORY = "Product Category"; // role: category
const REVENUE = "Quarterly Revenue (USD millions)"; // role: value

// Data: quarterly revenue for a fictional consumer-products company
const data = [
  { [CATEGORY]: "Beverages", [REVENUE]: 184.2 },
  { [CATEGORY]: "Snacks", [REVENUE]: 152.7 },
  { [CATEGORY]: "Dairy", [REVENUE]: 138.4 },
  { [CATEGORY]: "Bakery", [REVENUE]: 121.9 },
  { [CATEGORY]: "Frozen", [REVENUE]: 97.3 },
  { [CATEGORY]: "Produce", [REVENUE]: 86.1 },
  { [CATEGORY]: "Pantry", [REVENUE]: 74.5 },
  { [CATEGORY]: "Household", [REVENUE]: 58.8 },
];

// Plot
// SVG mount
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleBand()
  .domain(new Set(data.map((d) => d[CATEGORY])))
  .range([0, iw])
  .padding(0.28);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(data, (d) => d[REVENUE]) * 1.1])
  .nice()
  .range([ih, 0]);

// Y-axis gridlines (drawn behind the bars, no domain line)
g.append("g")
  .attr("class", "y-grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .call((sel) =>
    sel.selectAll("line").attr("stroke", t.ink).attr("stroke-opacity", 0.15),
  );

// Bars — Imprint palette position 1 (brand green) for the single series
g.selectAll("rect.bar")
  .data(data.filter((d) => d[REVENUE] != null))
  .join("rect")
  .attr("class", "bar")
  .attr("x", (d) => x(d[CATEGORY]))
  .attr("y", (d) => y(d[REVENUE]))
  .attr("width", x.bandwidth())
  .attr("height", (d) => ih - y(d[REVENUE]))
  .attr("fill", t.palette[0]);

// Value labels above each bar
g.selectAll("text.value-label")
  .data(data.filter((d) => d[REVENUE] != null))
  .join("text")
  .attr("class", "value-label")
  .attr("x", (d) => x(d[CATEGORY]) + x.bandwidth() / 2)
  .attr("y", (d) => y(d[REVENUE]) - 12)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "500")
  .text((d) => `$${d[REVENUE].toFixed(0)}M`);

// X-axis (floating — domain line kept as a subtle baseline)
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(0).tickPadding(12));
xAxis.select(".domain").attr("stroke", t.inkSoft);
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "22px");

// Y-axis (floating — no domain line; values formatted as $N M)
const yAxis = g
  .append("g")
  .call(
    d3
      .axisLeft(y)
      .ticks(6)
      .tickSize(0)
      .tickPadding(14)
      .tickFormat((d) => `$${d}M`),
  );
yAxis.select(".domain").remove();
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "20px");

// Axis labels
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .text(CATEGORY);

svg
  .append("text")
  .attr("transform", `translate(36, ${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .text(REVENUE);

// Title — descriptive prefix included; ~72 chars at 28px fits comfortably
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "28px")
  .style("font-weight", "600")
  .text("Quarterly Revenue by Category · bar-basic · javascript · d3 · anyplot.ai");
