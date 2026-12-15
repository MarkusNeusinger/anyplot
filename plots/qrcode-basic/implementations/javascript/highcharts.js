// anyplot.ai
// qrcode-basic: Basic QR Code Generator
// Library: highcharts 12.6.0 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-24
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Scan colors: a QR code is read as dark modules on a light tile in both themes,
// so these stay fixed while the page chrome flips
const TILE_COLOR = "#FAF8F1";
const MODULE_COLOR = "#1A1A17";
const QUIET_ZONE = 4; // modules of blank tile on every side, as the QR standard asks

// Data: replace this block with your own matrix (1 = dark module), one row per array;
// this one encodes "https://anyplot.ai" (version 2, error correction level M, mask 1)
const data = [
  [1,1,1,1,1,1,1,0,1,0,1,0,1,0,1,0,0,0,1,1,1,1,1,1,1],
  [1,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,1,0,1,0,0,0,0,0,1],
  [1,0,1,1,1,0,1,0,1,1,0,1,1,1,0,1,1,0,1,0,1,1,1,0,1],
  [1,0,1,1,1,0,1,0,0,1,0,0,0,0,0,0,0,0,1,0,1,1,1,0,1],
  [1,0,1,1,1,0,1,0,0,1,0,1,1,1,1,0,0,0,1,0,1,1,1,0,1],
  [1,0,0,0,0,0,1,0,1,0,1,0,1,0,0,0,0,0,1,0,0,0,0,0,1],
  [1,1,1,1,1,1,1,0,1,0,1,0,1,0,1,0,1,0,1,1,1,1,1,1,1],
  [0,0,0,0,0,0,0,0,0,1,0,0,1,0,0,1,1,0,0,0,0,0,0,0,0],
  [1,0,1,0,0,0,1,1,0,0,0,1,0,1,1,0,1,0,0,1,0,0,1,0,1],
  [1,0,0,1,0,0,0,0,1,1,1,1,1,1,0,1,0,0,1,1,0,1,0,1,1],
  [0,1,1,1,1,1,1,1,0,0,0,1,1,0,0,1,1,0,0,0,1,1,1,0,1],
  [0,0,1,0,1,0,0,1,0,1,1,1,1,1,0,0,1,0,1,0,0,1,0,0,0],
  [0,1,1,1,0,0,1,1,0,1,0,0,1,1,0,1,0,0,1,1,0,0,0,0,1],
  [0,1,0,1,1,1,0,0,1,0,1,0,1,0,0,1,1,1,1,1,0,0,0,1,1],
  [1,1,1,0,0,1,1,0,1,0,1,0,1,1,1,1,0,1,0,0,0,1,1,0,1],
  [0,0,1,1,0,1,0,0,0,1,0,1,1,0,1,1,1,1,0,1,1,1,0,0,0],
  [1,1,0,0,1,0,1,1,0,0,1,0,0,1,1,0,1,1,1,1,1,0,0,1,0],
  [0,0,0,0,0,0,0,0,1,0,1,0,0,1,1,0,1,0,0,0,1,0,0,0,1],
  [1,1,1,1,1,1,1,0,1,1,0,1,0,0,0,0,1,0,1,0,1,0,0,0,1],
  [1,0,0,0,0,0,1,0,0,0,0,0,0,1,0,1,1,0,0,0,1,0,0,0,1],
  [1,0,1,1,1,0,1,0,0,0,1,1,1,1,0,1,1,1,1,1,1,0,0,1,1],
  [1,0,1,1,1,0,1,0,0,0,0,0,1,0,0,0,0,1,0,0,1,0,1,1,0],
  [1,0,1,1,1,0,1,0,1,1,1,0,1,1,1,0,0,0,0,1,1,1,0,1,1],
  [1,0,0,0,0,0,1,0,0,1,1,1,1,0,1,0,1,0,0,1,1,0,0,0,0],
  [1,1,1,1,1,1,1,0,1,1,0,0,0,1,1,0,1,1,1,0,0,1,0,0,1],
];

// Plot: reads only data and the constants above
const TITLE = "qrcode-basic · javascript · highcharts · anyplot.ai";
const titleFontSize = TITLE.length > 67
  ? Math.max(Math.round(22 * 67 / TITLE.length), 14) + "px"
  : "22px";
const size = data.length;
const version = (size - 17) / 4;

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
    style: { color: t.ink, fontSize: titleFontSize, fontWeight: "600" },
    margin: 20,
  },
  subtitle: {
    text: "Version " + version + " · " + size + " × " + size + " modules",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Square tile centred in the plot area, one whole device pixel per module edge
const totalMods = size + 2 * QUIET_ZONE;
const tileSize = Math.min(chart.plotWidth, chart.plotHeight);
const cellSize = tileSize / totalMods;
const offsetX = chart.plotLeft + (chart.plotWidth - tileSize) / 2;
const offsetY = chart.plotTop + (chart.plotHeight - tileSize) / 2;

chart.renderer
  .rect(offsetX, offsetY, tileSize, tileSize)
  .attr({ fill: TILE_COLOR, zIndex: 3, "shape-rendering": "crispEdges" })
  .add();

data.forEach((row, r) => {
  row.forEach((dark, c) => {
    if (!dark) return;
    chart.renderer
      .rect(offsetX + (c + QUIET_ZONE) * cellSize, offsetY + (r + QUIET_ZONE) * cellSize, cellSize, cellSize)
      .attr({ fill: MODULE_COLOR, zIndex: 4, "shape-rendering": "crispEdges" })
      .add();
  });
});
