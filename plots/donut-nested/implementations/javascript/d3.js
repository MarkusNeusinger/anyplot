// anyplot.ai
// donut-nested: Nested Donut Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const LEVEL_1 = "Department"; // role: level_1
const LEVEL_2 = "Expense category"; // role: level_2
const VALUE = "Budget ($K)"; // role: value

// Data: replace this block with your own records, one object per row (annual department budget, $K)
const data = [
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Salaries", [VALUE]: 420 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Cloud Infra", [VALUE]: 150 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Licenses", [VALUE]: 70 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Training", [VALUE]: 25 },
  { [LEVEL_1]: "Marketing", [LEVEL_2]: "Advertising", [VALUE]: 160 },
  { [LEVEL_1]: "Marketing", [LEVEL_2]: "Events", [VALUE]: 90 },
  { [LEVEL_1]: "Marketing", [LEVEL_2]: "Content", [VALUE]: 65 },
  { [LEVEL_1]: "Marketing", [LEVEL_2]: "Tools", [VALUE]: 20 },
  { [LEVEL_1]: "Sales", [LEVEL_2]: "Commissions", [VALUE]: 210 },
  { [LEVEL_1]: "Sales", [LEVEL_2]: "Travel", [VALUE]: 95 },
  { [LEVEL_1]: "Sales", [LEVEL_2]: "Software", [VALUE]: 30 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Facilities", [VALUE]: 140 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Logistics", [VALUE]: 95 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Admin", [VALUE]: 65 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Insurance", [VALUE]: 25 },
];

// Plot: reads only data and the constants above
const departments = Array.from(d3.group(data, (d) => d[LEVEL_1]), ([name, rows]) => ({
  name,
  children: rows.map((r) => ({ name: r[LEVEL_2], value: r[VALUE] })),
}));
const root = d3.hierarchy({ name: "Budget", children: departments }).sum((d) => d.value ?? 0);
d3.partition().size([2 * Math.PI, 1])(root);
const grandTotal = root.value;

// --- Radii: two rings with a visible gap; angles come straight from the ----
// --- hierarchy, so child segments align exactly under their parent's arc ---
const HOLE = 100;
const RING1_OUT = 228;
const RING2_IN = 236;
const RING2_OUT = 440;
const radiusFor = (depth) => (depth === 1 ? { inner: HOLE, outer: RING1_OUT } : { inner: RING2_IN, outer: RING2_OUT });

const arc = d3
  .arc()
  .startAngle((d) => d.x0)
  .endAngle((d) => d.x1)
  .padAngle(0.006)
  .cornerRadius(2)
  .innerRadius((d) => radiusFor(d.depth).inner)
  .outerRadius((d) => radiusFor(d.depth).outer);

// --- Color: one Imprint hue per department, lightened per child ------------
const deptNames = departments.map((d) => d.name);
const deptColor = d3.scaleOrdinal().domain(deptNames).range(t.palette.slice(0, deptNames.length));

// A light parent hue would hit the lightness ceiling and give several children
// the same shade; then the children are spread evenly from a step darker than
// the parent up to the ceiling, so every sibling keeps its own shade.
const L_MAX = 0.86;
const shade = (hex, i, n) => {
  const c = d3.hsl(hex);
  const reach = c.l + (n / (n + 1)) * 0.34;
  if (reach <= L_MAX) {
    c.l += ((i + 1) / (n + 1)) * 0.34;
  } else {
    const start = c.l - 0.1;
    c.l = n > 1 ? start + (i / (n - 1)) * (L_MAX - start) : L_MAX;
  }
  return c.formatHex();
};

const fillFor = (d) => {
  if (d.depth === 1) return deptColor(d.data.name);
  const base = deptColor(d.parent.data.name);
  const siblings = d.parent.children;
  return shade(base, siblings.indexOf(d), siblings.length);
};

// Relative-luminance check so segment labels stay legible on every shade.
const luminance = (hex) => {
  const c = d3.rgb(hex);
  const lin = (v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
};
// Segment fills are theme-independent, so the label ink is too (not t.ink / t.pageBg, which flip).
const labelInkFor = (fill) => (luminance(fill) > 0.2 ? "#1A1A17" : "#FAF8F1");

// --- Mount -------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Centered horizontally and placed below the title block; the legend sits in
// the free top-right corner outside the ring.
const cx = width / 2;
const cy = 670;
const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

const nodes = root.descendants().filter((d) => d.depth > 0);

g.selectAll("path")
  .data(nodes)
  .join("path")
  .attr("d", arc)
  .attr("fill", fillFor)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// --- Radial labels on segments large enough to hold text; smaller ones -----
// --- fall through to the legend below (per spec: label large, legend small) -
// Threshold raised alongside the bigger label fontsizes below so labels never
// crowd a segment too small to hold them.
const labelVisible = (d) => (d.x1 - d.x0) * ((radiusFor(d.depth).inner + radiusFor(d.depth).outer) / 2) > 46;

const labelTransform = (d) => {
  const deg = ((d.x0 + d.x1) / 2) * (180 / Math.PI);
  const r = (radiusFor(d.depth).inner + radiusFor(d.depth).outer) / 2;
  return `rotate(${deg - 90}) translate(${r},0) rotate(${deg < 180 ? 0 : 180})`;
};

g.selectAll("text.segment")
  .data(nodes.filter(labelVisible))
  .join("text")
  .attr("class", "segment")
  .attr("transform", labelTransform)
  .attr("text-anchor", "middle")
  .attr("dy", "0.32em")
  .style("font-size", (d) => (d.depth === 1 ? "18px" : "15px"))
  .style("font-weight", (d) => (d.depth === 1 ? "600" : "400"))
  .attr("fill", (d) => labelInkFor(fillFor(d)))
  .text((d) => d.data.name);

// --- Center total ------------------------------------------------------
g.append("text")
  .attr("text-anchor", "middle")
  .attr("y", -8)
  .style("font-size", "14px")
  .attr("fill", t.inkSoft)
  .text("Total Budget");
g.append("text")
  .attr("text-anchor", "middle")
  .attr("y", 22)
  .style("font-size", "26px")
  .style("font-weight", "700")
  .attr("fill", t.ink)
  .text(`$${grandTotal.toLocaleString("en-US")}K`);

// --- Legend for the segments too small to carry an inline label ------------
// Rows are vertically centered on the donut's own center (cy) so the block
// balances against the ring's full height instead of hugging the top.
const legendItems = nodes.filter((d) => d.depth === 2 && !labelVisible(d));
const legendX = 850;
const rowH = 36;
const legendTop = 150;

svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendTop - 24)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .attr("fill", t.inkSoft)
  .text("Smaller categories");

const legend = svg
  .selectAll("g.legend-item")
  .data(legendItems)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (d, i) => `translate(${legendX},${legendTop + i * rowH})`);

legend.append("rect").attr("width", 20).attr("height", 20).attr("rx", 4).attr("fill", fillFor);
legend
  .append("text")
  .attr("x", 28)
  .attr("y", 15)
  .style("font-size", "17px")
  .attr("fill", t.inkSoft)
  .text((d) => `${d.parent.data.name} · ${d.data.name} ($${d.data.value}K)`);

// --- Title ---------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("donut-nested · javascript · d3 · anyplot.ai");
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 90)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Annual budget by department and expense category");
