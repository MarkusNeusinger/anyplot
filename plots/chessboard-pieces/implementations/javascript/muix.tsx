// anyplot.ai
// chessboard-pieces: Chess Board with Pieces for Position Diagrams
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import { ScatterChart } from "@mui/x-charts/ScatterChart";
import { useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];
// light wood is a pale step of the ochre family (ochre mixed into the light page tone), dark wood is ochre; same in both themes
const SQUARE_COLOR = { light: `color-mix(in srgb, ${t.palette[3]} 45%, #FAF8F1)`, dark: t.palette[3] };
// Pieces keep fixed inks so white and black read the same on both square colors in both themes
const PIECE_LIGHT = "#FAF8F1";
const PIECE_DARK = "#1A1A17";
const MARK_COLOR = t.palette[4]; // semantic: matte red frames the squares the position marks
const PIECE_ORDER = "KQRBNP"; // white glyphs U+2654-2659 and black glyphs U+265A-265F follow this order
const TEXT_STYLE = "︎"; // asks for the text glyph, not an emoji
const GLYPH_SHARE = 0.8; // glyph size as a share of the square, leaves an inset to the edges
const POSITION = "Scholar's Mate";
const MARKED = ["f7", "e8"]; // squares framed in red
const MARK_NOTE = "Qxf7#: the white queen on f7 checkmates the black king on e8";
const HEADER_H = 96;
const AXIS_SIZE = 48;
const PAD = 20;

// Columns: set these to your data's column names
const SQUARE = "Square"; // role: square
const PIECE = "Piece"; // role: piece

// Data: replace this block with your own position, one object per piece
// Position after Scholar's Mate (1.e4 e5 2.Qh5 Nc6 3.Bc4 Nf6?? 4.Qxf7#); uppercase is white, lowercase black
const data = Object.entries({
  e1: "K", f7: "Q", a1: "R", h1: "R", c1: "B", c4: "B", b1: "N", g1: "N",
  a2: "P", b2: "P", c2: "P", d2: "P", e4: "P", f2: "P", g2: "P", h2: "P",
  e8: "k", d8: "q", a8: "r", h8: "r", c8: "b", f8: "b", c6: "n", f6: "n",
  a7: "p", b7: "p", c7: "p", d7: "p", e5: "p", g7: "p", h7: "p",
}).map(([square, piece]) => ({ [SQUARE]: square, [PIECE]: piece }));

// Plot: reads only the parameters and the constants above
// A square is a point at its centre on a 0-8 grid; a1 is dark, so a square is light when file index + rank is even (h1 and a8 are light)
const place = (square) => ({ x: FILES.indexOf(square[0]) + 0.5, y: Number(square.slice(1)) - 0.5 });
const squares = FILES.flatMap((_, f) =>
  [1, 2, 3, 4, 5, 6, 7, 8].map((rank) => ({ x: f + 0.5, y: rank - 0.5, light: (f + rank) % 2 === 0 })),
);
const pieces = data.map((d) => {
  const code = d[PIECE];
  const index = PIECE_ORDER.indexOf(code.toUpperCase());
  return {
    ...place(d[SQUARE]),
    white: code === code.toUpperCase(),
    outline: String.fromCodePoint(0x2654 + index) + TEXT_STYLE,
    solid: String.fromCodePoint(0x265a + index) + TEXT_STYLE,
  };
});
const whitePieces = pieces.filter((p) => p.white);
const blackPieces = pieces.filter((p) => !p.white);
const markedSquares = MARKED.map(place);

const TITLE = `${POSITION} · chessboard-pieces · javascript · muix · anyplot.ai`;
const subtitle = `${whitePieces.length} white and ${blackPieces.length} black pieces · framed: ${MARK_NOTE}`;

// One scatter series per layer, drawn in this order; the marker slot below shapes each layer's points
const LAYERS = {
  light: { points: squares.filter((s) => s.light), color: SQUARE_COLOR.light },
  dark: { points: squares.filter((s) => !s.light), color: SQUARE_COLOR.dark },
  marks: { points: markedSquares, color: MARK_COLOR },
  white: { points: whitePieces, color: PIECE_LIGHT },
  black: { points: blackPieces, color: PIECE_DARK },
  frame: { points: [{ x: 4, y: 4 }], color: t.ink },
};

// The marker slot receives each point's pixel position; the cell is one eighth of the drawing area
function Marker({ seriesId, dataIndex, x, y }) {
  const { width } = useDrawingArea();
  const cell = width / FILES.length;
  const point = LAYERS[seriesId].points[dataIndex];
  const fill = LAYERS[seriesId].color;
  if (seriesId === "light" || seriesId === "dark") {
    return <rect x={x - cell / 2} y={y - cell / 2} width={cell} height={cell} fill={fill} />;
  }
  if (seriesId === "marks") {
    return <rect x={x - cell / 2 + 3} y={y - cell / 2 + 3} width={cell - 6} height={cell - 6} fill="none" stroke={fill} strokeWidth={5} />;
  }
  if (seriesId === "frame") {
    return <rect x={x - width / 2} y={y - width / 2} width={width} height={width} fill="none" stroke={fill} strokeWidth={3} />;
  }
  const glyph = {
    x,
    y,
    textAnchor: "middle" as const,
    dominantBaseline: "central" as const,
    fontSize: cell * GLYPH_SHARE,
    fontFamily: "'DejaVu Sans', 'Noto Sans Symbols 2', 'Segoe UI Symbol', sans-serif",
    pointerEvents: "none" as const,
  };
  // White pieces: the white glyph's outline over a light fill of the solid shape; black pieces: the solid glyph
  return seriesId === "white" ? (
    <g>
      <text fill={PIECE_LIGHT} stroke={PIECE_LIGHT} strokeWidth={cell * 0.08} strokeLinejoin="round" {...glyph}>
        {point.solid}
      </text>
      <text fill={PIECE_DARK} {...glyph}>
        {point.outline}
      </text>
    </g>
  ) : (
    <text fill={PIECE_DARK} {...glyph}>
      {point.solid}
    </text>
  );
}

const axisCommon = {
  min: 0,
  max: FILES.length,
  tickInterval: FILES.map((_, i) => i + 0.5),
  disableLine: true,
  disableTicks: true,
  tickLabelStyle: { fontSize: 16, fontWeight: 600, fill: t.inkSoft },
};

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  // The rank labels take an axis band on the left only; a matching right margin keeps the board centered
  const containerSide = Math.min(width - AXIS_SIZE, height - HEADER_H);

  return (
    <div style={{ width, height, background: t.pageBg, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{ height: HEADER_H, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6, paddingTop: 6 }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{subtitle}</div>
      </div>
      <ScatterChart
        width={containerSide + AXIS_SIZE}
        height={containerSide}
        margin={{ top: PAD, right: PAD + AXIS_SIZE, bottom: PAD, left: PAD }}
        skipAnimation
        hideLegend
        disableVoronoi
        slots={{ marker: Marker }}
        series={Object.entries(LAYERS).map(([id, layer]) => ({
          id,
          data: layer.points.map((p, i) => ({ id: `${id}-${i}`, x: p.x, y: p.y })),
          color: layer.color,
        }))}
        xAxis={[{ ...axisCommon, id: "file", height: AXIS_SIZE, valueFormatter: (v) => FILES[Math.floor(v)] }]}
        yAxis={[{ ...axisCommon, id: "rank", width: AXIS_SIZE, valueFormatter: (v) => String(Math.floor(v) + 1) }]}
      />
    </div>
  );
}
