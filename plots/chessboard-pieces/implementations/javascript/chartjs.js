// anyplot.ai
// chessboard-pieces: Chess Board with Pieces for Position Diagrams
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SQUARE = "square"; // role: square
const PIECE = "piece"; // role: piece

const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];
const WHITE_GLYPH = { K: "♔", Q: "♕", R: "♖", B: "♗", N: "♘", P: "♙" };
const BLACK_GLYPH = { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" };

// Data: Fool's Mate, the fastest possible checkmate (1. f3 e5  2. g4 Qh4#)
const data = [
  ["a1", "R"], ["b1", "N"], ["c1", "B"], ["d1", "Q"], ["e1", "K"], ["f1", "B"], ["g1", "N"], ["h1", "R"],
  ["a2", "P"], ["b2", "P"], ["c2", "P"], ["d2", "P"], ["e2", "P"], ["h2", "P"], ["f3", "P"], ["g4", "P"],
  ["a7", "p"], ["b7", "p"], ["c7", "p"], ["d7", "p"], ["f7", "p"], ["g7", "p"], ["h7", "p"], ["e5", "p"],
  ["a8", "r"], ["b8", "n"], ["c8", "b"], ["e8", "k"], ["f8", "b"], ["g8", "n"], ["h8", "r"], ["h4", "q"],
].map(([square, piece]) => ({ [SQUARE]: square, [PIECE]: piece }));

// Plot: reads only data and the constants above
// Chess armies keep a fixed black/white identity regardless of page theme,
// the same way an Imprint data color stays constant across light and dark.
const WHITE_PIECE = "#F0EFE8";
const BLACK_PIECE = "#1A1A17";
const isLightSquare = (file, rank) => (file + rank) % 2 === 1; // a1 dark, h1 light
const squareTint = (alpha) => (t.theme === "light" ? `rgba(26,26,23,${alpha})` : `rgba(240,239,232,${alpha})`);
// h1 stays the light square in both themes: on dark the light squares take the stronger tint
const LIGHT_SQUARE = squareTint(t.theme === "light" ? 0.05 : 0.2);
const DARK_SQUARE = squareTint(t.theme === "light" ? 0.2 : 0.05);
const NAMES = { K: "King", Q: "Queen", R: "Rook", B: "Bishop", N: "Knight", P: "Pawn" };

// Each piece is one scatter point at its square's centre, drawn as its glyph.
const glyphImage = (code, size) => {
  const isWhite = code === code.toUpperCase();
  const img = document.createElement("canvas");
  img.width = size;
  img.height = size;
  const g = img.getContext("2d");
  g.font = `${Math.round(size * 0.9)}px "DejaVu Sans", sans-serif`;
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.lineJoin = "round";
  g.lineWidth = size * 0.05;
  g.strokeStyle = isWhite ? BLACK_PIECE : WHITE_PIECE;
  g.fillStyle = isWhite ? WHITE_PIECE : BLACK_PIECE;
  const glyph = isWhite ? WHITE_GLYPH[code] : BLACK_GLYPH[code];
  g.strokeText(glyph, size / 2, size * 0.52);
  g.fillText(glyph, size / 2, size * 0.52);
  return img;
};
const points = data.map((d) => ({
  x: FILES.indexOf(d[SQUARE][0]) + 0.5,
  y: Number(d[SQUARE][1]) - 0.5,
  name: `${NAMES[d[PIECE].toUpperCase()]} ${d[SQUARE]}`,
}));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Board plugin ------------------------------------------------------------
// Chart.js has no board chart type: the plugin squares the plot area (leaving
// room for the coordinates) and paints squares, frame and labels behind the
// scatter points that carry the pieces.
let board = null;
const chessBoardPlugin = {
  id: "chessBoard",
  afterLayout(chart) {
    const { chartArea, scales } = chart;
    const padLeft = chartArea.width * 0.045;
    const padBottom = chartArea.height * 0.045;
    const usableWidth = chartArea.width - padLeft;
    const usableHeight = chartArea.height - padBottom;
    const size = Math.min(usableWidth, usableHeight);
    const left = chartArea.left + padLeft + (usableWidth - size) / 2;
    const top = chartArea.top + (usableHeight - size) / 2;
    Object.assign(scales.x, { left, right: left + size, width: size, _startPixel: left, _endPixel: left + size, _length: size });
    Object.assign(scales.y, { top, bottom: top + size, height: size, _startPixel: top, _endPixel: top + size, _length: size });
    chart.chartArea = { left, right: left + size, top, bottom: top + size, width: size, height: size };
    board = { left, top, size, cell: size / 8 };
    const ds = chart.data.datasets[0];
    // Chart.js draws an image point style at the image's own size, so size it to the piece
    const pieceSize = Math.round(board.cell * 0.9);
    ds.pointStyle = data.map((d) => glyphImage(d[PIECE], pieceSize));
    ds.pointRadius = pieceSize / 2;
    ds.pointHoverRadius = pieceSize / 2;
  },
  beforeDatasetsDraw(chart) {
    const { ctx } = chart;
    const { left, top, size, cell } = board;
    ctx.save();
    for (let file = 1; file <= 8; file++) {
      for (let rank = 1; rank <= 8; rank++) {
        ctx.fillStyle = isLightSquare(file, rank) ? LIGHT_SQUARE : DARK_SQUARE;
        ctx.fillRect(left + (file - 1) * cell, top + (8 - rank) * cell, cell, cell);
      }
    }
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2;
    ctx.strokeRect(left, top, size, size);
    const labelSize = Math.round(cell * 0.16);
    ctx.fillStyle = t.inkSoft;
    ctx.font = `${labelSize}px "DejaVu Sans", sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    for (let file = 1; file <= 8; file++) {
      ctx.fillText(FILES[file - 1], left + (file - 0.5) * cell, top + size + labelSize * 0.4);
    }
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    for (let rank = 1; rank <= 8; rank++) {
      ctx.fillText(String(rank), left - labelSize * 0.5, top + (8 - rank + 0.5) * cell);
    }
    ctx.restore();
  },
  afterDraw() {
    window.__anyplotReady = true;
  },
};
Chart.register(chessBoardPlugin);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets: [{ data: points }] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    plugins: {
      title: {
        display: true,
        text: "Fool's Mate · chessboard-pieces · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: { callbacks: { label: (c) => c.raw.name } },
    },
    scales: {
      x: { display: false, min: 0, max: 8 },
      y: { display: false, min: 0, max: 8 },
    },
  },
});
