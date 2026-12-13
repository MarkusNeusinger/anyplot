// anyplot.ai
// marimekko-basic: Basic Marimekko Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 260, bottom: 140, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const REGION = "Region"; // role: x_category
const PRODUCT = "Product line"; // role: y_category
const REVENUE = "Revenue ($M)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [REGION]: "North America", [PRODUCT]: "Software", [REVENUE]: 420 },
  { [REGION]: "North America", [PRODUCT]: "Hardware", [REVENUE]: 180 },
  { [REGION]: "North America", [PRODUCT]: "Services", [REVENUE]: 150 },
  { [REGION]: "North America", [PRODUCT]: "Support", [REVENUE]: 90 },
  { [REGION]: "Europe", [PRODUCT]: "Software", [REVENUE]: 260 },
  { [REGION]: "Europe", [PRODUCT]: "Hardware", [REVENUE]: 140 },
  { [REGION]: "Europe", [PRODUCT]: "Services", [REVENUE]: 130 },
  { [REGION]: "Europe", [PRODUCT]: "Support", [REVENUE]: 70 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Software", [REVENUE]: 310 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Hardware", [REVENUE]: 90 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Services", [REVENUE]: 60 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Support", [REVENUE]: 40 },
  { [REGION]: "Latin America", [PRODUCT]: "Software", [REVENUE]: 90 },
  { [REGION]: "Latin America", [PRODUCT]: "Hardware", [REVENUE]: 40 },
  { [REGION]: "Latin America", [PRODUCT]: "Services", [REVENUE]: 30 },
  { [REGION]: "Latin America", [PRODUCT]: "Support", [REVENUE]: 20 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[REVENUE] != null);
const products = [...new Set(rows.map((d) => d[PRODUCT]))];
const color = d3.scaleOrdinal().domain(products).range(t.palette);

// Columns sorted largest to smallest total; the first product sits at the bottom
// of each bar, so the slice receives the products in reverse.
const byRegion = d3.groups(rows, (d) => d[REGION]);
const regionTotal = ([, recs]) => d3.sum(recs, (d) => d[REVENUE]);
byRegion.sort((a, b) => regionTotal(b) - regionTotal(a));

// d3-hierarchy layout: dice the root into columns, slice each column into segments
const root = d3
  .hierarchy({
    children: byRegion.map(([region, recs]) => ({
      name: region,
      children: [...products].reverse().map((p) => ({
        product: p,
        value: d3.sum(recs.filter((d) => d[PRODUCT] === p), (d) => d[REVENUE]),
      })),
    })),
  })
  .sum((d) => d.value);

const gap = 10;
function marimekkoTile(node, x0, y0, x1, y1) {
  if (node.depth === 0) {
    const n = node.children.length;
    d3.treemapDice(node, x0, y0, x1 - gap * (n - 1), y1);
    node.children.forEach((c, i) => {
      c.x0 += gap * i;
      c.x1 += gap * i;
    });
  } else {
    d3.treemapSlice(node, x0, y0, x1, y1);
  }
}
d3.treemap().tile(marimekkoTile).size([iw, ih])(root);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Y axis: share of each bar
const shareScale = d3.scaleLinear().domain([0, 1]).range([ih, 0]);
const yAxis = g.append("g").call(d3.axisLeft(shareScale).ticks(4).tickFormat(d3.format(".0%")));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").attr("stroke", t.grid);
yAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -78)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`Share of ${REGION.toLowerCase()} ${REVENUE.replace(/ \(.*\)/, "").toLowerCase()}`);

// Segments
const leaves = root.leaves();
g.selectAll("rect.segment")
  .data(leaves)
  .join("rect")
  .attr("class", "segment")
  .attr("x", (d) => d.x0)
  .attr("y", (d) => d.y0)
  .attr("width", (d) => d.x1 - d.x0)
  .attr("height", (d) => d.y1 - d.y0)
  .attr("fill", (d) => color(d.data.product))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// Value labels on segments large enough to hold them
g.selectAll("text.segment-label")
  .data(leaves.filter((d) => d.x1 - d.x0 > 140 && d.y1 - d.y0 > 90))
  .join("text")
  .attr("class", "segment-label")
  .attr("x", (d) => (d.x0 + d.x1) / 2)
  .attr("y", (d) => (d.y0 + d.y1) / 2)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", (d) => (d3.lab(color(d.data.product)).l > 62 ? "#1A1A17" : "#FAF8F1"))
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => `$${d3.format(",")(d.value)}M`);

// X labels: region name and column total, centered under each bar
const xLabels = g
  .selectAll("g.x-label")
  .data(root.children)
  .join("g")
  .attr("class", "x-label")
  .attr("transform", (d) => `translate(${(d.x0 + d.x1) / 2},${ih})`);

xLabels
  .append("text")
  .attr("y", 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => d.data.name);

xLabels
  .append("text")
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => `$${d3.format(",")(d.value)}M total`);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 100)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`${REGION} (bar width proportional to total ${REVENUE.replace(/ \(.*\)/, "").toLowerCase()})`);

// Legend
const legendItems = svg
  .append("g")
  .attr("transform", `translate(${margin.left + iw + 50},${margin.top + 30})`)
  .selectAll("g.legend-item")
  .data(products)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (d, i) => `translate(0,${i * 34})`);

legendItems
  .append("rect")
  .attr("width", 18)
  .attr("height", 18)
  .attr("rx", 2)
  .attr("fill", (d) => color(d));

legendItems
  .append("text")
  .attr("x", 26)
  .attr("y", 14)
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .text((d) => d);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("marimekko-basic · javascript · d3 · anyplot.ai");
