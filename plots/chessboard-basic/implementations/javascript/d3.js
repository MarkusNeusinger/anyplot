// anyplot.ai
// chessboard-basic: Chess Board Grid Visualization
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-01

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Board colors stay fixed across themes — like a physical board, not
// chrome — only labels, frame and bezel adapt to ANYPLOT_THEME.
const LIGHT_SQUARE = "#EDE0C8";
const DARK_SQUARE = "#8B5A2B";

// Columns: set these to your data's column names
const FILE = "File"; // role: columns
const RANK = "Rank"; // role: rows

// Data: replace this block with your own records, one object per square.
// Files a-h run left to right, ranks 1-8 bottom to top; h1 and a8 are
// light squares, matching standard chess board orientation.
const data = [];
for (const file of ["a", "b", "c", "d", "e", "f", "g", "h"]) {
  for (const rank of ["1", "2", "3", "4", "5", "6", "7", "8"]) {
    data.push({ [FILE]: file, [RANK]: rank });
  }
}

// Plot: reads only data and the constants above
// --- Layout --------------------------------------------------------------
// A bezel around the board (like a wooden surround under a physical board)
// carries the drop shadow, so the frame itself stays a crisp, classic square.
const margin = { top: 100, right: 50, bottom: 70, left: 70 };
const bezelPad = 64;
const availW = width - margin.left - margin.right;
const availH = height - margin.top - margin.bottom;
const boardSize = Math.min(availW, availH) - bezelPad * 2;
const footprint = boardSize + bezelPad * 2;
const boardLeft = margin.left + (availW - footprint) / 2 + bezelPad;
const boardTop = margin.top + (availH - footprint) / 2 + bezelPad;

// --- Scales -------------------------------------------------------------
// Band scales drive square + label placement; the rank domain is reversed
// so the highest rank lands at the top.
const files = Array.from(new Set(data.map((d) => d[FILE])));
const ranks = Array.from(new Set(data.map((d) => d[RANK])));
const x = d3.scaleBand().domain(files).range([0, boardSize]);
const y = d3.scaleBand().domain([...ranks].reverse()).range([0, boardSize]);

// --- SVG mount -------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Soft drop shadow under the board bezel — flood color rides the theme ink
// token, so it reads as a shadow in light mode and a faint glow in dark mode.
const filter = svg.append("defs").append("filter").attr("id", "board-shadow").attr("x", "-40%").attr("y", "-40%").attr("width", "180%").attr("height", "180%");
filter.append("feDropShadow").attr("dx", 0).attr("dy", 10).attr("stdDeviation", 14).attr("flood-color", t.ink).attr("flood-opacity", 0.25);

// --- Bezel (elevated surface the board rests on) ----------------------------
svg
  .append("rect")
  .attr("x", boardLeft - bezelPad)
  .attr("y", boardTop - bezelPad)
  .attr("width", footprint)
  .attr("height", footprint)
  .attr("rx", 24)
  .attr("fill", t.elevatedBg)
  .attr("filter", "url(#board-shadow)");

const board = svg.append("g").attr("transform", `translate(${boardLeft},${boardTop})`);

// --- Squares -----------------------------------------------------------------
board
  .selectAll("rect")
  .data(data)
  .join("rect")
  .attr("x", (d) => x(d[FILE]))
  .attr("y", (d) => y(d[RANK]))
  .attr("width", x.bandwidth())
  .attr("height", y.bandwidth())
  .attr("fill", (d) => ((files.indexOf(d[FILE]) + ranks.indexOf(d[RANK])) % 2 === 0 ? DARK_SQUARE : LIGHT_SQUARE));

// --- Board frame -------------------------------------------------------------
board
  .append("rect")
  .attr("x", 0)
  .attr("y", 0)
  .attr("width", boardSize)
  .attr("height", boardSize)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2);

// --- File labels (bottom) -------------------------------------------------
board
  .selectAll(".file-label")
  .data(files)
  .join("text")
  .attr("class", "file-label")
  .attr("x", (d) => x(d) + x.bandwidth() / 2)
  .attr("y", boardSize + 42)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "21px")
  .text((d) => d);

// --- Rank labels (left) -------------------------------------------------
board
  .selectAll(".rank-label")
  .data(ranks)
  .join("text")
  .attr("class", "rank-label")
  .attr("x", -32)
  .attr("y", (d) => y(d) + y.bandwidth() / 2)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "21px")
  .text((d) => d);

// --- Title -------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "27px")
  .style("font-weight", "600")
  .text("chessboard-basic · javascript · d3 · anyplot.ai");
