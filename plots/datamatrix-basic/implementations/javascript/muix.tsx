// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-23
//# anyplot-orientation: square
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { useDrawingArea } from "@mui/x-charts/hooks";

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
const CAPTION = `Part marking "${encodedText}" · ${moduleCount}×${moduleCount} modules`;

// ECC 200 encoding. Square symbols of one region and one Reed-Solomon block: size -> [data, ecc] codewords
const ECC200 = { 10: [3, 5], 12: [5, 7], 14: [8, 10], 16: [12, 12], 18: [18, 14], 20: [22, 18], 22: [30, 20], 24: [36, 24], 26: [44, 28] };

function asciiCodewords(text) {
  const words = [];
  for (let i = 0; i < text.length; i++) {
    const pair = text.slice(i, i + 2);
    if (/^\d\d$/.test(pair)) {
      words.push(130 + parseInt(pair, 10));
      i++;
    } else {
      words.push(text.charCodeAt(i) + 1);
    }
  }
  return words;
}

function reedSolomon(words, eccCount) {
  const exp = new Array(512).fill(0);
  const log = new Array(256).fill(0);
  for (let i = 0, x = 1; i < 255; i++) {
    exp[i] = exp[i + 255] = x;
    log[x] = i;
    x <<= 1;
    if (x & 256) x ^= 301;
  }
  const mul = (a, b) => (a && b ? exp[log[a] + log[b]] : 0);
  let gen = [1];
  for (let i = 1; i <= eccCount; i++) {
    const next = new Array(gen.length + 1).fill(0);
    gen.forEach((g, j) => {
      next[j] ^= g;
      next[j + 1] ^= mul(g, exp[i]);
    });
    gen = next;
  }
  const ecc = new Array(eccCount).fill(0);
  for (const w of words) {
    const k = w ^ ecc[0];
    for (let j = 0; j < eccCount; j++) ecc[j] = (j + 1 < eccCount ? ecc[j + 1] : 0) ^ mul(gen[j + 1], k);
  }
  return ecc;
}

// Standard module placement (ISO/IEC 16022, annex F): cell -> 10 * codeword number + bit, bit 1 = MSB
function placeModules(n) {
  const cells = new Array(n * n).fill(-1);
  let chr = 1;
  const put = (r, c, bit) => {
    if (r < 0) {
      r += n;
      c += 4 - ((n + 4) % 8);
    }
    if (c < 0) {
      c += n;
      r += 4 - ((n + 4) % 8);
    }
    cells[r * n + c] = 10 * chr + bit;
  };
  const utah = (r, c) => {
    [[-2, -2], [-2, -1], [-1, -2], [-1, -1], [-1, 0], [0, -2], [0, -1], [0, 0]].forEach(([dr, dc], i) =>
      put(r + dr, c + dc, i + 1),
    );
  };
  const corner = (cs) => cs.forEach(([r, c], i) => put(r, c, i + 1));
  let row = 4;
  let col = 0;
  do {
    if (row === n && col === 0)
      corner([[n - 1, 0], [n - 1, 1], [n - 1, 2], [0, n - 2], [0, n - 1], [1, n - 1], [2, n - 1], [3, n - 1]]), chr++;
    if (row === n - 2 && col === 0 && n % 4)
      corner([[n - 3, 0], [n - 2, 0], [n - 1, 0], [0, n - 4], [0, n - 3], [0, n - 2], [0, n - 1], [1, n - 1]]), chr++;
    if (row === n - 2 && col === 0 && n % 8 === 4)
      corner([[n - 3, 0], [n - 2, 0], [n - 1, 0], [0, n - 2], [0, n - 1], [1, n - 1], [2, n - 1], [3, n - 1]]), chr++;
    if (row === n + 4 && col === 2 && n % 8 === 0)
      corner([[n - 1, 0], [n - 1, n - 1], [0, n - 3], [0, n - 2], [0, n - 1], [1, n - 3], [1, n - 2], [1, n - 1]]), chr++;
    do {
      if (row < n && col >= 0 && cells[row * n + col] === -1) utah(row, col), chr++;
      row -= 2;
      col += 2;
    } while (row >= 0 && col < n);
    row += 1;
    col += 3;
    do {
      if (row >= 0 && col < n && cells[row * n + col] === -1) utah(row, col), chr++;
      row += 2;
      col -= 2;
    } while (row < n && col >= 0);
    row += 3;
    col += 1;
  } while (row < n || col < n);
  return cells;
}

// Symbol grid: ASCII codewords, pad, Reed-Solomon, placement, then finder L (left, bottom) and clock (top, right)
const words = asciiCodewords(encodedText);
const [dataCount, eccCount] = ECC200[moduleCount];
if (words.length > dataCount) throw new Error(`"${encodedText}" does not fit a ${moduleCount}x${moduleCount} symbol`);
if (words.length < dataCount) words.push(129);
while (words.length < dataCount) {
  const r = ((149 * (words.length + 1)) % 253) + 1;
  words.push(129 + r > 254 ? 129 + r - 254 : 129 + r);
}
const codewords = [...words, ...reedSolomon(words, eccCount)];
const regionSide = moduleCount - 2;
const GRID = Array.from({ length: moduleCount }, () => new Array(moduleCount).fill(0));
placeModules(regionSide).forEach((v, i) => {
  const last = regionSide * regionSide - 1;
  // Modules no codeword reaches: the standard's fixed pattern, black on the diagonal of the last corner
  const black =
    v < 0 ? Number(i === last || i === last - regionSide - 1) : (codewords[Math.floor(v / 10) - 1] >> (8 - (v % 10))) & 1;
  GRID[1 + Math.floor(i / regionSide)][1 + (i % regionSide)] = black;
});
for (let r = 0; r < moduleCount; r++) {
  GRID[r][0] = 1;
  GRID[r][moduleCount - 1] = (moduleCount - 1 - r) % 2 === 0 ? 1 : 0;
}
for (let c = 0; c < moduleCount; c++) {
  GRID[moduleCount - 1][c] = 1;
  GRID[0][c] = c % 2 === 0 ? 1 : 0;
}

function DataMatrixModules() {
  const { left, top, width } = useDrawingArea();
  const cellSize = width / (moduleCount + QUIET_ZONE * 2);

  const modules = [];
  for (let r = 0; r < moduleCount; r++) {
    for (let c = 0; c < moduleCount; c++) {
      if (!GRID[r][c]) continue;
      modules.push(
        <rect
          key={`${r}-${c}`}
          x={left + (QUIET_ZONE + c) * cellSize}
          y={top + (QUIET_ZONE + r) * cellSize}
          width={cellSize + 0.6}
          height={cellSize + 0.6}
          fill={MODULE_INK}
          shapeRendering="crispEdges"
        />,
      );
    }
  }
  return <g>{modules}</g>;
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
          <ChartsContainer
            width={matrixSide}
            height={matrixSide}
            series={[]}
            xAxis={[{ position: "none" }]}
            yAxis={[{ position: "none" }]}
            margin={{ top: 0, right: 0, bottom: 0, left: 0 }}
            skipAnimation
          >
            <DataMatrixModules />
          </ChartsContainer>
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
