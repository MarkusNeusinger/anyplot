// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Data: the text the symbol encodes (replace it with your own content)
const content = "PN-88214-REV3";
const MIN_MODULES = 24; // smallest symbol to draw; longer content takes the next size that holds it

// Plot
// ECC 200 encoder (ISO/IEC 16022): ASCII codewords, padding, Reed-Solomon
// check codewords over GF(256) with polynomial 0x12D, Annex F module placement.
// Square symbols with one data block: [symbol size, data codewords, check codewords].
const SIZES = [
  [10, 3, 5],
  [12, 5, 7],
  [14, 8, 10],
  [16, 12, 12],
  [18, 18, 14],
  [20, 22, 18],
  [22, 30, 20],
  [24, 36, 24],
  [26, 44, 28],
];

// ASCII mode: a character is its code + 1, two digits in a row are 130 + their number.
const codewords = [];
for (let i = 0; i < content.length; i++) {
  const pair = content.slice(i, i + 2);
  if (/^\d\d$/.test(pair)) {
    codewords.push(130 + Number(pair));
    i++;
  } else {
    codewords.push(content.charCodeAt(i) + 1);
  }
}
const [MODULES, dataLen, eccLen] = SIZES.find(([size, n]) => size >= MIN_MODULES && n >= codewords.length);
// Padding: 129, then the 253-state randomised pad codewords.
const firstPad = codewords.length + 1;
for (let pos = firstPad; pos <= dataLen; pos++) {
  if (pos === firstPad) codewords.push(129);
  else {
    const v = 129 + ((149 * pos) % 253) + 1;
    codewords.push(v > 254 ? v - 254 : v);
  }
}

// GF(256) log tables for x^8 + x^5 + x^3 + x^2 + 1 (0x12D).
const expT = new Array(512).fill(0);
const logT = new Array(256).fill(0);
for (let i = 0, x = 1; i < 255; i++) {
  expT[i] = x;
  logT[x] = i;
  x <<= 1;
  if (x & 0x100) x ^= 0x12d;
}
for (let i = 255; i < 512; i++) expT[i] = expT[i - 255];
const gfMul = (a, b) => (a && b ? expT[logT[a] + logT[b]] : 0);

// Generator polynomial with roots 2^1 .. 2^eccLen, then the remainder of data * x^eccLen.
let gen = [1];
for (let i = 1; i <= eccLen; i++) {
  const next = new Array(gen.length + 1).fill(0);
  gen.forEach((coef, j) => {
    next[j] ^= coef;
    next[j + 1] ^= gfMul(coef, expT[i]);
  });
  gen = next;
}
const ecc = new Array(eccLen).fill(0);
for (const cw of codewords) {
  const lead = cw ^ ecc[0];
  ecc.shift();
  ecc.push(0);
  for (let j = 0; j < eccLen; j++) ecc[j] ^= gfMul(lead, gen[j + 1]);
}
const stream = codewords.concat(ecc);

// Annex F placement of the codeword bits in the region inside the finder and clock lines.
const N = MODULES - 2;
const placed = Array.from({ length: N }, () => new Array(N).fill(-1));
let pos = 0;
function module(row, col, bit) {
  if (row < 0) {
    row += N;
    col += 4 - ((N + 4) % 8);
  }
  if (col < 0) {
    col += N;
    row += 4 - ((N + 4) % 8);
  }
  placed[row][col] = (stream[pos] >> (8 - bit)) & 1;
}
function utah(row, col) {
  [[-2, -2], [-2, -1], [-1, -2], [-1, -1], [-1, 0], [0, -2], [0, -1], [0, 0]].forEach(([dr, dc], k) =>
    module(row + dr, col + dc, k + 1),
  );
}
function corner(cells) {
  cells.forEach(([r, c], k) => module(r < 0 ? N + r : r, c < 0 ? N + c : c, k + 1));
}
let row = 4;
let col = 0;
do {
  if (row === N && col === 0) {
    corner([[-1, 0], [-1, 1], [-1, 2], [0, -2], [0, -1], [1, -1], [2, -1], [3, -1]]);
    pos++;
  }
  if (row === N - 2 && col === 0 && N % 4 !== 0) {
    corner([[-3, 0], [-2, 0], [-1, 0], [0, -4], [0, -3], [0, -2], [0, -1], [1, -1]]);
    pos++;
  }
  if (row === N - 2 && col === 0 && N % 8 === 4) {
    corner([[-3, 0], [-2, 0], [-1, 0], [0, -2], [0, -1], [1, -1], [2, -1], [3, -1]]);
    pos++;
  }
  if (row === N + 4 && col === 2 && N % 8 === 0) {
    corner([[-1, 0], [-1, -1], [0, -3], [0, -2], [0, -1], [1, -3], [1, -2], [1, -1]]);
    pos++;
  }
  do {
    if (row < N && col >= 0 && placed[row][col] < 0) {
      utah(row, col);
      pos++;
    }
    row -= 2;
    col += 2;
  } while (row >= 0 && col < N);
  row += 1;
  col += 3;
  do {
    if (row >= 0 && col < N && placed[row][col] < 0) {
      utah(row, col);
      pos++;
    }
    row += 2;
    col -= 2;
  } while (row < N && col >= 0);
  row += 3;
  col += 1;
} while (row < N || col < N);
// Fixed 2x2 pattern in the lower right corner when the placement leaves it empty.
if (placed[N - 1][N - 1] < 0) {
  placed[N - 1][N - 1] = 1;
  placed[N - 2][N - 2] = 1;
  placed[N - 1][N - 2] = 0;
  placed[N - 2][N - 1] = 0;
}

// Module grid: true = dark module. Data region first, then clock and finder lines.
const grid = Array.from({ length: MODULES }, (_, r) =>
  Array.from({ length: MODULES }, (_, c) =>
    r >= 1 && r <= N && c >= 1 && c <= N ? placed[r - 1][c - 1] === 1 : false,
  ),
);
// Clock pattern: alternating modules on the top row and right column.
for (let c = 0; c < MODULES; c++) grid[0][c] = c % 2 === 0;
for (let r = 0; r < MODULES; r++) grid[r][MODULES - 1] = r % 2 === 1;
// L-shaped finder: solid modules on the left column and bottom row (drawn last so it wins corners).
for (let r = 0; r < MODULES; r++) grid[r][0] = true;
for (let c = 0; c < MODULES; c++) grid[MODULES - 1][c] = true;

// --- SVG mount ---------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Layout --------------------------------------------------------------
const margin = { top: 130, right: 90, bottom: 110, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const quiet = 2; // quiet-zone width in module-widths (spec requires >= 1)
const totalModules = MODULES + quiet * 2;
const cell = Math.min(iw, ih) / totalModules;
const plateSize = cell * totalModules;
const plateX = margin.left + (iw - plateSize) / 2;
const plateY = margin.top + (ih - plateSize) / 2;

// A Data Matrix must stay high-contrast dark-on-light to remain scannable
// (spec: "high contrast black on white for maximum readability"), so the
// plate + modules use fixed Imprint light-theme tokens in both themes —
// like a printed label affixed to the page — while the surrounding title
// and caption still flip with ANYPLOT_THEME.
const PLATE_BG = "#FAF8F1";
const MODULE_INK = "#1A1A17";

// --- Quiet-zone plate ------------------------------------------------------
svg
  .append("rect")
  .attr("x", plateX)
  .attr("y", plateY)
  .attr("width", plateSize)
  .attr("height", plateSize)
  .attr("rx", cell * 0.6)
  .attr("fill", PLATE_BG)
  .attr("stroke", MODULE_INK)
  .attr("stroke-opacity", 0.15)
  .attr("stroke-width", 1.5);

// --- Modules ---------------------------------------------------------------
const modules = [];
for (let r = 0; r < MODULES; r++) {
  for (let c = 0; c < MODULES; c++) {
    if (grid[r][c]) modules.push({ r, c });
  }
}

svg
  .selectAll("rect.module")
  .data(modules)
  .join("rect")
  .attr("class", "module")
  .attr("x", (d) => plateX + (quiet + d.c) * cell)
  .attr("y", (d) => plateY + (quiet + d.r) * cell)
  .attr("width", cell)
  .attr("height", cell)
  .attr("shape-rendering", "crispEdges")
  .attr("fill", MODULE_INK);

// --- Title -------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("datamatrix-basic · javascript · d3 · anyplot.ai");

// --- Caption -------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", plateY + plateSize + 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .style("font-family", "monospace")
  .text(`Data Matrix · ${MODULES}×${MODULES} modules · encodes "${content}", not sample pattern`);
