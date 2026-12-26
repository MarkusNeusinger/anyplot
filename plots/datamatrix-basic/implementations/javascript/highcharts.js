// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// ECC 200 Data Matrix (ISO/IEC 16022) computed from the content: ASCII
// encodation (characters as ASCII+1, digit pairs as value+130, pad codewords),
// Reed-Solomon check codewords over GF(256) with polynomial 0x12D and roots
// 2^1..2^n, and the Annex F "utah" module placement with its corner cases.
// Symbol sizes: [side, regions per side, data codewords, check codewords]
const SYMBOLS = [
  [10, 1, 3, 5], [12, 1, 5, 7], [14, 1, 8, 10], [16, 1, 12, 12], [18, 1, 18, 14],
  [20, 1, 22, 18], [22, 1, 30, 20], [24, 1, 36, 24], [26, 1, 44, 28],
  [32, 2, 62, 36], [36, 2, 86, 42], [40, 2, 114, 48], [44, 2, 144, 56], [48, 2, 174, 68],
];

const GF_EXP = [];
const GF_LOG = [];
for (let i = 0, x = 1; i < 255; i++) {
  GF_EXP[i] = x;
  GF_LOG[x] = i;
  x = x * 2 > 255 ? (x * 2) ^ 0x12d : x * 2;
}
const gfMul = (a, b) => (a && b ? GF_EXP[(GF_LOG[a] + GF_LOG[b]) % 255] : 0);

// The ASCII codewords of the content, before any padding
function asciiCodewords(text) {
  const out = [];
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    if (c >= 48 && c <= 57 && i + 1 < text.length && /[0-9]/.test(text[i + 1])) {
      out.push(130 + Number(text.slice(i, i + 2)));
      i++;
    } else if (c < 128) out.push(c + 1);
    else out.push(235, c - 127);
  }
  return out;
}

// The Reed-Solomon check codewords of the data codewords
function checkCodewords(words, count) {
  let gen = [1];
  for (let r = 1; r <= count; r++) {
    const next = new Array(gen.length + 1).fill(0);
    gen.forEach((g, k) => {
      next[k] ^= gfMul(g, GF_EXP[r % 255]);
      next[k + 1] ^= g;
    });
    gen = next;
  }
  const rem = new Array(count).fill(0);
  for (const w of words) {
    const lead = w ^ rem[count - 1];
    for (let k = count - 1; k > 0; k--) rem[k] = rem[k - 1] ^ gfMul(gen[k], lead);
    rem[0] = gfMul(gen[0], lead);
  }
  return rem.reverse();
}

// Annex F: write the bits of codeword `chr` into its eight cells, wrapping
// cells that lie past an edge of the data region
function putCodeword(grid, words, chr, cells) {
  const nrow = grid.length;
  const ncol = grid[0].length;
  cells.forEach(([r, c], k) => {
    let [row, col] = [r, c];
    if (row < 0) {
      row += nrow;
      col += 4 - ((nrow + 4) % 8);
    }
    if (col < 0) {
      col += ncol;
      row += 4 - ((ncol + 4) % 8);
    }
    grid[row][col] = (words[chr] >> (7 - k)) & 1;
  });
}

// The eight cells of the standard "utah" shape with its corner at (r, c)
const utahCells = (r, c) => [[r - 2, c - 2], [r - 2, c - 1], [r - 1, c - 2], [r - 1, c - 1], [r - 1, c], [r, c - 2], [r, c - 1], [r, c]];

// Annex F: the data region as a grid of 0/1, filled by the utah pattern
function placeCodewords(nrow, ncol, words) {
  const grid = Array.from({ length: nrow }, () => new Array(ncol).fill(-1));
  let chr = 0;
  let row = 4;
  let col = 0;
  do {
    if (row === nrow && col === 0) putCodeword(grid, words, chr++, [[nrow - 1, 0], [nrow - 1, 1], [nrow - 1, 2], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1], [2, ncol - 1], [3, ncol - 1]]);
    if (row === nrow - 2 && col === 0 && ncol % 4) putCodeword(grid, words, chr++, [[nrow - 3, 0], [nrow - 2, 0], [nrow - 1, 0], [0, ncol - 4], [0, ncol - 3], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1]]);
    if (row === nrow - 2 && col === 0 && ncol % 8 === 4) putCodeword(grid, words, chr++, [[nrow - 3, 0], [nrow - 2, 0], [nrow - 1, 0], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1], [2, ncol - 1], [3, ncol - 1]]);
    if (row === nrow + 4 && col === 2 && ncol % 8 === 0) putCodeword(grid, words, chr++, [[nrow - 1, 0], [nrow - 1, ncol - 1], [0, ncol - 3], [0, ncol - 2], [0, ncol - 1], [1, ncol - 3], [1, ncol - 2], [1, ncol - 1]]);
    do {
      if (row < nrow && col >= 0 && grid[row][col] < 0) putCodeword(grid, words, chr++, utahCells(row, col));
      row -= 2;
      col += 2;
    } while (row >= 0 && col < ncol);
    row += 1;
    col += 3;
    do {
      if (row >= 0 && col < ncol && grid[row][col] < 0) putCodeword(grid, words, chr++, utahCells(row, col));
      row += 2;
      col -= 2;
    } while (row < nrow && col >= 0);
    row += 3;
    col += 1;
  } while (row < nrow || col < ncol);
  if (grid[nrow - 1][ncol - 1] < 0) {
    // fixed 2x2 pattern at the lower right when the placement leaves it empty
    grid[nrow - 1][ncol - 1] = grid[nrow - 2][ncol - 2] = 1;
    grid[nrow - 1][ncol - 2] = grid[nrow - 2][ncol - 1] = 0;
  }
  return grid;
}

// Columns: set these to your data's column names
const CONTENT = "Content"; // role: content
const SIZE = "Size"; // role: size

// Data
const data = [{ [CONTENT]: "SERIAL:12345678", [SIZE]: "16x16" }];

// Plot
const ENCODED_CONTENT = data[0][CONTENT];
const MIN_SIDE = parseInt(data[0][SIZE]) || 0;
const symbol = SYMBOLS.find(([side, , room]) => side >= MIN_SIDE && room >= asciiCodewords(ENCODED_CONTENT).length);
if (!symbol) throw new Error("The content does not fit a Data Matrix of up to 48x48 modules");
const [dmSize, regions, dataWords, checkWords] = symbol;
const codewords = asciiCodewords(ENCODED_CONTENT);
const contentWords = codewords.length;
// the first pad codeword is 129, every further one is scrambled by its 1-based position
while (codewords.length < dataWords) {
  const pos = codewords.length + 1;
  const scrambled = 129 + ((149 * pos) % 253) + 1;
  codewords.push(pos === contentWords + 1 ? 129 : scrambled > 254 ? scrambled - 254 : scrambled);
}
const allWords = codewords.concat(checkCodewords(codewords, checkWords));
const inner = dmSize / regions - 2; // data modules per region side
const placed = placeCodewords(inner * regions, inner * regions, allWords);
// Add the finder L (left, bottom) and the clock pattern (top, right) per region
const DM_MATRIX = Array.from({ length: dmSize }, (_, r) =>
  Array.from({ length: dmSize }, (_, c) => {
    const [rr, cc] = [r % (inner + 2), c % (inner + 2)];
    if (cc === 0 || rr === inner + 1) return 1;
    if (rr === 0) return cc % 2 === 0 ? 1 : 0;
    if (cc === inner + 1) return rr % 2 === 1 ? 1 : 0;
    return placed[Math.floor(r / (inner + 2)) * inner + rr - 1][Math.floor(c / (inner + 2)) * inner + cc - 1];
  })
);
const TITLE = "datamatrix-basic · javascript · highcharts · anyplot.ai";

// Black modules on a near-white quiet-zone tile in both themes (the symbology
// asks for dark on light; only the page chrome flips with the theme).
const MODULE_COLOR = "#1A1A17";
const DM_BG = "#FFFDF6";

// Quiet zone (modules) around the symbol; >= 1 is required for scanning
const quietZone = 3;
const totalMods = dmSize + 2 * quietZone;

// One scatter point per dark module on hidden axes; the square plot area is
// the quiet-zone tile, so a marker of one cell's width is one module.
const margin = [90, 60, 30, 60];
const plotSide = Math.min(
  window.ANYPLOT_SIZE.width - margin[1] - margin[3],
  window.ANYPLOT_SIZE.height - margin[0] - margin[2]
);
const cellPx = plotSide / totalMods;
const points = [];
DM_MATRIX.forEach((line, row) =>
  line.forEach((v, col) => {
    if (v) points.push([col, row]);
  })
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    plotBackgroundColor: DM_BG,
    animation: false,
    style: { fontFamily: "inherit" },
    margin: margin,
    spacing: [14, 0, 0, 0],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 20,
  },
  subtitle: {
    text: "Encodes: " + ENCODED_CONTENT + "  |  " + dmSize + "×" + dmSize + " modules  ·  ECC 200",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    visible: false,
    min: -quietZone - 0.5,
    max: dmSize - 0.5 + quietZone,
    startOnTick: false,
    endOnTick: false,
  },
  yAxis: {
    visible: false,
    reversed: true,
    min: -quietZone - 0.5,
    max: dmSize - 0.5 + quietZone,
    startOnTick: false,
    endOnTick: false,
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, enableMouseTracking: false } },
  series: [
    {
      type: "scatter",
      name: ENCODED_CONTENT,
      color: MODULE_COLOR,
      data: points,
      marker: {
        symbol: "square",
        radius: cellPx / 2 + 0.6,
        lineWidth: 0,
        fillColor: MODULE_COLOR,
        states: { hover: { enabled: false } },
      },
    },
  ],
});
