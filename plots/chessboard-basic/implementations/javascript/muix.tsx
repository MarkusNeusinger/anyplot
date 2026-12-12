// anyplot.ai
// chessboard-basic: Chess Board Grid Visualization
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24
//# anyplot-orientation: square
import { BarChart } from "@mui/x-charts/BarChart";
import { useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const HEADER_H = 96;
const AXIS_SIZE = 48;
const PAD = 20;
const SHADE_COLOR = { light: t.amber, dark: t.palette[3] }; // light and dark wood

// Columns: set these to your data's column names
const FILE = "File"; // role: columns
const RANK = "Rank"; // role: rows
const SHADE = "Shade"; // role: extra

// Data: one row per square; a1 is dark, so h1 and a8 are light
const data = Array.from({ length: 8 }, (_, r) => r + 1).flatMap((rank) =>
  Array.from({ length: 8 }, (_, f) => ({
    [FILE]: String.fromCharCode(97 + f),
    [RANK]: rank,
    [SHADE]: (f + rank) % 2 === 0 ? "light" : "dark",
  })),
);

// Plot: reads only data and the constants above
const files = [...new Set(data.map((d) => d[FILE]))];
const ranks = [...new Set(data.map((d) => d[RANK]))];
const shades = [...new Set(data.map((d) => d[SHADE]))];

const TITLE = "chessboard-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `${data.length} squares (${files.length}×${ranks.length}) · Algebraic notation (${files[0]}–${files[files.length - 1]}, ${ranks[0]}–${ranks[ranks.length - 1]})`;

// One unit-high stacked bar per square: rank r stacks on rank r-1 in every file column,
// and each rank has one series per shade that holds 1 only where that shade sits.
const series = ranks.flatMap((rank) =>
  shades.map((shade) => ({
    id: `${rank}-${shade}`,
    stack: "board",
    color: SHADE_COLOR[shade],
    data: files.map((file) =>
      data.some((d) => d[FILE] === file && d[RANK] === rank && d[SHADE] === shade) ? 1 : null,
    ),
  })),
);

const tickTextStyle = { fontSize: 16, fontWeight: 600, fill: t.inkSoft };

function Frame() {
  const { left, top, width, height } = useDrawingArea();
  return (
    <rect
      x={left}
      y={top}
      width={width}
      height={height}
      fill="none"
      stroke={t.ink}
      strokeWidth={3}
    />
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const side = Math.min(width, height - HEADER_H) - 2 * PAD - AXIS_SIZE;
  // The y axis band sits on the left only, so the right margin mirrors it to center the board
  const margin = { top: PAD, bottom: PAD, left: PAD, right: PAD + AXIS_SIZE };

  return (
    <div
      style={{
        width,
        height,
        background: t.pageBg,
        fontFamily: "Inter, system-ui, sans-serif",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 6,
          paddingTop: 6,
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
      </div>

      <BarChart
        width={side + margin.left + margin.right + AXIS_SIZE}
        height={side + margin.top + margin.bottom + AXIS_SIZE}
        margin={margin}
        skipAnimation
        hideLegend
        series={series}
        barLabel={undefined}
        xAxis={[
          {
            scaleType: "band",
            data: files,
            categoryGapRatio: 0,
            barGapRatio: 0,
            height: AXIS_SIZE,
            disableLine: true,
            disableTicks: true,
            tickLabelStyle: tickTextStyle,
          },
        ]}
        yAxis={[
          {
            min: 0,
            max: ranks.length,
            width: AXIS_SIZE,
            disableLine: true,
            disableTicks: true,
            // a tick at the middle of every row, labelled with that row's rank
            tickInterval: ranks.map((r) => r - 0.5),
            valueFormatter: (v: number) => String(Math.round(v + 0.5)),
            tickLabelStyle: tickTextStyle,
          },
        ]}
        sx={{
          "& .MuiBarChart-element": { stroke: t.pageBg, strokeWidth: 1.5 },
        }}
      >
        <Frame />
      </BarChart>
    </div>
  );
}
