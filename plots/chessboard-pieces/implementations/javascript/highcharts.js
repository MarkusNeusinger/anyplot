// anyplot.ai
// chessboard-pieces: Chess Board with Pieces for Position Diagrams
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants: unicode chess symbols; hollow glyphs U+2654-2659 are white
// pieces, filled glyphs U+265A-265F are black pieces.
const GLYPHS = {
  K: "♔", Q: "♕", R: "♖", B: "♗", N: "♘", P: "♙",
  k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟",
};
const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];
const RANKS = ["1", "2", "3", "4", "5", "6", "7", "8"];

// Board and piece tones are fixed in both themes, so a light square stays
// lighter than a dark one and white pieces stay light, black pieces dark.
const LIGHT_SQUARE = "#EEE7D2";
const DARK_SQUARE = "#B4A98C";
const WHITE_PIECE_HALO = "#FFFFFF";
const BLACK_PIECE_INK = "#1A1A17";
const WHITE_PIECE_INK = "#1A1A17";
const BLACK_PIECE_HALO = "#F4EFE0";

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
const pieces = Object.fromEntries(data.map((d) => [d[SQUARE], d[PIECE]]));

const title = "chessboard-pieces · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.round(22 * (title.length > 67 ? 67 / title.length : 1));

// Margins make the plot area a square board centered on the mount
const { width, height } = window.ANYPLOT_SIZE;
const marginTop = 84;
const marginBottom = 52;
const boardSize = height - marginTop - marginBottom;
const marginSide = (width - boardSize) / 2;
const cell = boardSize / 8;

// One scatter point per square: a square marker is the square, its data
// label is the piece glyph.
const squares = RANKS.flatMap((rank, y) => FILES.map((file, x) => {
  const piece = pieces[`${file}${rank}`];
  const isLight = (x + y) % 2 === 1; // a1 dark, h1 light
  const isWhite = piece !== undefined && piece === piece.toUpperCase();
  return {
    x, y,
    color: isLight ? LIGHT_SQUARE : DARK_SQUARE,
    dataLabels: piece === undefined ? { enabled: false } : {
      enabled: true,
      format: GLYPHS[piece],
      style: {
        color: isWhite ? WHITE_PIECE_INK : BLACK_PIECE_INK,
        textOutline: `3px ${isWhite ? WHITE_PIECE_HALO : BLACK_PIECE_HALO}`,
      },
    },
  };
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" },
           marginTop, marginBottom, marginLeft: marginSide, marginRight: marginSide },
  credits: { enabled: false },
  title: { text: title, style: { color: t.ink, fontSize: `${titleFontSize}px`, fontWeight: "600" } },
  subtitle: { text: "Scholar’s mate · final position after 4.Qxf7#",
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: { categories: FILES, min: -0.5, max: 7.5, tickLength: 0, lineWidth: 0,
           tickPositions: [0, 1, 2, 3, 4, 5, 6, 7], startOnTick: false, endOnTick: false,
           gridLineWidth: 0,
           labels: { y: 28, style: { color: t.inkSoft, fontSize: "16px" } } },
  yAxis: { categories: RANKS, min: -0.5, max: 7.5, tickPositions: [0, 1, 2, 3, 4, 5, 6, 7], title: { text: null },
           gridLineWidth: 0, lineWidth: 0, startOnTick: false, endOnTick: false,
           labels: { x: -16, style: { color: t.inkSoft, fontSize: "16px" } } },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false },
    scatter: {
      marker: { symbol: "square", radius: cell / 2 + 0.5, lineWidth: 0 },
      dataLabels: { allowOverlap: true, crop: false, overflow: "allow", inside: true,
                    verticalAlign: "middle", y: 4, padding: 0,
                    style: { fontSize: `${Math.round(cell * 0.62)}px`, fontWeight: "normal" } },
    },
  },
  series: [{ type: "scatter", name: "Squares", data: squares }],
});
