// anyplot.ai
// crossword-basic: Crossword Puzzle Grid
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
// The puzzle is a monochrome print artefact: paper, ink and rules keep their values in both themes
const PAPER = "#FAF8F1";
const INK = "#1A1A17";
const RULE = "#4A4A44";
const BLOCK = "#"; // blocking-cell symbol in the grid; every other symbol is an entry cell
const NUMBER_SHARE = 0.3; // clue-number size as a share of the cell, leaves room for a letter
const HEADER_H = 84;
const BOARD_PAD = 28;

// Columns: set these to your data's column names
const GRID = "Grid"; // role: grid

// Data: replace this block with your own records, one object per row
// 15 × 15 newspaper-style grid, one string per row: "#" blocks, "." takes a letter
const data = [
  "....#.....#....",
  "....#.....#....",
  "....#.....#....",
  "##.............",
  "......##.......",
  "...#.......#...",
  "........#......",
  "##...#...#...##",
  "......#........",
  "...#.......#...",
  ".......##......",
  ".............##",
  "....#.....#....",
  "....#.....#....",
  "....#.....#....",
].map((line) => ({ [GRID]: line }));

// Plot: reads only data and the constants above
const rows = data.map((d) => d[GRID]);
const rowCount = rows.length;
const colCount = Math.max(...rows.map((row) => row.length));
const isEntry = rows.map((row) => Array.from({ length: colCount }, (_, c) => c < row.length && row[c] !== BLOCK));

// A cell gets the next clue number, in reading order, when it starts an across or a down word:
// open itself, closed (or the edge) before it and open after it
const cells: { r: number; c: number; entry: boolean; number: number | null }[] = [];
let nextNumber = 1;
let acrossCount = 0;
let downCount = 0;
for (let r = 0; r < rowCount; r += 1) {
  for (let c = 0; c < colCount; c += 1) {
    const entry = isEntry[r][c];
    const startsAcross = entry && !(isEntry[r][c - 1] ?? false) && (isEntry[r][c + 1] ?? false);
    const startsDown = entry && !(isEntry[r - 1]?.[c] ?? false) && (isEntry[r + 1]?.[c] ?? false);
    acrossCount += startsAcross ? 1 : 0;
    downCount += startsDown ? 1 : 0;
    cells.push({ r, c, entry, number: startsAcross || startsDown ? nextNumber++ : null });
  }
}
const blockCount = cells.filter((cell) => !cell.entry).length;
const symmetric = cells.every((cell) => cell.entry === isEntry[rowCount - 1 - cell.r][colCount - 1 - cell.c]);

// Square cells: the board takes the largest cell size that fits, centred in the drawing space
const { width: W, height: H } = window.ANYPLOT_SIZE;
const cellSize = Math.min((W - 2 * BOARD_PAD) / colCount, (H - HEADER_H - 2 * BOARD_PAD) / rowCount);

const TITLE = "crossword-basic · javascript · muix · anyplot.ai";
const subtitle = `${rowCount} × ${colCount} grid · ${blockCount} blocking cells${symmetric ? " in 180° rotational symmetry" : ""} · ${acrossCount} across and ${downCount} down entries`;

// One scatter series per cell kind: each point sits at its (column, row), drawn as a square cell
const entryCells = cells.filter((cell) => cell.entry);
const blockCells = cells.filter((cell) => !cell.entry);
const cellsById: Record<string, typeof cells> = { entry: entryCells, block: blockCells };

// Marker slot: a scatter marker drawn as a full cell square, with its clue number in the corner
function CellMarker({ seriesId, dataIndex, x, y, color }: { seriesId: string; dataIndex: number; x: number; y: number; color: string }) {
  const cell = cellsById[seriesId][dataIndex];
  return (
    <g transform={`translate(${x - cellSize / 2}, ${y - cellSize / 2})`}>
      <rect width={cellSize} height={cellSize} fill={color} stroke={RULE} strokeWidth={1.5} />
      {cell.number !== null && (
        <text x={cellSize * 0.09} y={cellSize * 0.08} fontSize={cellSize * NUMBER_SHARE} fontWeight={600} fill={INK} dominantBaseline="hanging">
          {cell.number}
        </text>
      )}
    </g>
  );
}

export default function Chart() {
  return (
    <Box sx={{ width: W, height: H, bgcolor: t.pageBg, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <Box sx={{ height: HEADER_H, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: "6px", pt: "8px" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, lineHeight: 1.2 }}>{subtitle}</Typography>
      </Box>
      <Box sx={{ flex: 1, display: "flex", alignItems: "center" }}>
        {/* Board frame in theme chrome, so edge blocks stay distinct from a dark page */}
        <Box sx={{ outline: `3px solid ${t.inkSoft}`, lineHeight: 0 }}>
          <ChartsContainer
            width={cellSize * colCount}
            height={cellSize * rowCount}
            skipAnimation
            margin={0}
            series={[
              { id: "entry", type: "scatter", data: entryCells.map((cell) => ({ id: `${cell.r}-${cell.c}`, x: cell.c, y: cell.r })), color: PAPER },
              { id: "block", type: "scatter", data: blockCells.map((cell) => ({ id: `${cell.r}-${cell.c}`, x: cell.c, y: cell.r })), color: INK },
            ]}
            xAxis={[{ id: "column", min: -0.5, max: colCount - 0.5, position: "none" }]}
            yAxis={[{ id: "row", min: -0.5, max: rowCount - 0.5, reverse: true, position: "none" }]}
          >
            <ScatterPlot slots={{ marker: CellMarker }} />
          </ChartsContainer>
        </Box>
      </Box>
    </Box>
  );
}
