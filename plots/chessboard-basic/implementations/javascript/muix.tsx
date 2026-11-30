// anyplot.ai
// chessboard-basic: Chess Board Grid Visualization
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24
//# anyplot-orientation: square
import { BarChart } from "@mui/x-charts/BarChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const HEADER_H = 96;
const AXIS_SIZE = 48;
const PAD = 20;
const SQUARE_COLOR = { light: t.amber, dark: t.palette[3] }; // light and dark wood

// Data: board size, files are labelled a, b, c, … and ranks 1, 2, 3, …
const N_FILES = 8;
const N_RANKS = 8;

// Plot: reads only the parameters and the constants above
const files = Array.from({ length: N_FILES }, (_, i) => String.fromCharCode(97 + i));
const ranks = Array.from({ length: N_RANKS }, (_, i) => i + 1);

// Each rank is one light and one dark stacked series of unit-high bars, so a column
// stacks its squares bottom to top. a1 is dark: a square is light when file index + rank is even.
const isLight = (fIdx: number, rank: number) => (fIdx + rank) % 2 === 0;
const series = ranks.flatMap((rank) =>
  (["dark", "light"] as const).map((tone) => ({
    id: `${tone}-${rank}`,
    stack: "board",
    color: SQUARE_COLOR[tone],
    data: files.map((_, fIdx) => (isLight(fIdx, rank) === (tone === "light") ? 1 : null)),
  })),
);

const TITLE = "chessboard-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `${N_FILES * N_RANKS} squares (${N_FILES}×${N_RANKS}) · Algebraic notation (${files[0]}–${files[N_FILES - 1]}, 1–${N_RANKS})`;

const tickLabelStyle = { fontSize: 16, fontWeight: 600, fill: t.inkSoft };
const frame = { disableTicks: true, tickLabelStyle: { display: "none" } };

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const side = Math.min(width, height - HEADER_H);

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
        width={side}
        height={side}
        margin={{ top: PAD, right: PAD, bottom: PAD, left: PAD }}
        skipAnimation
        hideLegend
        series={series}
        xAxis={[
          {
            id: "file",
            scaleType: "band",
            data: files,
            categoryGapRatio: 0,
            height: AXIS_SIZE,
            disableTicks: true,
            tickLabelStyle,
          },
          { id: "top", scaleType: "band", data: files, position: "top", categoryGapRatio: 0, height: 0, ...frame },
        ]}
        yAxis={[
          {
            id: "rank",
            min: 0,
            max: N_RANKS,
            width: AXIS_SIZE,
            disableLine: true,
            disableTicks: true,
            // one label per row, centered on the row between two gridlines
            tickInterval: ranks.map((r) => r - 0.5),
            valueFormatter: (v: number) => String(v + 0.5),
            tickLabelStyle,
          },
          { id: "right", min: 0, max: N_RANKS, position: "right", width: AXIS_SIZE, ...frame },
        ]}
        sx={{
          "& .MuiBarChart-element": { stroke: t.pageBg, strokeWidth: 1.5 },
          "& .MuiChartsAxis-line": { stroke: t.ink, strokeWidth: 3 },
        }}
      />
    </div>
  );
}
