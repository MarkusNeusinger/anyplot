// anyplot.ai
// datamatrix-basic: Basic Data Matrix 2D Barcode
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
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
