// anyplot.ai
// bar-stacked-percent: 100% Stacked Bar Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const QUESTION = "Survey question"; // role: category
const RESPONSE = "Response"; // role: component
const COUNT = "Responses"; // role: value

// Data: replace this block with your own records, one object per row
// Product-survey satisfaction breakdown per question, raw response counts.
const levels = ["Very Satisfied", "Satisfied", "Neutral", "Dissatisfied", "Very Dissatisfied"];
const counts = {
  "Product Quality": [38, 34, 14, 9, 5],
  "Customer Support": [22, 31, 21, 16, 10],
  Pricing: [14, 25, 26, 22, 13],
  "Ease of Use": [41, 33, 15, 7, 4],
  "Delivery Speed": [29, 30, 20, 13, 8],
};
const data = Object.entries(counts).flatMap(([question, row]) =>
  row.map((n, i) => ({ [QUESTION]: question, [RESPONSE]: levels[i], [COUNT]: n })),
);

// Plot: reads only data and the constants above
const categories = Array.from(new Set(data.map((d) => d[QUESTION])));
const components = Array.from(new Set(data.map((d) => d[RESPONSE])));
const totals = d3.rollup(
  data.filter((d) => d[COUNT] != null),
  (v) => d3.sum(v, (d) => d[COUNT]),
  (d) => d[QUESTION],
  (d) => d[RESPONSE],
);
const stacked = d3
  .stack()
  .keys(components)
  .value((cat, key) => totals.get(cat)?.get(key) ?? 0)
  .offset(d3.stackOffsetExpand)(categories);

// Ordered Likert levels: steps of the Imprint diverging marks ramp, with the
// semantic poles (brand green = good, matte red = bad) around its grey midpoint.
const [redStop, midStop] = [t.divMarks[0][1], t.divMarks[1][1]];
const ramp = d3
  .scaleLinear()
  .domain([0, 0.5, 1])
  .range([t.palette[0], midStop, redStop]);
const color = d3
  .scaleOrdinal()
  .domain(components)
  .range(components.map((_, i) => ramp(components.length > 1 ? i / (components.length - 1) : 0)));

// Text color per segment stays legible against its own fill in both themes.
const labelColor = (key) => (d3.lab(color(key)).l > 62 ? "#1A1A17" : "#FFFFFF");

// --- Layout -------------------------------------------------------------------
const margin = { top: 150, right: 40, bottom: 100, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---------------------------------------------------------------
const x = d3.scaleBand().domain(categories).range([0, iw]).padding(0.35);
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);

// --- Gridlines (y-axis only) ------------------------------------------------
g.append("g")
  .selectAll("line")
  .data(y.ticks(4))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Stacked bars ------------------------------------------------------------
const layers = g
  .selectAll(".layer")
  .data(stacked)
  .join("g")
  .attr("fill", (d) => color(d.key));

layers
  .selectAll("rect")
  .data((d) => d)
  .join("rect")
  .attr("x", (d) => x(d.data))
  .attr("y", (d) => y(d[1]))
  .attr("width", x.bandwidth())
  .attr("height", (d) => y(d[0]) - y(d[1]));

// --- Percentage labels (only where a segment has room) ----------------------
layers.each(function (series) {
  d3.select(this)
    .selectAll("text")
    .data(series.filter((d) => d[1] - d[0] >= 0.06))
    .join("text")
    .attr("x", (d) => x(d.data) + x.bandwidth() / 2)
    .attr("y", (d) => (y(d[0]) + y(d[1])) / 2)
    .attr("dy", "0.35em")
    .attr("text-anchor", "middle")
    .attr("fill", labelColor(series.key))
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text((d) => `${Math.round((d[1] - d[0]) * 100)}%`);
});

// --- Axes ---------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x));
const yAxis = g
  .append("g")
  .call(d3.axisLeft(y).ticks(4).tickFormat(d3.format(".0%")));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
g.selectAll(".tick line").remove();

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(QUESTION);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -78)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text("Share of responses (%)");

// --- Legend ---------------------------------------------------------------
const legend = svg.append("g").attr("text-anchor", "start");
const legendItemWidths = components.map((k) => 22 + k.length * 8.2 + 28);
const legendTotalWidth = legendItemWidths.reduce((a, b) => a + b, 0);
let legendX = (width - legendTotalWidth) / 2;
components.forEach((key, i) => {
  const item = legend.append("g").attr("transform", `translate(${legendX},96)`);
  item
    .append("rect")
    .attr("width", 18)
    .attr("height", 18)
    .attr("rx", 3)
    .attr("fill", color(key));
  item
    .append("text")
    .attr("x", 26)
    .attr("y", 14)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(key);
  legendX += legendItemWidths[i];
});

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("bar-stacked-percent · javascript · d3 · anyplot.ai");
