// anyplot.ai
// facet-grid: Faceted Grid Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SUNLIGHT = "Sunlight (hours / day)"; // role: x
const LEAF_AREA = "Leaf Area (cm²)"; // role: y
const WATER = "Water"; // role: row_facet
const FERTILIZER = "Fertilizer"; // role: col_facet

// Data: replace this block with your own records, one object per row
const data = (() => {
  const out = [];
  // Deterministic LCG PRNG (the browser has no seeded RNG)
  let state = 42;
  const rand = () => {
    state = (1103515245 * state + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const waterEffect = { "Low water": 0, "High water": 9 };
  const fertEffect = { "No fertilizer": 0, Organic: 6, Synthetic: 12 };
  for (const water of Object.keys(waterEffect)) {
    for (const fert of Object.keys(fertEffect)) {
      for (let i = 0; i < 45; i++) {
        const sunlight = 4 + rand() * 8;
        const leafArea = Math.max(
          4,
          18 + waterEffect[water] + fertEffect[fert] + 3.4 * (sunlight - 4) + randNormal() * 4,
        );
        out.push({ [SUNLIGHT]: sunlight, [LEAF_AREA]: leafArea, [WATER]: water, [FERTILIZER]: fert });
      }
    }
  }
  return out;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SUNLIGHT] != null && d[LEAF_AREA] != null);
const waterLevels = [...new Set(rows.map((d) => d[WATER]))];
const fertilizers = [...new Set(rows.map((d) => d[FERTILIZER]))];
const nCols = fertilizers.length;
const nRows = waterLevels.length;

// Layout
const margin = { top: 92, right: 92, bottom: 86, left: 96 };
const stripTop = 34;
const cellGap = 28;
const gridLeft = margin.left;
const gridTop = margin.top + stripTop;
const gridWidth = width - margin.left - margin.right;
const gridHeight = height - margin.top - stripTop - margin.bottom;
const cellWidth = (gridWidth - (nCols - 1) * cellGap) / nCols;
const cellHeight = (gridHeight - (nRows - 1) * cellGap) / nRows;

// Shared scales (same axes across every facet)
const x = d3
  .scaleLinear()
  .domain(d3.extent(rows, (d) => d[SUNLIGHT]))
  .nice()
  .range([0, cellWidth]);
const y = d3
  .scaleLinear()
  .domain(d3.extent(rows, (d) => d[LEAF_AREA]))
  .nice()
  .range([cellHeight, 0]);
const xTicks = x.ticks(4);
const yTicks = y.ticks(4);

// Per-facet least-squares trend across the shared x domain
function trendLine(points) {
  const mx = d3.mean(points, (d) => d[SUNLIGHT]);
  const my = d3.mean(points, (d) => d[LEAF_AREA]);
  const slope =
    d3.sum(points, (d) => (d[SUNLIGHT] - mx) * (d[LEAF_AREA] - my)) /
    d3.sum(points, (d) => (d[SUNLIGHT] - mx) ** 2);
  return x.domain().map((sx) => ({ [SUNLIGHT]: sx, [LEAF_AREA]: my + slope * (sx - mx) }));
}
const trendPath = d3
  .line()
  .x((d) => x(d[SUNLIGHT]))
  .y((d) => y(d[LEAF_AREA]));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("facet-grid · javascript · d3 · anyplot.ai");

// Shared axis titles
svg
  .append("text")
  .attr("x", gridLeft + gridWidth / 2)
  .attr("y", height - 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(SUNLIGHT);

svg
  .append("text")
  .attr("x", 26)
  .attr("y", gridTop + gridHeight / 2)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .attr("transform", `rotate(-90, 26, ${gridTop + gridHeight / 2})`)
  .text(LEAF_AREA);

// Column facet strips
fertilizers.forEach((fert, c) => {
  const cx = gridLeft + c * (cellWidth + cellGap);
  svg
    .append("rect")
    .attr("x", cx)
    .attr("y", margin.top)
    .attr("width", cellWidth)
    .attr("height", stripTop)
    .attr("fill", t.elevatedBg);
  svg
    .append("text")
    .attr("x", cx + cellWidth / 2)
    .attr("y", margin.top + stripTop / 2)
    .attr("dy", "0.32em")
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "14px")
    .style("font-weight", "600")
    .text(fert);
});

// Row facet strips
const rowStripX = gridLeft + gridWidth + 8;
const rowStripWidth = margin.right - 8;
waterLevels.forEach((water, r) => {
  const cy = gridTop + r * (cellHeight + cellGap);
  svg
    .append("rect")
    .attr("x", rowStripX)
    .attr("y", cy)
    .attr("width", rowStripWidth)
    .attr("height", cellHeight)
    .attr("fill", t.elevatedBg);
  svg
    .append("text")
    .attr("x", rowStripX + rowStripWidth / 2)
    .attr("y", cy + cellHeight / 2)
    .attr("dy", "0.32em")
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "14px")
    .style("font-weight", "600")
    .attr("transform", `rotate(-90, ${rowStripX + rowStripWidth / 2}, ${cy + cellHeight / 2})`)
    .text(water);
});

// Facet panels (scatter cells)
waterLevels.forEach((water, r) => {
  fertilizers.forEach((fert, c) => {
    const cellX = gridLeft + c * (cellWidth + cellGap);
    const cellY = gridTop + r * (cellHeight + cellGap);
    const cell = svg.append("g").attr("transform", `translate(${cellX},${cellY})`);

    cell
      .selectAll(".gridline-y")
      .data(yTicks)
      .join("line")
      .attr("x1", 0)
      .attr("x2", cellWidth)
      .attr("y1", (d) => y(d))
      .attr("y2", (d) => y(d))
      .attr("stroke", t.grid);
    cell
      .selectAll(".gridline-x")
      .data(xTicks)
      .join("line")
      .attr("y1", 0)
      .attr("y2", cellHeight)
      .attr("x1", (d) => x(d))
      .attr("x2", (d) => x(d))
      .attr("stroke", t.grid);

    // tick labels only on the outer edges (scales are shared)
    if (r === nRows - 1) {
      cell
        .selectAll(".xtick")
        .data(xTicks)
        .join("text")
        .attr("x", (d) => x(d))
        .attr("y", cellHeight + 22)
        .attr("text-anchor", "middle")
        .attr("fill", t.inkSoft)
        .style("font-size", "14px")
        .text((d) => d);
    }
    if (c === 0) {
      cell
        .selectAll(".ytick")
        .data(yTicks)
        .join("text")
        .attr("x", -10)
        .attr("y", (d) => y(d))
        .attr("dy", "0.32em")
        .attr("text-anchor", "end")
        .attr("fill", t.inkSoft)
        .style("font-size", "14px")
        .text((d) => d);
    }

    const facetData = rows.filter((d) => d[WATER] === water && d[FERTILIZER] === fert);
    if (facetData.length > 1) {
      cell
        .append("path")
        .datum(trendLine(facetData))
        .attr("d", trendPath)
        .attr("fill", "none")
        .attr("stroke", t.ink)
        .attr("stroke-opacity", 0.35)
        .attr("stroke-width", 2)
        .attr("stroke-dasharray", "5,4");
    }

    cell
      .selectAll("circle")
      .data(facetData)
      .join("circle")
      .attr("cx", (d) => x(d[SUNLIGHT]))
      .attr("cy", (d) => y(d[LEAF_AREA]))
      .attr("r", 4.5)
      .attr("fill", t.palette[0])
      .attr("fill-opacity", 0.75)
      .attr("stroke", t.pageBg)
      .attr("stroke-width", 0.5);
  });
});
