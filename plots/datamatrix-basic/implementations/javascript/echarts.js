// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const PAPER = "#FAF8F1"; // white tile behind the symbol, in both themes
const MODULE = "#1A1A17"; // dark modules, black on white in both themes

// Columns: one record per dark module
const COL = "col"; // role: content
const ROW = "row"; // role: size

// Data: replace this block with your own symbol; data holds one {col, row} record per dark module
// ISO/IEC 16022 ECC 200: ASCII codewords, pad codewords, Reed-Solomon check
// codewords over GF(256) (0x12D), and the Annex F module placement, framed by
// the solid L finder (left and bottom) and the clock tracks (top and right).
const content = "PART:TRQ-4471/LOT:2609A";
const quietZone = 2; // modules of clear space required on every side

// Square ECC 200 sizes with one Reed-Solomon block: [symbol side, data codewords, check codewords, region side]
const SIZES = [
  [10, 3, 5, 8], [12, 5, 7, 10], [14, 8, 10, 12], [16, 12, 12, 14], [18, 18, 14, 16],
  [20, 22, 18, 18], [22, 30, 20, 20], [24, 36, 24, 22], [26, 44, 28, 24], [32, 62, 36, 14],
  [36, 86, 42, 16], [40, 114, 48, 18], [44, 144, 56, 20], [48, 174, 68, 22],
];

// ASCII encodation: a digit pair is 130 + its number, a character its code + 1, above 127 after the upper shift 235
const codewords = [];
for (let i = 0; i < content.length; i += 1) {
  const pair = content.slice(i, i + 2);
  if (/^\d\d$/.test(pair)) {
    codewords.push(130 + Number(pair));
    i += 1;
  } else {
    const code = content.charCodeAt(i);
    codewords.push(...(code > 127 ? [235, code - 127] : [code + 1]));
  }
}
const sizeRow = SIZES.find(([, capacity]) => capacity >= codewords.length);
if (!sizeRow) throw new Error(`content needs ${codewords.length} codewords, more than a 48x48 symbol holds`);
const [symbolSize, dataCount, eccCount, regionSize] = sizeRow;

// Pads: 129 first, then the 253-state randomised pad of each later position
const firstPad = codewords.length;
while (codewords.length < dataCount) {
  const pad = 129 + ((149 * (codewords.length + 1)) % 253) + 1;
  codewords.push(codewords.length === firstPad ? 129 : pad > 254 ? pad - 254 : pad);
}

// Reed-Solomon: generator with roots 2^1 .. 2^eccCount, remainder of the data polynomial
const EXP = [];
const LOG = [];
for (let i = 0, x = 1; i < 255; i += 1) {
  EXP[i] = x;
  LOG[x] = i;
  x <<= 1;
  if (x & 0x100) x ^= 0x12d;
}
const gfMul = (a, b) => (a && b ? EXP[(LOG[a] + LOG[b]) % 255] : 0);
let generator = [1];
for (let i = 1; i <= eccCount; i += 1) {
  const next = new Array(generator.length + 1).fill(0);
  generator.forEach((g, j) => {
    next[j] ^= g;
    next[j + 1] ^= gfMul(g, EXP[i]);
  });
  generator = next;
}
const remainder = [...codewords, ...new Array(eccCount).fill(0)];
for (let i = 0; i < dataCount; i += 1) {
  const lead = remainder[i];
  for (let j = 1; j <= eccCount; j += 1) remainder[i + j] ^= gfMul(generator[j], lead);
}
const stream = [...codewords, ...remainder.slice(dataCount)];

// Annex F placement into the mapping matrix (row 0 on top); bit 1 is the codeword's most significant bit
const regions = symbolSize / (regionSize + 2);
const mapSize = regions * regionSize;
const grid = Array.from({ length: mapSize }, () => new Array(mapSize).fill(null));
const place = (r, c, index, bit) => {
  let row = r;
  let col = c;
  if (row < 0) {
    row += mapSize;
    col += 4 - ((mapSize + 4) % 8);
  }
  if (col < 0) {
    col += mapSize;
    row += 4 - ((mapSize + 4) % 8);
  }
  grid[row][col] = (stream[index] >> (8 - bit)) & 1;
};
const placeAll = (cells, index) => cells.forEach(([r, c], k) => place(r, c, index, k + 1));
const n = mapSize;
const utah = (r, c) => [[r - 2, c - 2], [r - 2, c - 1], [r - 1, c - 2], [r - 1, c - 1], [r - 1, c], [r, c - 2], [r, c - 1], [r, c]];
const corners = [
  [[n - 1, 0], [n - 1, 1], [n - 1, 2], [0, n - 2], [0, n - 1], [1, n - 1], [2, n - 1], [3, n - 1]],
  [[n - 3, 0], [n - 2, 0], [n - 1, 0], [0, n - 4], [0, n - 3], [0, n - 2], [0, n - 1], [1, n - 1]],
  [[n - 3, 0], [n - 2, 0], [n - 1, 0], [0, n - 2], [0, n - 1], [1, n - 1], [2, n - 1], [3, n - 1]],
  [[n - 1, 0], [n - 1, n - 1], [0, n - 3], [0, n - 2], [0, n - 1], [1, n - 3], [1, n - 2], [1, n - 1]],
];
let index = 0;
let row = 4;
let col = 0;
do {
  if (row === n && col === 0) placeAll(corners[0], index++);
  if (row === n - 2 && col === 0 && n % 4) placeAll(corners[1], index++);
  if (row === n - 2 && col === 0 && n % 8 === 4) placeAll(corners[2], index++);
  if (row === n + 4 && col === 2 && n % 8 === 0) placeAll(corners[3], index++);
  do {
    if (row < n && col >= 0 && grid[row][col] === null) placeAll(utah(row, col), index++);
    row -= 2;
    col += 2;
  } while (row >= 0 && col < n);
  row += 1;
  col += 3;
  do {
    if (row >= 0 && col < n && grid[row][col] === null) placeAll(utah(row, col), index++);
    row += 2;
    col -= 2;
  } while (row < n && col >= 0);
  row += 3;
  col += 1;
} while (row < n || col < n);
if (grid[n - 1][n - 1] === null) {
  // the fixed 2x2 pattern in the lower right corner of a region the codewords leave uncovered
  grid[n - 1][n - 1] = 1;
  grid[n - 2][n - 2] = 1;
  grid[n - 1][n - 2] = 0;
  grid[n - 2][n - 1] = 0;
}

// Symbol: each region framed by its finder L and clock tracks; records count rows from the bottom
const data = [];
for (let y = 0; y < symbolSize; y += 1) {
  for (let x = 0; x < symbolSize; x += 1) {
    const ly = y % (regionSize + 2);
    const lx = x % (regionSize + 2);
    let dark;
    if (lx === 0 || ly === regionSize + 1) dark = true; // solid finder L, left and bottom
    else if (ly === 0) dark = lx % 2 === 0; // top clock track, white at the upper right
    else if (lx === regionSize + 1) dark = ly % 2 === 1; // right clock track
    else {
      const r = Math.floor(y / (regionSize + 2)) * regionSize + ly - 1;
      const c = Math.floor(x / (regionSize + 2)) * regionSize + lx - 1;
      dark = grid[r][c] === 1;
    }
    if (dark) data.push({ [COL]: x + quietZone, [ROW]: symbolSize - 1 - y + quietZone });
  }
}

// Plot: reads only data and the constants above
const side = Math.max(...data.map((d) => Math.max(d[COL], d[ROW]))) + 1 + quietZone;
const indices = Array.from({ length: side }, (_, i) => String(i));
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: [
    {
      text: "datamatrix-basic · javascript · echarts · anyplot.ai",
      left: "center",
      top: 40,
      textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    },
    {
      text: `Encodes: ${content}`,
      left: "center",
      top: 1100,
      textStyle: { color: t.inkSoft, fontSize: 18, fontWeight: "normal" },
    },
  ],
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      `Dark module<br/>column ${Number(p.value[0]) - quietZone + 1}, row ${side - quietZone - Number(p.value[1])} from the top`,
  },
  graphic: [
    { type: "rect", left: "center", top: 170, z: 1, shape: { width: 900, height: 900 }, style: { fill: PAPER } },
  ],
  grid: { left: "center", top: 170, width: 900, height: 900 },
  xAxis: {
    type: "category",
    data: indices,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: indices,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      // ECharts has no barcode series: one square rect per dark module.
      type: "custom",
      coordinateSystem: "cartesian2d",
      data: data.map((d) => [String(d[COL]), String(d[ROW])]),
      renderItem: (params, api) => {
        const center = api.coord([api.value(0), api.value(1)]);
        const size = api.size([1, 1]);
        return {
          type: "rect",
          shape: {
            x: center[0] - size[0] / 2,
            y: center[1] - size[1] / 2,
            width: size[0],
            height: size[1],
          },
          style: { fill: MODULE },
        };
      },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
