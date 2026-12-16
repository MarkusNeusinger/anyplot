// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-23
//# anyplot-orientation: square
import { ScatterChart } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const QUIET_ZONE = 2; // modules of blank margin (spec requires >= 1)
const TITLE_HEIGHT = 64;
const CAPTION_HEIGHT = 48;
const OUTER_MARGIN = 40;
const CARD_PADDING = 32;
// Barcode symbology is black on white in both themes; only the page chrome flips
const MODULE_INK = "#1A1A17";
const SYMBOL_TILE = "#FAF8F1";

// Columns: set these to your data's column names
const CONTENT = "Content"; // role: content
const SIZE = "Size"; // role: size

// Data: replace this block with your own records, one object per row
const data = [{ [CONTENT]: "PCB-SN:48291X7A", [SIZE]: "24x24" }];

// Plot: reads only data and the constants above
const encodedText = String(data[0][CONTENT]);
const moduleCount = parseInt(String(data[0][SIZE]).split("x")[0], 10) || 24;
const TITLE = "datamatrix-basic · javascript · muix · anyplot.ai";
const CAPTION = `Part marking "${encodedText}" · ${moduleCount}×${moduleCount} modules · ECC 200`;

// ECC 200 square symbols with a single data region: side -> [data codewords, ECC codewords]
const SQUARE_SIZES = { 10: [3, 5], 12: [5, 7], 14: [8, 10], 16: [12, 12], 18: [18, 14], 20: [22, 18], 22: [30, 20], 24: [36, 24], 26: [44, 28] };

// ASCII encodation: digit pairs become 130 + value, any other character becomes code + 1
const codewords = [];
for (let i = 0; i < encodedText.length; i++) {
  const pair = encodedText.slice(i, i + 2);
  if (/^\d\d$/.test(pair)) {
    codewords.push(130 + parseInt(pair, 10));
    i++;
  } else codewords.push(encodedText.charCodeAt(i) + 1);
}
const [dataCount, eccCount] = SQUARE_SIZES[moduleCount];
const dataWords = codewords.length;
// Pad codewords: 129, then the 253-state pseudo-random sequence
while (codewords.length < dataCount) {
  const position = codewords.length + 1;
  const padded = 129 + ((149 * position) % 253) + 1;
  codewords.push(position === dataWords + 1 ? 129 : padded > 254 ? padded - 254 : padded);
}

// Reed-Solomon over GF(256), primitive polynomial 301 (x^8+x^5+x^3+x^2+1), roots 2^1..2^n
const EXP = new Array(512);
const LOG = new Array(256);
for (let i = 0, x = 1; i < 255; i++) {
  EXP[i] = EXP[i + 255] = x;
  LOG[x] = i;
  x <<= 1;
  if (x & 256) x ^= 301;
}
const gfMul = (a, b) => (a && b ? EXP[LOG[a] + LOG[b]] : 0);
let generator = [1];
for (let i = 1; i <= eccCount; i++) {
  const next = new Array(generator.length + 1).fill(0);
  generator.forEach((g, j) => {
    next[j] ^= g;
    next[j + 1] ^= gfMul(g, EXP[i]);
  });
  generator = next;
}
const ecc = new Array(eccCount).fill(0);
for (const word of codewords) {
  const lead = word ^ ecc[0];
  ecc.shift();
  ecc.push(0);
  generator.slice(1).forEach((g, j) => (ecc[j] ^= gfMul(g, lead)));
}
const stream = [...codewords, ...ecc];

// Module placement in the data region (ISO/IEC 16022 annex F, the "utah" walk)
const nrow = moduleCount - 2;
const ncol = moduleCount - 2;
const region = Array.from({ length: nrow }, () => new Array(ncol).fill(-1));
const placeBit = (row, col, pos, bit) => {
  if (row < 0) {
    row += nrow;
    col += 4 - ((nrow + 4) % 8);
  }
  if (col < 0) {
    col += ncol;
    row += 4 - ((ncol + 4) % 8);
  }
  region[row][col] = (stream[pos] >> (8 - bit)) & 1;
};
const placeUtah = (row, col, pos) => {
  [[-2, -2], [-2, -1], [-1, -2], [-1, -1], [-1, 0], [0, -2], [0, -1], [0, 0]].forEach(([dr, dc], k) =>
    placeBit(row + dr, col + dc, pos, k + 1),
  );
};
const placeCorner = (cells, pos) => cells.forEach(([r, c], k) => placeBit(r, c, pos, k + 1));
let walkRow = 4;
let walkCol = 0;
let pos = 0;
do {
  if (walkRow === nrow && walkCol === 0) {
    placeCorner([[nrow - 1, 0], [nrow - 1, 1], [nrow - 1, 2], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1], [2, ncol - 1], [3, ncol - 1]], pos++);
  }
  if (walkRow === nrow - 2 && walkCol === 0 && ncol % 4 !== 0) {
    placeCorner([[nrow - 3, 0], [nrow - 2, 0], [nrow - 1, 0], [0, ncol - 4], [0, ncol - 3], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1]], pos++);
  }
  if (walkRow === nrow - 2 && walkCol === 0 && ncol % 4 === 0 && ncol % 8 !== 0) {
    placeCorner([[nrow - 3, 0], [nrow - 2, 0], [nrow - 1, 0], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1], [2, ncol - 1], [3, ncol - 1]], pos++);
  }
  if (walkRow === nrow + 4 && walkCol === 2 && ncol % 8 === 0) {
    placeCorner([[nrow - 1, 0], [nrow - 1, ncol - 1], [0, ncol - 3], [0, ncol - 2], [0, ncol - 1], [1, ncol - 3], [1, ncol - 2], [1, ncol - 1]], pos++);
  }
  do {
    if (walkRow < nrow && walkCol >= 0 && region[walkRow][walkCol] < 0) placeUtah(walkRow, walkCol, pos++);
    walkRow -= 2;
    walkCol += 2;
  } while (walkRow >= 0 && walkCol < ncol);
  walkRow += 1;
  walkCol += 3;
  do {
    if (walkRow >= 0 && walkCol < ncol && region[walkRow][walkCol] < 0) placeUtah(walkRow, walkCol, pos++);
    walkRow += 2;
    walkCol -= 2;
  } while (walkRow < nrow && walkCol >= 0);
  walkRow += 3;
  walkCol += 1;
} while (walkRow < nrow || walkCol < ncol);
// Unused lower-right corner modules take the fixed fill pattern
if (region[nrow - 1][ncol - 1] < 0) region[nrow - 1][ncol - 1] = region[nrow - 2][ncol - 2] = 1;

// Symbol grid: finder L on the left column and bottom row, clock on top and right
const GRID = Array.from({ length: moduleCount }, () => new Array(moduleCount).fill(0));
for (let r = 0; r < moduleCount; r++) {
  GRID[r][0] = 1;
  GRID[r][moduleCount - 1] = (moduleCount - 1 - r) % 2 === 0 ? 1 : 0;
}
for (let c = 0; c < moduleCount; c++) {
  GRID[moduleCount - 1][c] = 1;
  GRID[0][c] = c % 2 === 0 ? 1 : 0;
}
for (let r = 0; r < nrow; r++) {
  for (let c = 0; c < ncol; c++) GRID[r + 1][c + 1] = Math.max(region[r][c], 0);
}

// One scatter point per black module, at the module centre (y grows upward)
const blackModules = [];
GRID.forEach((row, r) =>
  row.forEach((on, c) => {
    if (on) blackModules.push({ x: c + 0.5, y: moduleCount - r - 0.5, id: `${r}-${c}` });
  }),
);
const AXIS_LIMITS = { min: -QUIET_ZONE, max: moduleCount + QUIET_ZONE, position: "none" };

// Square marker: the library hands each point its size (half a module); the slot draws it as a square
function ModuleMarker({ x, y, size, color }) {
  return (
    <rect
      x={x - size - 0.3}
      y={y - size - 0.3}
      width={size * 2 + 0.6}
      height={size * 2 + 0.6}
      fill={color}
      shapeRendering="crispEdges"
    />
  );
}

export default function Chart() {
  const size = window.ANYPLOT_SIZE;
  const cardSide = Math.min(
    size.width,
    size.height - TITLE_HEIGHT - CAPTION_HEIGHT - OUTER_MARGIN * 2,
  );
  const matrixSide = cardSide - CARD_PADDING * 2;

  return (
    <div
      style={{
        width: size.width,
        height: size.height,
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div
        style={{
          height: TITLE_HEIGHT,
          lineHeight: `${TITLE_HEIGHT}px`,
          paddingLeft: 24,
          fontSize: 22,
          fontWeight: 500,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <div
        style={{
          flex: 1,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            width: cardSide,
            height: cardSide,
            boxSizing: "border-box",
            padding: CARD_PADDING,
            backgroundColor: SYMBOL_TILE,
            border: `1px solid ${t.grid}`,
            borderRadius: 20,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <ScatterChart
            width={matrixSide}
            height={matrixSide}
            series={[
              {
                id: "modules",
                label: "Black modules",
                data: blackModules,
                color: MODULE_INK,
                markerSize: matrixSide / (moduleCount + QUIET_ZONE * 2) / 2,
              },
            ]}
            xAxis={[AXIS_LIMITS]}
            yAxis={[AXIS_LIMITS]}
            slots={{ marker: ModuleMarker }}
            margin={{ top: 0, right: 0, bottom: 0, left: 0 }}
            hideLegend
            skipAnimation
          />
        </div>
      </div>
      <div
        style={{
          height: CAPTION_HEIGHT,
          lineHeight: `${CAPTION_HEIGHT}px`,
          textAlign: "center",
          fontSize: 16,
          color: t.inkSoft,
        }}
      >
        {CAPTION}
      </div>
    </div>
  );
}
