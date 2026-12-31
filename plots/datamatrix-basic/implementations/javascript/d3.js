// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
// Square ECC 200 sizes with one Reed-Solomon block:
// [symbol modules, data regions per side, data codewords, check codewords]
const ECC200_SIZES = [
  [10, 1, 3, 5],
  [12, 1, 5, 7],
  [14, 1, 8, 10],
  [16, 1, 12, 12],
  [18, 1, 18, 14],
  [20, 1, 22, 18],
  [22, 1, 30, 20],
  [24, 1, 36, 24],
  [26, 1, 44, 28],
  [32, 2, 62, 36],
  [36, 2, 86, 42],
  [40, 2, 114, 48],
  [44, 2, 144, 56],
  [48, 2, 174, 68],
];

// GF(256) with the ECC 200 field polynomial 0x12D
const GF_EXP = new Array(512);
const GF_LOG = new Array(256);
for (let i = 0, x = 1; i < 255; i++) {
  GF_EXP[i] = x;
  GF_LOG[x] = i;
  x <<= 1;
  if (x & 0x100) x ^= 0x12d;
}
for (let i = 255; i < 512; i++) GF_EXP[i] = GF_EXP[i - 255];
const gfMul = (a, b) => (a && b ? GF_EXP[GF_LOG[a] + GF_LOG[b]] : 0);

// ASCII encodation: a digit pair is 130 + its number, any other character is its code + 1
function asciiCodewords(text) {
  const out = [];
  for (let i = 0; i < text.length; i++) {
    const pair = text.slice(i, i + 2);
    if (/^\d\d$/.test(pair)) {
      out.push(130 + Number(pair));
      i++;
    } else {
      out.push(text.charCodeAt(i) + 1);
    }
  }
  return out;
}

// Reed-Solomon check codewords, generator polynomial with roots 2^1 .. 2^n
function reedSolomon(dataCw, n) {
  let gen = [1];
  for (let i = 1; i <= n; i++) {
    const next = new Array(gen.length + 1).fill(0);
    gen.forEach((g, j) => {
      next[j] ^= g;
      next[j + 1] ^= gfMul(g, GF_EXP[i]);
    });
    gen = next;
  }
  const ecc = new Array(n).fill(0);
  for (const cw of dataCw) {
    const factor = cw ^ ecc[0];
    ecc.shift();
    ecc.push(0);
    for (let j = 0; j < n; j++) ecc[j] ^= gfMul(gen[j + 1], factor);
  }
  return ecc;
}

// ISO/IEC 16022 Annex F placement: one module of the mapping matrix gets bit `bit` (1 = MSB) of codeword `cw`
function placeBit(map, nrow, ncol, row, col, cw, bit) {
  if (row < 0) {
    row += nrow;
    col += 4 - ((nrow + 4) % 8);
  }
  if (col < 0) {
    col += ncol;
    row += 4 - ((ncol + 4) % 8);
  }
  map[row][col] = { cw, bit };
}

// The eight modules of one codeword: the "utah" shape or one of the four corner cases,
// as [row, col] offsets; a corner offset counts from the far edge when it is negative.
const UTAH = [[-2, -2], [-2, -1], [-1, -2], [-1, -1], [-1, 0], [0, -2], [0, -1], [0, 0]];
const CORNERS = [
  [[-1, 0], [-1, 1], [-1, 2], [0, -2], [0, -1], [1, -1], [2, -1], [3, -1]],
  [[-3, 0], [-2, 0], [-1, 0], [0, -4], [0, -3], [0, -2], [0, -1], [1, -1]],
  [[-3, 0], [-2, 0], [-1, 0], [0, -2], [0, -1], [1, -1], [2, -1], [3, -1]],
  [[-1, 0], [-1, -1], [0, -3], [0, -2], [0, -1], [1, -3], [1, -2], [1, -1]],
];
function placeCorner(map, nrow, ncol, which, cw) {
  CORNERS[which].forEach(([r, c], k) => {
    map[r < 0 ? nrow + r : r][c < 0 ? ncol + c : c] = { cw, bit: k + 1 };
  });
}
function placeUtah(map, nrow, ncol, row, col, cw) {
  UTAH.forEach(([dr, dc], k) => placeBit(map, nrow, ncol, row + dr, col + dc, cw, k + 1));
}

// Data: the text to encode (any ASCII text up to 174 codewords)
const content = "PN-88214-REV3";
const minModules = 24; // smallest symbol to draw; a longer text takes the next size that holds it

// Plot
// --- Encode: codewords, padding, Reed-Solomon ---------------------------
const dataCw = asciiCodewords(content);
const [MODULES, REGIONS, DATA_CAPACITY, ECC_COUNT] = ECC200_SIZES.find(
  ([size, , cap]) => size >= minModules && cap >= dataCw.length,
);
const codewords = [...dataCw];
if (codewords.length < DATA_CAPACITY) codewords.push(129);
while (codewords.length < DATA_CAPACITY) {
  const pad = 129 + ((149 * (codewords.length + 1)) % 253) + 1;
  codewords.push(pad > 254 ? pad - 254 : pad);
}
codewords.push(...reedSolomon(codewords, ECC_COUNT));

// --- Place: Annex F walk over the mapping matrix ------------------------
const REGION = MODULES / REGIONS - 2;
const nrow = REGION * REGIONS;
const ncol = nrow;
const map = Array.from({ length: nrow }, () => new Array(ncol).fill(null));
let cwIndex = 0;
let row = 4;
let col = 0;
do {
  if (row === nrow && col === 0) placeCorner(map, nrow, ncol, 0, cwIndex++);
  if (row === nrow - 2 && col === 0 && ncol % 4) placeCorner(map, nrow, ncol, 1, cwIndex++);
  if (row === nrow - 2 && col === 0 && ncol % 8 === 4) placeCorner(map, nrow, ncol, 2, cwIndex++);
  if (row === nrow + 4 && col === 2 && !(ncol % 8)) placeCorner(map, nrow, ncol, 3, cwIndex++);
  do {
    if (row < nrow && col >= 0 && !map[row][col]) placeUtah(map, nrow, ncol, row, col, cwIndex++);
    row -= 2;
    col += 2;
  } while (row >= 0 && col < ncol);
  row += 1;
  col += 3;
  do {
    if (row >= 0 && col < ncol && !map[row][col]) placeUtah(map, nrow, ncol, row, col, cwIndex++);
    row += 2;
    col -= 2;
  } while (row < nrow && col >= 0);
  row += 3;
  col += 1;
} while (row < nrow || col < ncol);

// --- Symbol grid: finder, clock, and the data modules of each region ------
// true = dark module; each region has a solid L on its left and bottom and a clock on its top and right
const grid = Array.from({ length: MODULES }, () => new Array(MODULES).fill(false));
const role = Array.from({ length: MODULES }, () => new Array(MODULES).fill("data"));
for (let r = 0; r < MODULES; r++) {
  for (let c = 0; c < MODULES; c++) {
    const rr = r % (REGION + 2);
    const cc = c % (REGION + 2);
    if (cc === 0 || rr === REGION + 1) {
      grid[r][c] = true;
      role[r][c] = "finder";
    } else if (rr === 0 || cc === REGION + 1) {
      grid[r][c] = rr === 0 ? c % 2 === 0 : r % 2 === 1;
      role[r][c] = "clock";
    } else {
      const mr = Math.floor(r / (REGION + 2)) * REGION + rr - 1;
      const mc = Math.floor(c / (REGION + 2)) * REGION + cc - 1;
      const slot = map[mr][mc];
      if (slot) {
        grid[r][c] = ((codewords[slot.cw] >> (8 - slot.bit)) & 1) === 1;
        role[r][c] = `${slot.cw < DATA_CAPACITY ? "data" : "error correction"} codeword ${slot.cw + 1}, bit ${slot.bit}`;
      } else {
        // the unused 2x2 at the lower right of the mapping matrix takes its fixed pattern
        grid[r][c] = (mr === nrow - 1 && mc === ncol - 1) || (mr === nrow - 2 && mc === ncol - 2);
        role[r][c] = "fixed corner pattern";
      }
    }
  }
}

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
    if (grid[r][c]) modules.push({ r, c, role: role[r][c] });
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
  .attr("fill", MODULE_INK)
  .append("title")
  .text((d) => `Row ${d.r + 1}, column ${d.c + 1}: dark module, ${d.role}`);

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
  .text(`Data Matrix · ${MODULES}×${MODULES} modules · encodes "${content}"`);
