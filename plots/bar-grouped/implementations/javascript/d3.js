// anyplot.ai
// bar-grouped: Grouped Bar Chart
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS; // Imprint palette + theme chrome tokens
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 260, bottom: 100, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Rounded-top bar outline: D3 has no rounded-rect path primitive
function topRoundedRectPath(x, y, w, h, radius) {
  const r = Math.min(radius, w / 2, h);
  return `M${x},${y + r} A${r},${r} 0 0 1 ${x + r},${y} H${x + w - r} A${r},${r} 0 0 1 ${x + w},${y + r} V${y + h} H${x} Z`;
}

// Columns: set these to your data's column names
const QUARTER = "Fiscal Quarter (2025)"; // role: category
const PRODUCT_LINE = "Product line"; // role: group
const REVENUE = "Revenue ($M)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Hardware", [REVENUE]: 4.2 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Software", [REVENUE]: 6.1 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Services", [REVENUE]: 3.0 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Hardware", [REVENUE]: 4.6 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Software", [REVENUE]: 6.8 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Services", [REVENUE]: 3.4 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Hardware", [REVENUE]: 4.1 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Software", [REVENUE]: 7.9 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Services", [REVENUE]: 3.9 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Hardware", [REVENUE]: 5.3 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Software", [REVENUE]: 9.2 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Services", [REVENUE]: 4.5 },
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const categories = Array.from(new Set(data.map((d) => d[QUARTER])));
const groups = Array.from(new Set(data.map((d) => d[PRODUCT_LINE])));
const present = data.filter((d) => d[REVENUE] != null);
const x0 = d3.scaleBand().domain(categories).range([0, iw]).paddingInner(0.3);
const x1 = d3.scaleBand().domain(groups).range([0, x0.bandwidth()]).padding(0.12);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(present, (d) => d[REVENUE])])
  .nice()
  .range([ih, 0]);
const color = d3.scaleOrdinal().domain(groups).range(t.palette);

// Growth-arrow marker
svg
  .append("defs")
  .append("marker")
  .attr("id", "growth-arrow")
  .attr("viewBox", "0 0 10 10")
  .attr("refX", 8)
  .attr("refY", 5)
  .attr("markerWidth", 7)
  .attr("markerHeight", 7)
  .attr("orient", "auto-start-reverse")
  .append("path")
  .attr("d", "M0,0 L10,5 L0,10 Z")
  .attr("fill", t.ink);

// Gridlines (y-axis only)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.select(".grid .domain").remove();

// Bars
const categoryGroups = g
  .selectAll(".category-group")
  .data(categories)
  .join("g")
  .attr("class", "category-group")
  .attr("transform", (d) => `translate(${x0(d)},0)`);

categoryGroups
  .selectAll("path")
  .data((cat) => present.filter((d) => d[QUARTER] === cat))
  .join("path")
  .attr("d", (d) =>
    topRoundedRectPath(x1(d[PRODUCT_LINE]), y(d[REVENUE]), x1.bandwidth(), ih - y(d[REVENUE]), 5)
  )
  .attr("fill", (d) => color(d[PRODUCT_LINE]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Value labels
categoryGroups
  .selectAll("text")
  .data((cat) => present.filter((d) => d[QUARTER] === cat))
  .join("text")
  .attr("x", (d) => x1(d[PRODUCT_LINE]) + x1.bandwidth() / 2)
  .attr("y", (d) => y(d[REVENUE]) - 12)
  .attr("text-anchor", "middle")
  .style("font-size", "13px")
  .attr("fill", t.inkSoft)
  .text((d) => d[REVENUE].toFixed(1));

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x0));
const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat((d) => `$${d}M`));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("line").remove();

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .style("font-size", "18px")
  .attr("fill", t.ink)
  .text(QUARTER);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -96)
  .attr("text-anchor", "middle")
  .style("font-size", "18px")
  .attr("fill", t.ink)
  .text(REVENUE);

// Growth annotation: the group with the largest relative growth, first to last category.
// A bracket in the headroom above the tallest bars calls it out without touching any bar.
const firstCat = categories[0];
const lastCat = categories[categories.length - 1];
const valueOf = (cat, group) =>
  present.find((d) => d[QUARTER] === cat && d[PRODUCT_LINE] === group)?.[REVENUE];
const growth = (group) => valueOf(lastCat, group) / valueOf(firstCat, group) - 1;
const growers = groups.filter((grp) => Number.isFinite(growth(grp)));
if (growers.length > 0) {
  const star = d3.greatest(growers, growth);
  const growthPct = Math.round(growth(star) * 100);
  const bracketY = 22;
  const qx1 = x0(firstCat) + x1(star) + x1.bandwidth() / 2;
  const qx4 = x0(lastCat) + x1(star) + x1.bandwidth() / 2;

  const annotation = g.append("g").attr("class", "growth-annotation");

  annotation
    .append("path")
    .attr("d", `M${qx1},${bracketY + 8} V${bracketY} H${qx4}`)
    .attr("fill", "none")
    .attr("stroke", t.ink)
    .attr("stroke-width", 2)
    .attr("stroke-dasharray", "5,4")
    .attr("opacity", 0.75)
    .attr("marker-end", "url(#growth-arrow)");

  annotation
    .append("text")
    .attr("x", (qx1 + qx4) / 2)
    .attr("y", bracketY - 10)
    .attr("text-anchor", "middle")
    .style("font-size", "15px")
    .style("font-weight", "700")
    .attr("fill", t.ink)
    .text(`${star} ${growthPct >= 0 ? "+" : ""}${growthPct}% (${firstCat}→${lastCat})`);
}

// Legend
const legend = svg
  .append("g")
  .attr("transform", `translate(${width - margin.right + 60},${margin.top + 20})`);

groups.forEach((group, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${i * 40})`);
  row
    .append("rect")
    .attr("width", 24)
    .attr("height", 24)
    .attr("rx", 5)
    .attr("ry", 5)
    .attr("fill", color(group))
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
  row
    .append("text")
    .attr("x", 36)
    .attr("y", 18)
    .style("font-size", "16px")
    .attr("fill", t.ink)
    .text(group);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "19px")
  .style("font-weight", "600")
  .text("Product Line Revenue by Quarter · bar-grouped · javascript · d3 · anyplot.ai");
