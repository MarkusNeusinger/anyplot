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
// A real ECC 200 Data Matrix per ISO/IEC 16022: ASCII codewords (a digit pair
// packs into one codeword), pad codewords, Reed-Solomon check codewords over
// GF(256) with polynomial 0x12D, and the Annex F module placement, so a
// standard reader returns the content.
const content = "PART:TRQ-4471/LOT:2609A";
const quietZone = 2; // modules of clear space required on every side

// Square symbols with one data region: [side, data codewords, check codewords]
const SIZES = [[10, 3, 5], [12, 5, 7], [14, 8, 10], [16, 12, 12], [18, 18, 14], [20, 22, 18], [22, 30, 20], [24, 36, 24], [26, 44, 28]];

// ASCII encodation: a digit pair is 130 + its number, any other character is its code + 1
const codewords = [];
for (let i = 0; i < content.length; i += 1) {
  if (/^\d\d$/.test(content.slice(i, i + 2))) {
    codewords.push(130 + Number(content.slice(i, i + 2)));
    i += 1;
  } else {
    codewords.push(content.charCodeAt(i) + 1);
  }
}
// The next size that holds the codewords
const [symbolSize, dataCount, checkCount] = SIZES.find(([, capacity]) => capacity >= codewords.length);
// Pad codewords: 129 first, then 129 + (149 * position mod 253) + 1, wrapped into 1..254
const encodedCount = codewords.length;
while (codewords.length < dataCount) {
  const scrambled = 130 + ((149 * (codewords.length + 1)) % 253);
  codewords.push(codewords.length === encodedCount ? 129 : scrambled > 254 ? scrambled - 254 : scrambled);
}

// Reed-Solomon check codewords: GF(256), polynomial 0x12D, generator roots 2^1 .. 2^checkCount
const expTable = [];
const logTable = [];
for (let i = 0, x = 1; i < 255; i += 1) {
  expTable[i] = x;
  logTable[x] = i;
  x = x * 2 >= 256 ? (x * 2) ^ 0x12d : x * 2;
}
const gfMul = (a, b) => (a && b ? expTable[(logTable[a] + logTable[b]) % 255] : 0);
let generator = [1];
for (let i = 1; i <= checkCount; i += 1) {
  const next = new Array(generator.length + 1).fill(0);
  generator.forEach((g, k) => {
    next[k] ^= g;
    next[k + 1] ^= gfMul(g, expTable[i]);
  });
  generator = next;
}
const checks = new Array(checkCount).fill(0);
codewords.forEach((cw) => {
  const lead = cw ^ checks[0];
  checks.shift();
  checks.push(0);
  generator.slice(1).forEach((g, k) => {
    checks[k] ^= gfMul(g, lead);
  });
});
const stream = codewords.concat(checks);

// Annex F placement of the codeword bits into the data region (bit 1 is the most significant)
const region = symbolSize - 2;
const placed = new Array(region * region).fill(-1);
const setBit = (row, col, cw, bit) => {
  if (row < 0) {
    row += region;
    col += 4 - ((region + 4) % 8);
  }
  if (col < 0) {
    col += region;
    row += 4 - ((region + 4) % 8);
  }
  placed[row * region + col] = (stream[cw] >> (8 - bit)) & 1;
};
const utah = (row, col, cw) => {
  [[-2, -2], [-2, -1], [-1, -2], [-1, -1], [-1, 0], [0, -2], [0, -1], [0, 0]].forEach(([dr, dc], k) => setBit(row + dr, col + dc, cw, k + 1));
};
const corners = [
  [[region - 1, 0], [region - 1, 1], [region - 1, 2], [0, region - 2], [0, region - 1], [1, region - 1], [2, region - 1], [3, region - 1]],
  [[region - 3, 0], [region - 2, 0], [region - 1, 0], [0, region - 4], [0, region - 3], [0, region - 2], [0, region - 1], [1, region - 1]],
  [[region - 3, 0], [region - 2, 0], [region - 1, 0], [0, region - 2], [0, region - 1], [1, region - 1], [2, region - 1], [3, region - 1]],
  [[region - 1, 0], [region - 1, region - 1], [0, region - 3], [0, region - 2], [0, region - 1], [1, region - 3], [1, region - 2], [1, region - 1]],
];
let cw = 0;
let r = 4;
let c = 0;
do {
  [r === region && c === 0, r === region - 2 && c === 0 && region % 4 !== 0, r === region - 2 && c === 0 && region % 8 === 4, r === region + 4 && c === 2 && region % 8 === 0].forEach((hit, k) => {
    if (hit) {
      corners[k].forEach(([cr, cc], bit) => setBit(cr, cc, cw, bit + 1));
      cw += 1;
    }
  });
  for (; r >= 0 && c < region; r -= 2, c += 2) {
    if (r < region && c >= 0 && placed[r * region + c] < 0) {
      utah(r, c, cw);
      cw += 1;
    }
  }
  r += 1;
  c += 3;
  for (; r < region && c >= 0; r += 2, c -= 2) {
    if (r >= 0 && c < region && placed[r * region + c] < 0) {
      utah(r, c, cw);
      cw += 1;
    }
  }
  r += 3;
  c += 1;
} while (r < region || c < region);
// Fixed pattern in the lower right corner when the placement leaves it open
if (placed[region * region - 1] < 0) {
  placed[region * region - 1] = 1;
  placed[region * region - region - 2] = 1;
}

// Symbol grid, first row on top: finder L on the left and bottom, clock track on the top and right
const data = [];
for (let row = 0; row < symbolSize + 2 * quietZone; row += 1) {
  for (let col = 0; col < symbolSize + 2 * quietZone; col += 1) {
    const sRow = row - quietZone;
    const sCol = col - quietZone;
    if (sRow < 0 || sRow >= symbolSize || sCol < 0 || sCol >= symbolSize) continue; // quiet zone stays blank
    let dark;
    if (sCol === 0 || sRow === symbolSize - 1) dark = true;
    else if (sRow === 0) dark = sCol % 2 === 0;
    else if (sCol === symbolSize - 1) dark = sRow % 2 === 1;
    else dark = placed[(sRow - 1) * region + (sCol - 1)] === 1;
    if (dark) data.push({ [COL]: col, [ROW]: row });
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
      top: 1110,
      z: 1,
      style: { text: `Encodes: ${content}`, fill: t.inkSoft, font: "500 20px sans-serif", textAlign: "center" },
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
    inverse: true, // first row on top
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
            x: center[0] - Math.abs(size[0]) / 2,
            y: center[1] - Math.abs(size[1]) / 2,
            width: Math.abs(size[0]),
            height: Math.abs(size[1]),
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
