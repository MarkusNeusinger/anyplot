// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Real ECC 200 Data Matrix, 16x16 modules, encoding "SERIAL:12345678"
// (ASCII encodation: letters/':' as ASCII+1, digit pairs 12/34/56/78 as
// value+130, padded with codeword 129; GF(256) Reed-Solomon over the ISO
// 16022 field poly 0x12D with 12 correction codewords; module placement via
// the standard ISO/IEC 16022 Annex F "utah" corner-wrap algorithm). Row 0 and
// the last column carry the alternating timing pattern; column 0 and the
// last row carry the solid L-shaped finder pattern.
// Columns: set these to your data's column names
const CONTENT = "Content"; // role: content
const SIZE = "Size"; // role: size
const MODULES = "Modules"; // the encoded ECC 200 module grid, one string of 0/1 per row

// Data
const MODULE_ROWS = [
  "1010101010101011",
  "1010110010101110",
  "1000010101101001",
  "1110000100110010",
  "1001010000001101",
  "1000111001110010",
  "1010101001011011",
  "1111000001001100",
  "1111110100101001",
  "1100100011100010",
  "1100100010100001",
  "1100110101101000",
  "1100011000000001",
  "1011101001010100",
  "1010101001000011",
  "1111111111111111",
];
const data = [{ [CONTENT]: "SERIAL:12345678", [SIZE]: "16x16", [MODULES]: MODULE_ROWS }];

// Plot
const ENCODED_CONTENT = data[0][CONTENT];
const DM_MATRIX = data[0][MODULES].map((line) => [...line].map(Number));
const dmSize = DM_MATRIX.length; // modules per side
const TITLE = "datamatrix-basic · javascript · highcharts · anyplot.ai";

// Module colors: dark ink on cream (light) / near-white on near-black (dark)
const MODULE_COLOR = t.ink;
// Elevated (not page) background so the quiet zone reads as a distinct
// region against the page in both themes, not just in light mode.
const DM_BG = t.elevatedBg;

// Chart — square, transparent background, no axes
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [90, 60, 30, 60],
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
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Draw the Data Matrix using the Highcharts SVG renderer
const quietZone = 3; // >= 1 module quiet zone required for reliable scanning
const totalMods = dmSize + 2 * quietZone;

const plotW = chart.plotWidth;
const plotH = chart.plotHeight;

// Center a square code area within the plot area
const codeAreaSize = Math.min(plotW, plotH);
const offsetX = chart.plotLeft + (plotW - codeAreaSize) / 2;
const offsetY = chart.plotTop + (plotH - codeAreaSize) / 2;

const cellSize = codeAreaSize / totalMods;

// Quiet-zone background
chart.renderer
  .rect(offsetX, offsetY, codeAreaSize, codeAreaSize)
  .attr({ fill: DM_BG, zIndex: 3, "shape-rendering": "crispEdges" })
  .add();

// Dark modules (finder L-pattern, timing pattern, and encoded data region)
for (let row = 0; row < dmSize; row++) {
  for (let col = 0; col < dmSize; col++) {
    if (DM_MATRIX[row][col]) {
      chart.renderer
        .rect(
          offsetX + (col + quietZone) * cellSize,
          offsetY + (row + quietZone) * cellSize,
          cellSize,
          cellSize
        )
        .attr({ fill: MODULE_COLOR, zIndex: 4, "shape-rendering": "crispEdges" })
        .add();
    }
  }
}
