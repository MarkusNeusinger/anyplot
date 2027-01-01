// anyplot.ai
// chessboard-pieces: Chess Board with Pieces for Position Diagrams
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants: the solid unicode symbols U+265A-265F draw every piece; white pieces
// get a light body and a dark contour, black pieces a dark body and a light contour.
// U+FE0E asks for the text form of the glyph, never the emoji one.
const GLYPHS = { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" };
const NAMES = { k: "king", q: "queen", r: "rook", b: "bishop", n: "knight", p: "pawn" };
const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];
const WHITE = "#FFFFFF";
const BLACK = "#1A1A17";

// Columns: set these to your data's column names
const SQUARE = "square";  // role: square
const PIECE = "piece";  // role: piece

// Data: replace this block with your own position, one object per piece
// Scholar's mate, final position after 1.e4 e5 2.Bc4 Nc6 3.Qh5 Nf6?? 4.Qxf7#
// (uppercase = white, lowercase = black).
const position = {
  e1: "K", a1: "R", h1: "R", c1: "B", b1: "N", g1: "N",
  f7: "Q", c4: "B", a2: "P", b2: "P", c2: "P", d2: "P",
  e4: "P", f2: "P", g2: "P", h2: "P",
  e8: "k", a8: "r", h8: "r", c8: "b", f8: "b", c6: "n", f6: "n",
  d8: "q", a7: "p", b7: "p", c7: "p", d7: "p", e5: "p", g7: "p", h7: "p",
};
const data = Object.entries(position).map(([sq, pc]) => ({ [SQUARE]: sq, [PIECE]: pc }));

// Plot: reads only data and the constants above
const title = "chessboard-pieces · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.round(22 * (title.length > 67 ? 67 / title.length : 1));

// Square plot area: the board is as large as the canvas allows between title and file labels
const { width, height } = window.ANYPLOT_SIZE;
const marginTop = 84;
const marginBottom = 56;
const boardSize = Math.min(height - marginTop - marginBottom, width - 120);
const marginSide = (width - boardSize) / 2;
const cell = boardSize / 8;

// Square tones: a1 dark, h1 light in both themes
const lightSquare = t.theme === "dark" ? "#B8B6AC" : t.elevatedBg;
const darkSquare = t.theme === "dark" ? "#85837A" : Highcharts.color(t.ink).setOpacity(0.16).get();

const squarePoints = (wantLight) => FILES.flatMap((file, f) =>
  [...Array(8).keys()]
    .filter((r) => ((f + r) % 2 === 1) === wantLight)
    .map((r) => ({ x: f + 0.5, y: r + 0.5, name: `${file}${r + 1}` })));

const squareSeries = (name, color, wantLight) => ({
  type: "scatter", name, color, data: squarePoints(wantLight), enableMouseTracking: false,
  marker: { symbol: "square", radius: cell / 2, fillColor: color, lineWidth: 0 },
  states: { inactive: { enabled: false } },
});

// One piece layer: every point carries its own label colour and contour by side
const glyphSize = `${Math.round(cell * 0.7)}px`;
const contourWidth = `${Math.max(2, Math.round(cell * 0.03))}px`;
const piecePoints = data.map((d) => {
  const isWhite = d[PIECE] === d[PIECE].toUpperCase();
  return {
    x: FILES.indexOf(d[SQUARE][0]) + 0.5,
    y: Number(d[SQUARE][1]) - 0.5,
    name: `${isWhite ? "White" : "Black"} ${NAMES[d[PIECE].toLowerCase()]} on ${d[SQUARE]}`,
    glyph: GLYPHS[d[PIECE].toLowerCase()] + "\uFE0E",
    dataLabels: { style: { color: isWhite ? WHITE : BLACK, fontSize: glyphSize, fontWeight: "normal",
                           textOutline: `${contourWidth} ${isWhite ? BLACK : WHITE}` } },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" },
           marginTop, marginBottom, marginLeft: marginSide, marginRight: marginSide,
           plotBorderWidth: 2, plotBorderColor: t.inkSoft },
  credits: { enabled: false },
  title: { text: title, style: { color: t.ink, fontSize: `${titleFontSize}px`, fontWeight: "600" } },
  subtitle: { text: "Scholar’s mate · final position after 4.Qxf7#",
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: { min: 0, max: 8, tickPositions: [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5],
           lineWidth: 0, tickLength: 0, gridLineWidth: 0,
           labels: { formatter() { return FILES[Math.floor(this.value)]; },
                     style: { color: t.inkSoft, fontSize: "16px" }, y: 26 } },
  yAxis: { min: 0, max: 8, tickPositions: [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5],
           title: { text: null }, lineWidth: 0, tickLength: 0, gridLineWidth: 0,
           startOnTick: false, endOnTick: false,
           labels: { formatter() { return String(Math.floor(this.value) + 1); },
                     style: { color: t.inkSoft, fontSize: "16px" }, x: -14 } },
  legend: { enabled: false },
  tooltip: { useHTML: false, headerFormat: "", pointFormat: "{point.name}" },
  plotOptions: { series: { animation: false, stickyTracking: false } },
  series: [
    squareSeries("Light squares", lightSquare, true),
    squareSeries("Dark squares", darkSquare, false),
    {
      type: "scatter", name: "Pieces", data: piecePoints,
      marker: { symbol: "square", radius: cell / 2, fillColor: "transparent", lineWidth: 0,
                states: { hover: { enabled: false } } },
      states: { hover: { enabled: false }, inactive: { enabled: false } },
      dataLabels: {
        enabled: true, allowOverlap: true, crop: false, overflow: "allow", inside: true,
        useHTML: false, verticalAlign: "middle", align: "center", y: -Math.round(cell * 0.03),
        formatter() { return this.point.glyph; },
      },
    },
  ],
});
