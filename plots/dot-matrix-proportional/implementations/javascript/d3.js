// anyplot.ai
// dot-matrix-proportional: Dot Matrix Chart for Proportional Counts
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Outcome at 12 weeks"; // role: category
const COUNT = "Patients"; // role: count
const TOTAL = "Enrolled patients"; // role: total

// Data: replace this block with your own records, one object per row
const data = [
  { [CATEGORY]: "Improved", [COUNT]: 220, [TOTAL]: 400 },
  { [CATEGORY]: "No change", [COUNT]: 110, [TOTAL]: 400 },
  { [CATEGORY]: "Worsened", [COUNT]: 45, [TOTAL]: 400 },
  { [CATEGORY]: "Discontinued", [COUNT]: 25, [TOTAL]: 400 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[CATEGORY]);
const total = d3.max(data, (d) => d[TOTAL]);

// Categories fill the canonical palette in order; "Worsened" is the semantic
// exception, reassigned to the matte-red anchor (palette[4]) for negative polarity.
const semantic = { Worsened: t.palette[4], Discontinued: t.palette[3] };
const canonical = t.palette.filter((c) => !Object.values(semantic).includes(c));
let nextColor = 0;
const color = d3
  .scaleOrdinal()
  .domain(categories)
  .range(categories.map((c) => semantic[c] ?? canonical[nextColor++ % canonical.length]));

// One dot per unit, grouped by category and filled left-to-right/top-to-bottom
// within each group; a half-cell vertical gap separates each category block.
const nCols = Math.round(Math.sqrt(total));
let rowCursor = 0;
const dots = [];
data.forEach((row, ci) => {
  d3.range(row[COUNT]).forEach((i) => {
    dots.push({
      col: i % nCols,
      row: rowCursor + Math.floor(i / nCols),
      color: color(row[CATEGORY]),
    });
  });
  rowCursor += Math.ceil(row[COUNT] / nCols);
  if (ci < data.length - 1) rowCursor += 0.5;
});
const totalRowUnits = rowCursor;

// --- SVG mount ---------------------------------------------------------------
const { width, height } = window.ANYPLOT_SIZE;
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

const margin = { top: 170, right: 90, bottom: 210, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const cell = Math.min(iw / nCols, ih / totalRowUnits);
const gridW = nCols * cell;
const gridH = totalRowUnits * cell;
const offsetX = (iw - gridW) / 2;
const offsetY = (ih - gridH) / 2;

const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left + offsetX},${margin.top + offsetY})`);

// --- Dots ----------------------------------------------------------------
const dotRadius = cell * 0.36;
g.selectAll("circle")
  .data(dots)
  .join("circle")
  .attr("cx", (d) => d.col * cell + cell / 2)
  .attr("cy", (d) => d.row * cell + cell / 2)
  .attr("r", dotRadius)
  .attr("fill", (d) => d.color);

// --- Title ---------------------------------------------------------------
const title = "Clinical Trial Outcomes at 12 Weeks · dot-matrix-proportional · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 64 + titleFontSize + 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`${total} patients, one dot per patient`);

// --- Legend ----------------------------------------------------------------
const legendY = margin.top + offsetY + gridH + 60;
const slotWidth = width / categories.length;
const pct = d3.format(".0%");

const legend = svg
  .selectAll("g.legend-item")
  .data(data)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (d, i) => `translate(${slotWidth * (i + 0.5)},${legendY})`);

legend
  .append("circle")
  .attr("r", 11)
  .attr("cy", -34)
  .attr("fill", (d) => color(d[CATEGORY]));

legend
  .append("text")
  .attr("text-anchor", "middle")
  .attr("y", -6)
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .style("font-weight", "600")
  .text((d) => d[CATEGORY]);

legend
  .append("text")
  .attr("text-anchor", "middle")
  .attr("y", 18)
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text((d) => `${d[COUNT]} (${pct(d[COUNT] / total)})`);
