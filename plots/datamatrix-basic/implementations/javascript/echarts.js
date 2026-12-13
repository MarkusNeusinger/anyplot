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
// ISO/IEC 16022 Data Matrix layout: a solid L-shaped finder pattern runs the
// full left column + bottom row for orientation lock, and an alternating
// "clock track" runs the top row + right column as a module-size reference.
// Everything inside that border is the ECC 200 encoded payload. No barcode
// encoder is available in the browser sandbox, so the interior is filled with
// a deterministic pseudo-random pattern seeded from the payload string, a
// stand-in for the visual density of encoded data, not a scannable symbol.
const content = "PART:TRQ-4471/LOT:2609A";
const symbolSize = 20; // modules per side of the encoded symbol (even, per ISO 16022)
const quietZone = 2; // modules of clear space required on every side
const gridSize = symbolSize + quietZone * 2;

const mulberry32 = (seed) => () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
  return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
};
let seed = 42;
for (let i = 0; i < content.length; i += 1) {
  seed = (seed * 31 + content.charCodeAt(i)) >>> 0;
}
const rand = mulberry32(seed);

const data = [];
for (let row = 0; row < gridSize; row += 1) {
  for (let col = 0; col < gridSize; col += 1) {
    const sRow = row - quietZone;
    const sCol = col - quietZone;
    const inSymbol = sRow >= 0 && sRow < symbolSize && sCol >= 0 && sCol < symbolSize;
    if (!inSymbol) continue; // quiet zone stays blank (page background)

    let dark;
    if (sCol === 0 || sRow === 0) {
      dark = true; // solid L-shaped finder pattern, left and bottom
    } else if (sRow === symbolSize - 1 || sCol === symbolSize - 1) {
      dark = sRow === symbolSize - 1 ? sCol % 2 === 0 : sRow % 2 === 0; // clock pattern: starts dark at the finder, ends light in the top right corner
    } else {
      dark = rand() < 0.5; // ECC 200 payload stand-in
    }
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
          silent: true,
        };
      },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
