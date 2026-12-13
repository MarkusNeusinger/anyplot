// anyplot.ai
// bar-diverging: Diverging Bar Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 90, bottom: 90, left: 260 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const PRODUCT_LINE = "Product line";  // role: category
const GROWTH = "Year-over-Year Revenue Growth (%)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [PRODUCT_LINE]: "Cloud Services", [GROWTH]: 24 },
  { [PRODUCT_LINE]: "Data Analytics", [GROWTH]: 18 },
  { [PRODUCT_LINE]: "Cybersecurity", [GROWTH]: 15 },
  { [PRODUCT_LINE]: "IoT Sensors", [GROWTH]: 12 },
  { [PRODUCT_LINE]: "Streaming Media", [GROWTH]: 7 },
  { [PRODUCT_LINE]: "Mobile Devices", [GROWTH]: 3 },
  { [PRODUCT_LINE]: "Enterprise Software", [GROWTH]: -2 },
  { [PRODUCT_LINE]: "Consumer Electronics", [GROWTH]: -6 },
  { [PRODUCT_LINE]: "Retail POS Systems", [GROWTH]: -9 },
  { [PRODUCT_LINE]: "Desktop Software", [GROWTH]: -13 },
  { [PRODUCT_LINE]: "Legacy Hardware", [GROWTH]: -17 },
  { [PRODUCT_LINE]: "Print Media", [GROWTH]: -21 },
];

// Plot: reads only data and the constants above
// Bars run from the largest value to the smallest; rows without a value are not drawn.
const rows = data.filter((d) => d[GROWTH] != null).sort((a, b) => b[GROWTH] - a[GROWTH]);
const topGrower = rows[0];
const topDecliner = rows[rows.length - 1];

// --- Custom per-bar transform: rounded outer corner on the value end only,
// square on the zero-baseline end (a fine-grained d3.path/arcTo construction
// a declarative bar-chart API doesn't expose directly). ---------------------
function divergingBarPath(xZero, xValue, yTop, barHeight, radius) {
  const isPositive = xValue >= xZero;
  const left = Math.min(xZero, xValue);
  const right = Math.max(xZero, xValue);
  const r = Math.min(radius, barHeight / 2, right - left);
  const path = d3.path();
  if (isPositive) {
    path.moveTo(left, yTop);
    path.lineTo(right - r, yTop);
    path.arcTo(right, yTop, right, yTop + r, r);
    path.lineTo(right, yTop + barHeight - r);
    path.arcTo(right, yTop + barHeight, right - r, yTop + barHeight, r);
    path.lineTo(left, yTop + barHeight);
  } else {
    path.moveTo(right, yTop);
    path.lineTo(left + r, yTop);
    path.arcTo(left, yTop, left, yTop + r, r);
    path.lineTo(left, yTop + barHeight - r);
    path.arcTo(left, yTop + barHeight, left + r, yTop + barHeight, r);
    path.lineTo(right, yTop + barHeight);
  }
  path.closePath();
  return path.toString();
}

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const maxAbs = d3.max(rows, (d) => Math.abs(d[GROWTH]));
const x = d3.scaleLinear().domain([-maxAbs, maxAbs]).nice().range([0, iw]);
const y = d3
  .scaleBand()
  .domain(rows.map((d) => d[PRODUCT_LINE]))
  .range([0, ih])
  .padding(0.28);

// --- Gridlines (value axis only, trimmed to major ticks) -----------------------
g.append("g")
  .attr("class", "grid")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickSize(-ih).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Divider between the growth and decline groups (data is sorted, so the
// sign change happens once) ------------------------------------------------
const growthCount = rows.filter((d) => d[GROWTH] >= 0).length;
if (growthCount > 0 && growthCount < rows.length) {
  const lastGrowthY = y(rows[growthCount - 1][PRODUCT_LINE]) + y.bandwidth();
  const firstDeclineY = y(rows[growthCount][PRODUCT_LINE]);
  const dividerY = (lastGrowthY + firstDeclineY) / 2;
  g.append("line")
    .attr("x1", 0)
    .attr("x2", iw)
    .attr("y1", dividerY)
    .attr("y2", dividerY)
    .attr("stroke", t.grid)
    .attr("stroke-width", 1)
    .attr("stroke-dasharray", "4,4");
}

// --- Zero baseline --------------------------------------------------------------
g.append("line")
  .attr("x1", x(0))
  .attr("x2", x(0))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

// --- Bars (rounded on the value-tip end via the custom path generator above) ---
g.selectAll(".bar")
  .data(rows)
  .join("path")
  .attr("class", "bar")
  .attr("d", (d) => divergingBarPath(x(0), x(d[GROWTH]), y(d[PRODUCT_LINE]), y.bandwidth(), 6))
  .attr("fill", (d) => (d[GROWTH] >= 0 ? t.palette[0] : t.palette[4]));

// --- Value labels at bar tips — the strongest grower/decliner is called out
// with a bolder, larger label and a directional marker ---------------------
g.selectAll(".value-label")
  .data(rows)
  .join("text")
  .attr("class", "value-label")
  .attr("x", (d) => x(d[GROWTH]) + (d[GROWTH] >= 0 ? 10 : -10))
  .attr("y", (d) => y(d[PRODUCT_LINE]) + y.bandwidth() / 2)
  .attr("dy", "0.35em")
  .attr("text-anchor", (d) => (d[GROWTH] >= 0 ? "start" : "end"))
  .attr("fill", (d) => (d === topGrower ? t.palette[0] : d === topDecliner ? t.palette[4] : t.inkSoft))
  .style("font-size", (d) => (d === topGrower || d === topDecliner ? "17px" : "15px"))
  .style("font-weight", (d) => (d === topGrower || d === topDecliner ? "700" : "400"))
  .text((d) => {
    const marker = d === topGrower ? "▲ " : d === topDecliner ? "▼ " : "";
    return `${marker}${d[GROWTH] > 0 ? "+" : ""}${d[GROWTH]}%`;
  });

// --- Axes -----------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickFormat((d) => `${d}%`));
xAxis
  .selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-weight", (d) => (d === 0 ? "700" : "400"));
xAxis.selectAll("line").attr("stroke", t.inkSoft);
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0));
yAxis
  .selectAll("text")
  .attr("fill", (d) => (d === topGrower[PRODUCT_LINE] ? t.palette[0] : d === topDecliner[PRODUCT_LINE] ? t.palette[4] : t.inkSoft))
  .style("font-size", "15px")
  .style("font-weight", (d) => (d === topGrower[PRODUCT_LINE] || d === topDecliner[PRODUCT_LINE] ? "700" : "400"));
yAxis.select(".domain").remove();

// --- Axis label ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(GROWTH);

// --- Legend (growth / decline) ----------------------------------------------------
const legend = svg.append("g").attr("transform", `translate(${width - margin.right - 210},${margin.top - 56})`);
const legendItems = [
  { label: "Growth", color: t.palette[0] },
  { label: "Decline", color: t.palette[4] },
];
legendItems.forEach((item, i) => {
  const row = legend.append("g").attr("transform", `translate(${i * 110},0)`);
  row.append("rect").attr("width", 16).attr("height", 16).attr("fill", item.color);
  row
    .append("text")
    .attr("x", 24)
    .attr("y", 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
});

// --- Title -------------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("bar-diverging · javascript · d3 · anyplot.ai");
