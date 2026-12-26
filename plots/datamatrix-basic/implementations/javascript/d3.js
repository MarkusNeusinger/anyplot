// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const CONTENT = "Content"; // role: content
const SIZE = "Size"; // role: size

// Data: replace this block with your own records, one object per row (the first row is encoded; Size is the symbol side in modules, at least, and null picks the smallest that holds the content)
const data = [{ [CONTENT]: "PN-88214-REV3", [SIZE]: 24 }];

// Plot: reads only data and the constants above
// ECC 200 encoder (ISO/IEC 16022). The symbol sizes that hold a longer content in turn:
// [side, data codewords, check codewords, regions per side, region side]
const SIZES = [
  [10, 3, 5, 1, 8], [12, 5, 7, 1, 10], [14, 8, 10, 1, 12], [16, 12, 12, 1, 14],
  [18, 18, 14, 1, 16], [20, 22, 18, 1, 18], [22, 30, 20, 1, 20], [24, 36, 24, 1, 22],
  [26, 44, 28, 1, 24], [32, 62, 36, 2, 14], [36, 86, 42, 2, 16], [40, 114, 48, 2, 18],
  [44, 144, 56, 2, 20],
];

// ASCII encodation: a digit pair is one codeword (130 + pair), any other character is value + 1.
function encodeAscii(text) {
  const words = [];
  for (let i = 0; i < text.length; i++) {
    const a = text.charCodeAt(i);
    const b = text.charCodeAt(i + 1);
    if (a >= 48 && a <= 57 && b >= 48 && b <= 57) {
      words.push(130 + (a - 48) * 10 + (b - 48));
      i++;
    } else if (a < 128) words.push(a + 1);
    else words.push(235, (a & 127) + 1);
  }
  return words;
}

// Reed-Solomon check codewords over GF(256), field polynomial 0x12D, generator roots 2^1 .. 2^n.
const GF_EXP = new Array(510);
const GF_LOG = new Array(256);
for (let i = 0, x = 1; i < 255; i++) {
  GF_EXP[i] = GF_EXP[i + 255] = x;
  GF_LOG[x] = i;
  x <<= 1;
  if (x & 256) x ^= 0x12d;
}
const gfMul = (a, b) => (a && b ? GF_EXP[GF_LOG[a] + GF_LOG[b]] : 0);

function checkWords(words, n) {
  let gen = [1];
  for (let i = 1; i <= n; i++) {
    const next = new Array(gen.length + 1).fill(0);
    gen.forEach((coef, j) => {
      next[j] ^= coef;
      next[j + 1] ^= gfMul(coef, GF_EXP[i]);
    });
    gen = next;
  }
  const check = new Array(n).fill(0);
  for (const w of words) {
    const k = w ^ check[0];
    for (let j = 0; j < n; j++) check[j] = (j + 1 < n ? check[j + 1] : 0) ^ gfMul(k, gen[j + 1]);
  }
  return check;
}

// Module placement of ISO/IEC 16022 Annex F on a rows x cols data area: bit[r][c] = 0/1, -1 = free.
function placeCodewords(words, rows, cols) {
  const bit = Array.from({ length: rows }, () => new Array(cols).fill(-1));
  let pos = 0;
  const put = (r, c, k) => {
    if (r < 0) {
      r += rows;
      c += 4 - ((rows + 4) % 8);
    }
    if (c < 0) {
      c += cols;
      r += 4 - ((cols + 4) % 8);
    }
    bit[r][c] = (words[pos] >> (8 - k)) & 1;
  };
  const utah = (r, c) => {
    [[-2, -2], [-2, -1], [-1, -2], [-1, -1], [-1, 0], [0, -2], [0, -1], [0, 0]].forEach(([dr, dc], i) =>
      put(r + dr, c + dc, i + 1),
    );
    pos++;
  };
  const corner = (cells) => {
    cells.forEach(([r, c], i) => put(r, c, i + 1));
    pos++;
  };
  let r = 4;
  let c = 0;
  do {
    if (r === rows && c === 0)
      corner([[rows - 1, 0], [rows - 1, 1], [rows - 1, 2], [0, cols - 2], [0, cols - 1], [1, cols - 1], [2, cols - 1], [3, cols - 1]]);
    if (r === rows - 2 && c === 0 && cols % 4 !== 0)
      corner([[rows - 3, 0], [rows - 2, 0], [rows - 1, 0], [0, cols - 4], [0, cols - 3], [0, cols - 2], [0, cols - 1], [1, cols - 1]]);
    if (r === rows - 2 && c === 0 && cols % 8 === 4)
      corner([[rows - 3, 0], [rows - 2, 0], [rows - 1, 0], [0, cols - 2], [0, cols - 1], [1, cols - 1], [2, cols - 1], [3, cols - 1]]);
    if (r === rows + 4 && c === 2 && cols % 8 === 0)
      corner([[rows - 1, 0], [rows - 1, cols - 1], [0, cols - 3], [0, cols - 2], [0, cols - 1], [1, cols - 3], [1, cols - 2], [1, cols - 1]]);
    do {
      if (r < rows && c >= 0 && bit[r][c] < 0) utah(r, c);
      r -= 2;
      c += 2;
    } while (r >= 0 && c < cols);
    r += 1;
    c += 3;
    do {
      if (r >= 0 && c < cols && bit[r][c] < 0) utah(r, c);
      r += 2;
      c -= 2;
    } while (r < rows && c >= 0);
    r += 3;
    c += 1;
  } while (r < rows || c < cols);
  if (bit[rows - 1][cols - 1] < 0) {
    // fixed 2x2 pattern in the lower right corner
    bit[rows - 1][cols - 1] = bit[rows - 2][cols - 2] = 1;
    bit[rows - 1][cols - 2] = bit[rows - 2][cols - 1] = 0;
  }
  return bit;
}

const content = data[0][CONTENT];
const words = encodeAscii(content);
const spec = SIZES.find((s) => s[1] >= words.length && s[0] >= (data[0][SIZE] ?? 0));
if (!spec) throw new Error(`content needs ${words.length} codewords, more than a 44x44 symbol holds`);
const [MODULES, dataWords, eccWords, regions, region] = spec;

// Pad to the symbol's capacity (129, then the 253-state sequence), append the check codewords.
if (words.length < dataWords) words.push(129);
while (words.length < dataWords) {
  const pad = 129 + ((149 * (words.length + 1)) % 253) + 1;
  words.push(pad > 254 ? pad - 254 : pad);
}
const stream = words.concat(checkWords(words, eccWords));
const area = region * regions;
const placed = placeCodewords(stream, area, area);

// Module grid: true = dark module. Every region carries its own finder (left + bottom)
// and clock pattern (top + right).
const grid = Array.from({ length: MODULES }, () => new Array(MODULES).fill(false));
for (let r = 0; r < area; r++) {
  for (let c = 0; c < area; c++) {
    const gr = Math.floor(r / region) * (region + 2) + 1 + (r % region);
    const gc = Math.floor(c / region) * (region + 2) + 1 + (c % region);
    grid[gr][gc] = placed[r][c] === 1;
  }
}
for (let R = 0; R < regions; R++) {
  for (let C = 0; C < regions; C++) {
    const r0 = R * (region + 2);
    const c0 = C * (region + 2);
    for (let k = 0; k < region + 2; k++) {
      grid[r0][c0 + k] = k % 2 === 0;
      grid[r0 + k][c0 + region + 1] = k % 2 === 1;
    }
    for (let k = 0; k < region + 2; k++) {
      grid[r0 + k][c0] = true;
      grid[r0 + region + 1][c0 + k] = true;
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
