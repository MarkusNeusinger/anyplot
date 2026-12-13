// anyplot.ai
// point-basic: Point Estimate Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 90, bottom: 80, left: 220 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const CATEGORY = "Survey area"; // role: category
const ESTIMATE = "Mean Satisfaction Score (1–10 scale)"; // role: estimate
const LOWER = "Lower 95% bound"; // role: lower_bound
const UPPER = "Upper 95% bound"; // role: upper_bound

// Data: customer satisfaction survey, mean score (1-10) with 95% CI
const data = [
  { [CATEGORY]: "Checkout Flow", [ESTIMATE]: 8.4, [LOWER]: 8.0, [UPPER]: 8.8 },
  { [CATEGORY]: "Search Relevance", [ESTIMATE]: 7.6, [LOWER]: 7.1, [UPPER]: 8.1 },
  { [CATEGORY]: "Delivery Speed", [ESTIMATE]: 6.9, [LOWER]: 6.3, [UPPER]: 7.5 },
  { [CATEGORY]: "Mobile App", [ESTIMATE]: 7.2, [LOWER]: 6.8, [UPPER]: 7.6 },
  { [CATEGORY]: "Customer Support", [ESTIMATE]: 8.1, [LOWER]: 7.6, [UPPER]: 8.6 },
  { [CATEGORY]: "Product Packaging", [ESTIMATE]: 6.3, [LOWER]: 5.6, [UPPER]: 7.0 },
  { [CATEGORY]: "Return Process", [ESTIMATE]: 5.8, [LOWER]: 5.1, [UPPER]: 6.5 },
];

// Plot: reads only data and the constants above
// sort descending by estimate so the eye reads a clean ranking top to bottom
const rowsData = data
  .filter((d) => d[ESTIMATE] != null)
  .sort((a, b) => d3.descending(a[ESTIMATE], b[ESTIMATE]));
const meanEstimate = d3.mean(rowsData, (d) => d[ESTIMATE]);
const maxUpper = d3.max(rowsData, (d) => d[UPPER]);
const fmt = d3.format(".1f");

// --- SVG mount ---------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales --------------------------------------------------------------
const minLower = d3.min(rowsData, (d) => d[LOWER]);
const x = d3
  .scaleLinear()
  .domain([minLower - 0.4, maxUpper + 0.4])
  .nice()
  .range([0, iw]);
const y = d3
  .scaleBand()
  .domain(rowsData.map((d) => d[CATEGORY]))
  .range([0, ih])
  .padding(0.4);

// --- Gridlines (x-axis only, subtle) ---------------------------------------
g.append("g")
  .attr("class", "grid")
  .selectAll("line")
  .data(x.ticks(6))
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Axes ------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .ticks(6)
      .tickSize(0)
      .tickPadding(14)
      .tickFormat(d3.format(".0f")),
  );
const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0).tickPadding(16));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
}
xAxis.select(".domain").remove();
yAxis.select(".domain").remove();

// --- Reference line: overall mean, the focal point the ranking is read against ---
// Sized/opacity-boosted (vs. a thin 1px hairline) so the dashes survive
// downsampling and stay unmistakable next to the bolder whiskers/caps.
g.append("line")
  .attr("x1", x(meanEstimate))
  .attr("x2", x(meanEstimate))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.ink)
  .attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "10,6")
  .attr("opacity", 0.65);

g.append("text")
  .attr("x", x(meanEstimate))
  .attr("y", -18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(`Mean: ${fmt(meanEstimate)}`);

// --- Axis labels -------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(ESTIMATE);

// --- Confidence interval whiskers + caps ------------------------------------
const rows = g
  .selectAll(".row")
  .data(rowsData)
  .join("g")
  .attr("class", "row")
  .attr(
    "transform",
    (d) => `translate(0,${y(d[CATEGORY]) + y.bandwidth() / 2})`,
  );

const capHalf = 9;

// whiskers + caps rendered at reduced opacity so the saturated point marker
// reads as the primary focal point of each row
rows
  .append("line")
  .attr("x1", (d) => x(d[LOWER]))
  .attr("x2", (d) => x(d[UPPER]))
  .attr("y1", 0)
  .attr("y2", 0)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5)
  .attr("opacity", 0.45);

rows
  .append("line")
  .attr("x1", (d) => x(d[LOWER]))
  .attr("x2", (d) => x(d[LOWER]))
  .attr("y1", -capHalf)
  .attr("y2", capHalf)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5)
  .attr("opacity", 0.7);

rows
  .append("line")
  .attr("x1", (d) => x(d[UPPER]))
  .attr("x2", (d) => x(d[UPPER]))
  .attr("y1", -capHalf)
  .attr("y2", capHalf)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5)
  .attr("opacity", 0.7);

// --- Point estimates ---------------------------------------------------------
rows
  .append("circle")
  .attr("cx", (d) => x(d[ESTIMATE]))
  .attr("cy", 0)
  .attr("r", 10)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// value labels via d3.format, aligned in a single column past the widest
// whisker so they never collide with a cap or the mean reference line
rows
  .append("text")
  .attr("x", x(maxUpper) + 24)
  .attr("y", 5)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => fmt(d[ESTIMATE]));

// --- Title -------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("point-basic · javascript · d3 · anyplot.ai");
