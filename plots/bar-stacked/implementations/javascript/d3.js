// anyplot.ai
// bar-stacked: Stacked Bar Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 50, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const QUARTER = "Quarter";  // role: category
const PRODUCT_LINE = "Product line";  // role: component
const REVENUE = "Revenue ($M)";  // role: value

// Data: quarterly software-company revenue ($M) by product line, largest first
const data = [
  ["2023 Q1", 42, 28, 18, 12],
  ["2023 Q2", 45, 26, 20, 13],
  ["2023 Q3", 48, 30, 19, 14],
  ["2023 Q4", 55, 33, 22, 15],
  ["2024 Q1", 51, 29, 21, 16],
  ["2024 Q2", 58, 31, 24, 17],
].flatMap(([quarter, ...values]) =>
  ["Software", "Hardware", "Services", "Support"].map((line, i) => ({
    [QUARTER]: quarter,
    [PRODUCT_LINE]: line,
    [REVENUE]: values[i],
  })),
);

// Plot: reads only data and the constants above
const categories = Array.from(new Set(data.map((d) => d[QUARTER])));
const components = Array.from(new Set(data.map((d) => d[PRODUCT_LINE])));
const wide = categories.map((q) => {
  const row = { category: q };
  for (const d of data) if (d[QUARTER] === q && d[REVENUE] != null) row[d[PRODUCT_LINE]] = d[REVENUE];
  return row;
});
const totals = wide.map((row) => components.reduce((sum, k) => sum + (row[k] ?? 0), 0));
const stackedSeries = d3
  .stack()
  .keys(components)
  .value((row, k) => row[k] ?? 0)(wide);

// --- Scales -------------------------------------------------------------------
const x = d3.scaleBand().domain(categories).range([0, iw]).padding(0.32);
const y = d3.scaleLinear().domain([0, d3.max(totals) * 1.12]).nice().range([ih, 0]);
const color = d3.scaleOrdinal().domain(components).range(t.palette);

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Y gridlines (behind bars) -----------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .call((sel) => sel.selectAll("line").attr("stroke", t.grid));

// --- Stacked bars ---------------------------------------------------------
g.selectAll("g.series")
  .data(stackedSeries)
  .join("g")
  .attr("class", "series")
  .attr("fill", (d) => color(d.key))
  .selectAll("rect")
  .data((d) => d)
  .join("rect")
  .attr("x", (d) => x(d.data.category))
  .attr("y", (d) => y(d[1]))
  .attr("width", x.bandwidth())
  .attr("height", (d) => y(d[0]) - y(d[1]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// --- Total labels above each stack -----------------------------------------
g.selectAll("text.total")
  .data(wide)
  .join("text")
  .attr("class", "total")
  .attr("x", (d) => x(d.category) + x.bandwidth() / 2)
  .attr("y", (d, i) => y(totals[i]) - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .style("font-weight", "600")
  .text((d, i) => `$${totals[i]}M`);


// --- Axes -----------------------------------------------------------------
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat((d) => `$${d}M`));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("line").remove();
yAxis.selectAll("line").remove();

// --- Axis titles ------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(QUARTER);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(REVENUE);

// --- Legend (measured + centered, horizontal) --------------------------------
const legend = svg.append("g");
const legendItems = components.map((name) => {
  const item = legend.append("g");
  item.append("rect").attr("width", 22).attr("height", 22).attr("rx", 3).attr("fill", color(name));
  item.append("text").attr("x", 30).attr("y", 17).attr("fill", t.inkSoft).style("font-size", "17px").text(name);
  return item;
});
const gap = 34;
const itemWidths = legendItems.map((item) => item.node().getBBox().width);
const legendTotalWidth = itemWidths.reduce((a, b) => a + b, 0) + gap * (itemWidths.length - 1);
let legendX = (width - legendTotalWidth) / 2;
legendItems.forEach((item, i) => {
  item.attr("transform", `translate(${legendX},96)`);
  legendX += itemWidths[i] + gap;
});

// --- Title --------------------------------------------------------------
const titleText = "Quarterly Revenue by Product Line · bar-stacked · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(16, Math.round(22 * Math.min(1, 67 / titleText.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(titleText);
