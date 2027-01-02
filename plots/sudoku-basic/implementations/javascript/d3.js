// anyplot.ai
// sudoku-basic: Basic Sudoku Grid
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Data: the puzzle as rows of digits, 0 marks an empty cell
const data = [
  [5, 3, 0, 0, 7, 0, 0, 0, 0],
  [6, 0, 0, 1, 9, 5, 0, 0, 0],
  [0, 9, 8, 0, 0, 0, 0, 6, 0],
  [8, 0, 0, 0, 6, 0, 0, 0, 3],
  [4, 0, 0, 8, 0, 3, 0, 0, 1],
  [7, 0, 0, 0, 2, 0, 0, 0, 6],
  [0, 6, 0, 0, 0, 0, 2, 8, 0],
  [0, 0, 0, 4, 1, 9, 0, 0, 5],
  [0, 0, 0, 0, 8, 0, 0, 7, 9],
];

// Plot
const size = data.length;
const box = Math.round(Math.sqrt(size));

// Layout: title area at top, centered grid below
const titleAreaH = 80;
const padSide = 75;
const padBottom = 60;
const availW = width - 2 * padSide;
const availH = height - titleAreaH - padBottom;
const cellSize = Math.floor(Math.min(availW, availH) / size);
const gridSize = cellSize * size;
const gridLeft = (width - gridSize) / 2;
const gridTop = titleAreaH + (availH - gridSize) / 2;

// SVG mount
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

const g = svg.append("g").attr("transform", `translate(${gridLeft},${gridTop})`);

// Alternating 3×3 box region fills — checkerboard subtle elevation
g.selectAll("rect.box")
  .data(d3.range(box * box).filter(i => ((i % box) + Math.floor(i / box)) % 2 === 0))
  .join("rect")
  .attr("class", "box")
  .attr("x", i => (i % box) * cellSize * box)
  .attr("y", i => Math.floor(i / box) * cellSize * box)
  .attr("width", cellSize * box)
  .attr("height", cellSize * box)
  .attr("fill", t.elevatedBg)
  .attr("opacity", 0.5);

// Vertical grid lines — D3 data-join over line indices
g.selectAll("line.v-line")
  .data(d3.range(size + 1))
  .join("line")
  .attr("class", "v-line")
  .attr("x1", i => i * cellSize).attr("y1", 0)
  .attr("x2", i => i * cellSize).attr("y2", gridSize)
  .attr("stroke", i => i % box === 0 ? t.ink : t.inkSoft)
  .attr("stroke-width", i => i % box === 0 ? 3.5 : 0.75)
  .attr("stroke-linecap", "square");

// Horizontal grid lines — D3 data-join over line indices
g.selectAll("line.h-line")
  .data(d3.range(size + 1))
  .join("line")
  .attr("class", "h-line")
  .attr("x1", 0).attr("y1", i => i * cellSize)
  .attr("x2", gridSize).attr("y2", i => i * cellSize)
  .attr("stroke", i => i % box === 0 ? t.ink : t.inkSoft)
  .attr("stroke-width", i => i % box === 0 ? 3.5 : 0.75)
  .attr("stroke-linecap", "square");

// Given numbers (clues) — D3 data-join over flat non-zero cells
const cells = data.flatMap((row, ri) =>
  row.map((v, ci) => ({ v, ri, ci }))
).filter(d => d.v);

const fs = Math.round(cellSize * 0.52);
g.selectAll("text.cell-num")
  .data(cells)
  .join("text")
  .attr("class", "cell-num")
  .attr("x", d => d.ci * cellSize + cellSize / 2)
  .attr("y", d => d.ri * cellSize + cellSize / 2)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", t.ink)
  .style("font-size", `${fs}px`)
  .style("font-weight", "700")
  .style("font-family", "Georgia, 'Times New Roman', serif")
  .text(d => d.v)
  .append("title")
  .text(d => `Row ${d.ri + 1}, column ${d.ci + 1}: ${d.v}`);

// Title
const titleText = "sudoku-basic · javascript · d3 · anyplot.ai";
const n = titleText.length;
const titleSize = n > 67 ? Math.max(Math.round(22 * 67 / n), 14) : 22;

svg.append("text")
  .attr("x", width / 2).attr("y", titleAreaH * 0.55)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleSize}px`)
  .style("font-weight", "600")
  .text(titleText);
