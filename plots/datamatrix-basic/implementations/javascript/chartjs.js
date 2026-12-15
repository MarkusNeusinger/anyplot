// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CONTENT = "Content"; // role: content

// Data: replace this block with the text to encode
const data = [{ [CONTENT]: "SERIAL:12345678" }];

// Plot: reads only data and the constants above.
// Encodes the text as a 16x16 ECC 200 symbol (ISO/IEC 16022): ASCII encodation (digit pairs
// packed) -> pad to 12 codewords -> 12 Reed-Solomon check codewords over GF(256) ->
// standard module placement -> finder and clock tracks.
const text = data[0][CONTENT];
const SIZE = 16;
const REGION = SIZE - 2; // data region without the finder and clock tracks
const DATA_WORDS = 12;
const CHECK_WORDS = 12;

const words = [];
for (let i = 0; i < text.length; i++) {
  const pair = text.slice(i, i + 2);
  if (/^\d\d$/.test(pair)) {
    words.push(130 + Number(pair));
    i++;
  } else {
    words.push(text.charCodeAt(i) + 1);
  }
}
if (words.length < DATA_WORDS) words.push(129); // first pad codeword
while (words.length < DATA_WORDS) {
  const pos = words.length + 1;
  const scrambled = 129 + ((149 * pos) % 253) + 1;
  words.push(scrambled > 254 ? scrambled - 254 : scrambled);
}

// GF(256) with the primitive polynomial x^8+x^5+x^3+x^2+1 (0x12D)
const exp = new Array(512).fill(0);
const log = new Array(256).fill(0);
for (let i = 0, x = 1; i < 255; i++) {
  exp[i] = x;
  log[x] = i;
  x <<= 1;
  if (x & 256) x ^= 0x12d;
}
for (let i = 255; i < 512; i++) exp[i] = exp[i - 255];
const gfMul = (a, b) => (a && b ? exp[log[a] + log[b]] : 0);

let generator = [1]; // product of (x - alpha^i), i = 1..CHECK_WORDS
for (let i = 1; i <= CHECK_WORDS; i++) {
  const next = new Array(generator.length + 1).fill(0);
  generator.forEach((c, j) => {
    next[j] ^= c;
    next[j + 1] ^= gfMul(c, exp[i]);
  });
  generator = next;
}
const check = new Array(CHECK_WORDS).fill(0);
for (const w of words) {
  const lead = w ^ check[0];
  check.shift();
  check.push(0);
  for (let j = 0; j < CHECK_WORDS; j++) check[j] ^= gfMul(lead, generator[j + 1]);
}
const codewords = words.concat(check);

// Annex F placement: each cell of the region receives one bit of one codeword
const placed = new Array(REGION * REGION).fill(-1);
const setBit = (r, c, word, bit) => {
  if (r < 0) {
    r += REGION;
    c += 4 - ((REGION + 4) % 8);
  }
  if (c < 0) {
    c += REGION;
    r += 4 - ((REGION + 4) % 8);
  }
  placed[r * REGION + c] = (codewords[word - 1] >> (8 - bit)) & 1;
};
const setUtah = (r, c, word) => {
  [[-2, -2], [-2, -1], [-1, -2], [-1, -1], [-1, 0], [0, -2], [0, -1], [0, 0]].forEach(([dr, dc], k) =>
    setBit(r + dr, c + dc, word, k + 1)
  );
};
const setCorner = (word, cells) => cells.forEach(([r, c], k) => setBit(r, c, word, k + 1));
let word = 1;
let r = 4;
let c = 0;
do {
  if (r === REGION && c === 0)
    setCorner(word++, [[REGION - 1, 0], [REGION - 1, 1], [REGION - 1, 2], [0, REGION - 2], [0, REGION - 1], [1, REGION - 1], [2, REGION - 1], [3, REGION - 1]]);
  if (r === REGION - 2 && c === 0 && REGION % 4)
    setCorner(word++, [[REGION - 3, 0], [REGION - 2, 0], [REGION - 1, 0], [0, REGION - 4], [0, REGION - 3], [0, REGION - 2], [0, REGION - 1], [1, REGION - 1]]);
  do {
    if (r < REGION && c >= 0 && placed[r * REGION + c] < 0) setUtah(r, c, word++);
    r -= 2;
    c += 2;
  } while (r >= 0 && c < REGION);
  r += 1;
  c += 3;
  do {
    if (r >= 0 && c < REGION && placed[r * REGION + c] < 0) setUtah(r, c, word++);
    r += 2;
    c -= 2;
  } while (r < REGION && c >= 0);
  r += 3;
  c += 1;
} while (r < REGION || c < REGION);
if (placed[REGION * REGION - 1] < 0) {
  placed[REGION * REGION - 1] = 1; // fixed pattern in the lower right corner of the region
  placed[REGION * REGION - REGION - 2] = 1;
}

const modules = []; // the dark modules as {row, col}
for (let row = 0; row < SIZE; row++) {
  for (let col = 0; col < SIZE; col++) {
    let dark;
    if (col === 0 || row === SIZE - 1) dark = true; // solid L-shaped finder: left and bottom
    else if (row === 0) dark = col % 2 === 0; // clock track along the top
    else if (col === SIZE - 1) dark = row % 2 === 1; // clock track down the right edge
    else dark = placed[(row - 1) * REGION + (col - 1)] === 1;
    if (dark) modules.push({ row, col });
  }
}

const QUIET = 2; // quiet zone width in modules
const grid = SIZE;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// The padding makes the plot area square, so one module is as wide as it is tall
const PAD_TOP = 24;
const PAD_BOTTOM = 40;
const HEADER_H = 22 * 1.2 + 14 + 16 * 1.2 + 20;
const sidePad = (window.ANYPLOT_SIZE.width - (window.ANYPLOT_SIZE.height - PAD_TOP - PAD_BOTTOM - HEADER_H)) / 2;

// White tile behind the modules, in both themes: black on white is what the symbology needs
const quietTile = {
  id: "quietTile",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const left = scales.x.getPixelForValue(-QUIET - 0.5);
    const right = scales.x.getPixelForValue(grid - 0.5 + QUIET);
    const top = scales.y.getPixelForValue(-QUIET - 0.5);
    const bottom = scales.y.getPixelForValue(grid - 0.5 + QUIET);
    ctx.save();
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(left, top, right - left, bottom - top);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Dark modules",
        data: modules.map((m) => ({ x: m.col, y: m.row })),
        pointStyle: "rect",
        // a square pointStyle "rect" has side radius * sqrt(2); the extra 0.6 px closes hairline seams
        pointRadius: (ctx) => {
          const { chartArea, scales } = ctx.chart;
          if (!chartArea) return 0;
          const cell = (chartArea.right - chartArea.left) / (scales.x.max - scales.x.min);
          return (cell + 0.6) / Math.SQRT2;
        },
        pointHoverRadius: 0,
        backgroundColor: "#000000",
        borderWidth: 0,
      },
    ],
  },
  plugins: [quietTile],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: PAD_TOP, bottom: PAD_BOTTOM, left: sidePad, right: sidePad } },
    scales: {
      x: { display: false, min: -QUIET - 0.5, max: grid - 0.5 + QUIET },
      y: { display: false, reverse: true, min: -QUIET - 0.5, max: grid - 0.5 + QUIET },
    },
    plugins: {
      legend: { display: false },
      tooltip: { enabled: false },
      title: {
        display: true,
        text: "datamatrix-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 10, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: `Encodes "${text}" · ${grid}×${grid} modules · ECC 200`,
        color: t.inkSoft,
        font: { size: 16, style: "normal" },
        padding: { bottom: 20 },
      },
    },
  },
});
