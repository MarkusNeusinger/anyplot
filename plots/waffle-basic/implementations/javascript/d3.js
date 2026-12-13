// anyplot.ai
// waffle-basic: Basic Waffle Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const GRID_COLS = 10; // standard 10x10 waffle: one square = 1% of the whole

// Columns: set these to your data's column names
const CATEGORY = "Category"; // role: category
const VALUE = "Share of budget (%)"; // role: value

// Data: replace this block with your own records, one object per row
// Marketing budget allocation across spending categories, values sum to 100.
const data = [
  { [CATEGORY]: "Digital Advertising", [VALUE]: 32 },
  { [CATEGORY]: "Content Marketing", [VALUE]: 24 },
  { [CATEGORY]: "Events & Sponsorships", [VALUE]: 18 },
  { [CATEGORY]: "Public Relations", [VALUE]: 14 },
  { [CATEGORY]: "Tools & Software", [VALUE]: 12 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VALUE] != null);
const color = d3.scaleOrdinal().domain(rows.map((d) => d[CATEGORY])).range(t.palette);

// Expand into one cell per whole square, in category order, filled row by row.
const cells = rows
  .flatMap((d) => Array(Math.round(d[VALUE])).fill(d[CATEGORY]))
  .map((category, i) => ({ category, row: Math.floor(i / GRID_COLS), col: i % GRID_COLS }));
const gridRows = Math.ceil(cells.length / GRID_COLS);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Soft drop shadow for the grid group
const shadow = svg.append("defs").append("filter")
  .attr("id", "waffleShadow").attr("x", "-20%").attr("y", "-20%").attr("width", "140%").attr("height", "140%");
shadow.append("feDropShadow")
  .attr("dx", 0).attr("dy", 2).attr("stdDeviation", 3)
  .attr("flood-color", "#000000").attr("flood-opacity", 0.16);

// Title
svg.append("text").attr("x", width / 2).attr("y", 64).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("waffle-basic · javascript · d3 · anyplot.ai");

// Waffle grid
const marginTop = 140;
const legendHeight = 220;
const sideMargin = 100;
const availableWidth = width - 2 * sideMargin;
const availableHeight = height - marginTop - legendHeight;
const gridSize = Math.min(availableWidth, availableHeight);
const cellGap = 4;
const cellSize = (gridSize - (GRID_COLS - 1) * cellGap) / GRID_COLS;
const gridW = GRID_COLS * cellSize + (GRID_COLS - 1) * cellGap;
const gridH = gridRows * cellSize + (gridRows - 1) * cellGap;

svg.append("g")
  .attr("transform", `translate(${(width - gridW) / 2},${marginTop})`)
  .attr("filter", "url(#waffleShadow)")
  .selectAll("rect").data(cells).join("rect")
  .attr("x", (d) => d.col * (cellSize + cellGap))
  .attr("y", (d) => d.row * (cellSize + cellGap))
  .attr("width", cellSize)
  .attr("height", cellSize)
  .attr("rx", 3)
  .attr("fill", (d) => color(d.category));

// Legend: category names with their percentages, wrapped into centered rows
const legendY = marginTop + gridH + 64;
const swatchSize = 25;
const itemGap = 34;
const legendRowGap = 46;
const legendFontSize = "19px";
const labelOf = (d) => `${d[CATEGORY]} (${d[VALUE]}%)`;

const legend = svg.append("g").attr("transform", `translate(0,${legendY})`);

// Measure each item's text width first so items can be centered as a group.
const measure = legend.append("text").style("font-size", legendFontSize).attr("opacity", 0);
const itemWidths = rows.map((d) => {
  measure.text(labelOf(d));
  return swatchSize + 10 + measure.node().getComputedTextLength();
});
measure.remove();

// Greedy-wrap legend items into rows that fit within the available width.
const legendRows = [[]];
let rowWidth = 0;
rows.forEach((d, i) => {
  const current = legendRows[legendRows.length - 1];
  const added = current.length === 0 ? itemWidths[i] : itemWidths[i] + itemGap;
  if (current.length > 0 && rowWidth + added > availableWidth) {
    legendRows.push([i]);
    rowWidth = itemWidths[i];
  } else {
    current.push(i);
    rowWidth += added;
  }
});

legendRows.forEach((indices, r) => {
  const rowTotalWidth = indices.reduce((sum, i) => sum + itemWidths[i], 0) + itemGap * (indices.length - 1);
  let cursorX = (width - rowTotalWidth) / 2;
  const rowY = r * (swatchSize + legendRowGap);

  indices.forEach((i) => {
    const d = rows[i];
    const item = legend.append("g").attr("transform", `translate(${cursorX},${rowY})`);
    item.append("rect")
      .attr("width", swatchSize).attr("height", swatchSize)
      .attr("rx", 3)
      .attr("fill", color(d[CATEGORY]));
    item.append("text")
      .attr("x", swatchSize + 10).attr("y", swatchSize / 2)
      .attr("dominant-baseline", "middle")
      .attr("fill", t.ink).style("font-size", legendFontSize)
      .text(labelOf(d));
    cursorX += itemWidths[i] + itemGap;
  });
});
