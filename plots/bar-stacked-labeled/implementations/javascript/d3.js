// anyplot.ai
// bar-stacked-labeled: Stacked Bar Chart with Total Labels
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 50, bottom: 90, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const QUARTER = "Quarter"; // role: category
const PRODUCT_LINE = "Product line"; // role: component
const REVENUE = "Revenue ($M)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Hardware", [REVENUE]: 42 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Software", [REVENUE]: 28 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Services", [REVENUE]: 15 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Hardware", [REVENUE]: 38 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Software", [REVENUE]: 34 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Services", [REVENUE]: 19 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Hardware", [REVENUE]: 45 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Software", [REVENUE]: 39 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Services", [REVENUE]: 22 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Hardware", [REVENUE]: 51 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Software", [REVENUE]: 46 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Services", [REVENUE]: 27 },
];

// Plot: reads only data and the constants above
const components = Array.from(new Set(data.map((d) => d[PRODUCT_LINE])));
// One [quarter, Map(component -> value)] entry per stack, in order of appearance
const stacks = Array.from(
  d3.rollup(
    data.filter((d) => d[REVENUE] != null),
    (rows) => new Map(rows.map((r) => [r[PRODUCT_LINE], r[REVENUE]])),
    (d) => d[QUARTER],
  ),
);
const totals = stacks.map(([, values]) => d3.sum(values.values()));

// --- SVG mount ---------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const x = d3
  .scaleBand()
  .domain(stacks.map(([quarter]) => quarter))
  .range([0, iw])
  .padding(0.35);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(totals) * 1.15])
  .nice()
  .range([ih, 0]);
const color = d3
  .scaleOrdinal()
  .domain(components)
  .range(t.palette);

// --- Y grid (subtle, y-axis only) --------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(5).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Stacked bars ---------------------------------------------------------
const series = d3
  .stack()
  .keys(components)
  .value(([, values], key) => values.get(key) ?? 0)(stacks);

const segments = g
  .append("g")
  .selectAll("g")
  .data(series)
  .join("g")
  .attr("fill", (d) => color(d.key));

segments
  .selectAll("rect")
  .data((d) => d)
  .join("rect")
  .attr("x", (d) => x(d.data[0]))
  .attr("y", (d) => y(d[1]))
  .attr("width", x.bandwidth())
  .attr("height", (d) => y(d[0]) - y(d[1]));

// --- In-segment value labels (distinct from the total labels above) ----------
const MIN_LABEL_SEGMENT_HEIGHT = 46;
segments
  .selectAll(".segment-label")
  .data((d) => d.filter((v) => y(v[0]) - y(v[1]) >= MIN_LABEL_SEGMENT_HEIGHT))
  .join("text")
  .attr("class", "segment-label")
  .attr("x", (d) => x(d.data[0]) + x.bandwidth() / 2)
  .attr("y", (d) => (y(d[0]) + y(d[1])) / 2)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .style("font-size", "15px")
  .style("font-weight", "600")
  .style("paint-order", "stroke")
  .attr("stroke", "rgba(0,0,0,0.35)")
  .attr("stroke-width", 3)
  .attr("fill", "#FFFFFF")
  .text((d) => `$${d[1] - d[0]}M`);

// --- Total labels above each stack -------------------------------------------
g.selectAll(".total-label")
  .data(stacks)
  .join("text")
  .attr("class", "total-label")
  .attr("x", (d) => x(d[0]) + x.bandwidth() / 2)
  .attr("y", (d, i) => y(totals[i]) - 16)
  .attr("text-anchor", "middle")
  .style("font-size", "20px")
  .style("font-weight", "700")
  .attr("fill", t.ink)
  .text((d, i) => `$${totals[i]}M`);

// --- Axes ---------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x));
const yAxis = g.append("g").call(
  d3
    .axisLeft(y)
    .ticks(5)
    .tickFormat((d) => `$${d}M`),
);
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.inkSoft);
  axis.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(QUARTER);

g.append("text")
  .attr("transform", `translate(${-88},${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(REVENUE);

// --- Legend --------------------------------------------------------------
const legendItemWidth = 170;
const legend = svg
  .append("g")
  .attr(
    "transform",
    `translate(${width - margin.right - components.length * legendItemWidth}, 78)`,
  );

const legendItem = legend
  .selectAll("g")
  .data(components)
  .join("g")
  .attr("transform", (d, i) => `translate(${i * legendItemWidth},0)`);

legendItem
  .append("rect")
  .attr("width", 20)
  .attr("height", 20)
  .attr("y", -15)
  .attr("fill", (d) => color(d));

legendItem
  .append("text")
  .attr("x", 28)
  .attr("y", 0)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d);

// --- Title ---------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("bar-stacked-labeled · javascript · d3 · anyplot.ai");
