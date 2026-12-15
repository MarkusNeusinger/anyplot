// anyplot.ai
// qrcode-basic: Basic QR Code Generator
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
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

// The plot area is a square tile: the axes span the code plus its quiet zone,
// so one axis unit is one module and a square marker of that width fills it
const MARGIN = [90, 60, 30, 60];
const { width, height } = window.ANYPLOT_SIZE;
const plotSide = Math.min(width - MARGIN[1] - MARGIN[3], height - MARGIN[0] - MARGIN[2]);
const moduleSize = plotSide / (size + 2 * QUIET_ZONE);

// Dark modules as scatter points at module centres (row 0 is the top row)
const darkModules = data.flatMap((row, r) =>
  row.flatMap((dark, c) => (dark ? [[c + 0.5, r + 0.5]] : []))
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    plotBackgroundColor: TILE_COLOR,
    animation: false,
    style: { fontFamily: "inherit" },
    margin: MARGIN,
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
  xAxis: {
    visible: false,
    min: -QUIET_ZONE,
    max: size + QUIET_ZONE,
    startOnTick: false,
    endOnTick: false,
  },
  yAxis: {
    visible: false,
    reversed: true,
    min: -QUIET_ZONE,
    max: size + QUIET_ZONE,
    startOnTick: false,
    endOnTick: false,
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, states: { inactive: { enabled: false } } },
    scatter: {
      color: MODULE_COLOR,
      marker: {
        symbol: "square",
        radius: moduleSize / 2 + 0.25,
        fillColor: MODULE_COLOR,
        lineWidth: 0,
        states: { hover: { enabled: false } },
      },
    },
  },
  series: [{ name: "Dark modules", data: darkModules }],
});
