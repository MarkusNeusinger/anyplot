// anyplot.ai
// sudoku-basic: Basic Sudoku Grid
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import { ScatterChart } from "@mui/x-charts/ScatterChart";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { useDrawingArea } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ROW = "Row"; // role: extra
const COLUMN = "Column"; // role: extra
const DIGIT = "Digit"; // role: grid

// Constants
const THIN = 1; // cell line width (px)
const THICK = 4; // box border width (px)
const DIGIT_SHARE = 0.56; // digit height as a share of the cell side
const HEADER_H = 96;
const PAD = 40;

// Data: the puzzle's givens, one record per given cell (rows and columns count from 1, from the top left)
const data = [
  { [ROW]: 1, [COLUMN]: 1, [DIGIT]: 5 }, { [ROW]: 1, [COLUMN]: 2, [DIGIT]: 3 }, { [ROW]: 1, [COLUMN]: 5, [DIGIT]: 7 },
  { [ROW]: 2, [COLUMN]: 1, [DIGIT]: 6 }, { [ROW]: 2, [COLUMN]: 4, [DIGIT]: 1 }, { [ROW]: 2, [COLUMN]: 5, [DIGIT]: 9 }, { [ROW]: 2, [COLUMN]: 6, [DIGIT]: 5 },
  { [ROW]: 3, [COLUMN]: 2, [DIGIT]: 9 }, { [ROW]: 3, [COLUMN]: 3, [DIGIT]: 8 }, { [ROW]: 3, [COLUMN]: 8, [DIGIT]: 6 },
  { [ROW]: 4, [COLUMN]: 1, [DIGIT]: 8 }, { [ROW]: 4, [COLUMN]: 5, [DIGIT]: 6 }, { [ROW]: 4, [COLUMN]: 9, [DIGIT]: 3 },
  { [ROW]: 5, [COLUMN]: 1, [DIGIT]: 4 }, { [ROW]: 5, [COLUMN]: 4, [DIGIT]: 8 }, { [ROW]: 5, [COLUMN]: 6, [DIGIT]: 3 }, { [ROW]: 5, [COLUMN]: 9, [DIGIT]: 1 },
  { [ROW]: 6, [COLUMN]: 1, [DIGIT]: 7 }, { [ROW]: 6, [COLUMN]: 5, [DIGIT]: 2 }, { [ROW]: 6, [COLUMN]: 9, [DIGIT]: 6 },
  { [ROW]: 7, [COLUMN]: 2, [DIGIT]: 6 }, { [ROW]: 7, [COLUMN]: 7, [DIGIT]: 2 }, { [ROW]: 7, [COLUMN]: 8, [DIGIT]: 8 },
  { [ROW]: 8, [COLUMN]: 4, [DIGIT]: 4 }, { [ROW]: 8, [COLUMN]: 5, [DIGIT]: 1 }, { [ROW]: 8, [COLUMN]: 6, [DIGIT]: 9 }, { [ROW]: 8, [COLUMN]: 9, [DIGIT]: 5 },
  { [ROW]: 9, [COLUMN]: 5, [DIGIT]: 8 }, { [ROW]: 9, [COLUMN]: 8, [DIGIT]: 7 }, { [ROW]: 9, [COLUMN]: 9, [DIGIT]: 9 },
];

// Plot: reads only data and the constants above
const N = Math.max(...data.map((d) => Math.max(d[ROW], d[COLUMN]))); // grid side
const BOX = Math.round(Math.sqrt(N)); // a 9×9 grid splits into 3×3 boxes
// each given is a scatter point at its cell centre; the marker slot draws its digit
const givens = data.map((d) => ({ id: `${d[ROW]}-${d[COLUMN]}`, x: d[COLUMN] - 0.5, y: d[ROW] - 0.5, value: d[DIGIT] }));
const valueById = Object.fromEntries(givens.map((g) => [g.id, g.value]));
const boundaries = Array.from({ length: N + 1 }, (_, i) => i);
const thinAt = boundaries.filter((i) => i % BOX !== 0);
const thickAt = boundaries.filter((i) => i % BOX === 0);

const TITLE = "sudoku-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `${N} × ${N} grid in ${BOX} × ${BOX} boxes · ${givens.length} givens · ${N * N - givens.length} empty cells`;

// Scatter marker slot: the digit of a given, centred on its cell
function DigitMarker({ x, y, dataIndex }) {
  const { width } = useDrawingArea();
  const cell = width / N;
  return (
    <text
      x={x}
      y={y}
      textAnchor="middle"
      dominantBaseline="central"
      fontSize={cell * DIGIT_SHARE}
      fontWeight={600}
      fill={t.ink}
      pointerEvents="none"
    >
      {valueById[givens[dataIndex].id]}
    </text>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const side = Math.min(width, height - HEADER_H);
  const axis = { min: 0, max: N, position: "none" };

  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <Box sx={{ height: HEADER_H, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: "6px", pt: "8px" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, lineHeight: 1.2 }}>{SUBTITLE}</Typography>
      </Box>
      <ScatterChart
        width={side}
        height={side}
        margin={{ top: PAD, right: PAD, bottom: PAD, left: PAD }}
        skipAnimation
        hideLegend
        disableVoronoi
        slots={{ marker: DigitMarker }}
        series={[{ id: "givens", data: givens, color: t.ink }]}
        xAxis={[{ id: "col", ...axis }]}
        yAxis={[{ id: "row", ...axis, reverse: true }]}
      >
        {/* thin cell lines first, so the thick box borders paint over them where they meet */}
        {thinAt.map((i) => (
          <ChartsReferenceLine key={`vx${i}`} x={i} lineStyle={{ stroke: t.inkSoft, strokeWidth: THIN }} />
        ))}
        {thinAt.map((i) => (
          <ChartsReferenceLine key={`hy${i}`} y={i} lineStyle={{ stroke: t.inkSoft, strokeWidth: THIN }} />
        ))}
        {thickAt.map((i) => (
          <ChartsReferenceLine key={`bx${i}`} x={i} lineStyle={{ stroke: t.ink, strokeWidth: THICK }} />
        ))}
        {thickAt.map((i) => (
          <ChartsReferenceLine key={`by${i}`} y={i} lineStyle={{ stroke: t.ink, strokeWidth: THICK }} />
        ))}
      </ScatterChart>
    </Box>
  );
}
