// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const PAPER = "#FAF8F1"; // white tile behind the symbol, in both themes
const MODULE = "#1A1A17"; // dark modules, black on white in both themes

// Columns: one record per dark module
const COL = "col"; // role: content
const ROW = "row"; // role: size

// Data: replace this block with your own symbol; data holds one {col, row} record per dark module
// A real ISO/IEC 16022 ECC 200 symbol: ASCII encodation (a digit pair becomes one
// codeword 130 + its number, any other character its code + 1), pad codewords
// (129, then the scrambled 253-state pads), Reed-Solomon check codewords over
// GF(256) with polynomial 0x12D and roots 2^1..2^nEcc, and the Annex F module
// placement. A reader returns `content`.
const content = "PART:TRQ-4471/LOT:2609A";
const quietZone = 2; // modules of clear space required on every side

// Symbol sizes ECC 200 (square, one region up to 26x26): [side, data codewords, check codewords]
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

// ASCII encodation
const words = [];
for (let i = 0; i < content.length; i += 1) {
  const pair = content.slice(i, i + 2);
  if (/^\d\d$/.test(pair)) {
    words.push(130 + Number(pair));
    i += 1;
  } else {
    words.push(content.charCodeAt(i) + 1);
  }
}
const [symbolSize, nData, nEcc] = SIZES.find((s) => s[1] >= words.length);

// Pad codewords: 129, then pseudo-random pads from the 253-state sequence
words.push(129);
while (words.length < nData) {
  const pad = 129 + ((149 * (words.length + 1)) % 253) + 1; // 1-based codeword position
  words.push(pad > 254 ? pad - 254 : pad);
}

// Reed-Solomon over GF(256), polynomial 0x12D
const exp = new Array(512);
const log = new Array(256);
for (let i = 0, x = 1; i < 255; i += 1) {
  exp[i] = x;
  log[x] = i;
  x <<= 1;
  if (x & 0x100) x ^= 0x12d;
}
for (let i = 255; i < 512; i += 1) exp[i] = exp[i - 255];
const gfMul = (a, b) => (a && b ? exp[log[a] + log[b]] : 0);
let generator = [1];
for (let i = 1; i <= nEcc; i += 1) {
  const next = new Array(generator.length + 1).fill(0);
  generator.forEach((g, k) => {
    next[k] ^= gfMul(g, exp[i]);
    next[k + 1] ^= g;
  });
  generator = next; // low-order coefficient first
}
const ecc = new Array(nEcc).fill(0);
for (const w of words) {
  const feedback = w ^ ecc[nEcc - 1];
  for (let k = nEcc - 1; k > 0; k -= 1) ecc[k] = ecc[k - 1] ^ gfMul(feedback, generator[k]);
  ecc[0] = gfMul(feedback, generator[0]);
}
const codewords = words.concat(ecc.slice().reverse());

// Annex F module placement in the data region (symbol minus finder and clock tracks)
const nrow = symbolSize - 2;
const ncol = symbolSize - 2;
const placed = new Array(nrow * ncol).fill(0); // codeword number * 10 + bit (1 = most significant), 0 = free
let chr = 1;
const put = (r, c, bit) => {
  if (r < 0) {
    r += nrow;
    c += 4 - ((nrow + 4) % 8);
  }
  if (c < 0) {
    c += ncol;
    r += 4 - ((ncol + 4) % 8);
  }
  placed[r * ncol + c] = chr * 10 + bit;
};
const utah = (r, c) => {
  put(r - 2, c - 2, 1);
  put(r - 2, c - 1, 2);
  put(r - 1, c - 2, 3);
  put(r - 1, c - 1, 4);
  put(r - 1, c, 5);
  put(r, c - 2, 6);
  put(r, c - 1, 7);
  put(r, c, 8);
};
const corner = (cells) => cells.forEach(([r, c], k) => put(r, c, k + 1));
let r = 4;
let c = 0;
do {
  if (r === nrow && c === 0) {
    corner([[nrow - 1, 0], [nrow - 1, 1], [nrow - 1, 2], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1], [2, ncol - 1], [3, ncol - 1]]);
    chr += 1;
  }
  if (r === nrow - 2 && c === 0 && ncol % 4) {
    corner([[nrow - 3, 0], [nrow - 2, 0], [nrow - 1, 0], [0, ncol - 4], [0, ncol - 3], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1]]);
    chr += 1;
  }
  if (r === nrow - 2 && c === 0 && ncol % 8 === 4) {
    corner([[nrow - 3, 0], [nrow - 2, 0], [nrow - 1, 0], [0, ncol - 2], [0, ncol - 1], [1, ncol - 1], [2, ncol - 1], [3, ncol - 1]]);
    chr += 1;
  }
  if (r === nrow + 4 && c === 2 && ncol % 8 === 0) {
    corner([[nrow - 1, 0], [nrow - 1, ncol - 1], [0, ncol - 3], [0, ncol - 2], [0, ncol - 1], [1, ncol - 3], [1, ncol - 2], [1, ncol - 1]]);
    chr += 1;
  }
  do {
    if (r < nrow && c >= 0 && !placed[r * ncol + c]) {
      utah(r, c);
      chr += 1;
    }
    r -= 2;
    c += 2;
  } while (r >= 0 && c < ncol);
  r += 1;
  c += 3;
  do {
    if (r >= 0 && c < ncol && !placed[r * ncol + c]) {
      utah(r, c);
      chr += 1;
    }
    r += 2;
    c -= 2;
  } while (r < nrow && c >= 0);
  r += 3;
  c += 1;
} while (r < nrow || c < ncol);

// Region bits: placed value -> bit of its codeword (bit 1 is the most significant)
const region = placed.map((p) => (p ? (codewords[Math.floor(p / 10) - 1] >> (8 - (p % 10))) & 1 : -1));
const fixedCorner = region[nrow * ncol - 1] === -1; // unfilled lower-right 2x2 pattern
const regionBit = (rr, cc) => {
  const b = region[rr * ncol + cc];
  if (b !== -1) return b === 1;
  return fixedCorner && rr === cc && rr >= nrow - 2; // the fixed pattern: dark on the main diagonal
};

const data = [];
for (let sRow = 0; sRow < symbolSize; sRow += 1) {
  for (let sCol = 0; sCol < symbolSize; sCol += 1) {
    let dark;
    if (sCol === 0 || sRow === symbolSize - 1) {
      dark = true; // solid L-shaped finder pattern, left and bottom
    } else if (sRow === 0) {
      dark = sCol % 2 === 0; // clock track on top, dark at the finder, light in the upper right corner
    } else if (sCol === symbolSize - 1) {
      dark = sRow % 2 === 1; // clock track on the right, dark next to the bottom finder row
    } else {
      dark = regionBit(sRow - 1, sCol - 1);
    }
    if (dark) data.push({ [COL]: sCol + quietZone, [ROW]: sRow + quietZone });
  }
}

// Plot: reads only data and the constants above
const side = Math.max(...data.map((d) => Math.max(d[COL], d[ROW]))) + 1 + quietZone;
const indices = Array.from({ length: side }, (_, i) => String(i));
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "datamatrix-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 40,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  graphic: [
    { type: "rect", left: "center", top: 170, z: 1, shape: { width: 900, height: 900 }, style: { fill: PAPER } },
    {
      type: "text",
      left: "center",
      top: 1120,
      style: { text: `Encodes: ${content}`, fill: t.inkSoft, fontSize: 22, textAlign: "center" },
    },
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
    inverse: true, // row 0 on top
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
          silent: true,
        };
      },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
