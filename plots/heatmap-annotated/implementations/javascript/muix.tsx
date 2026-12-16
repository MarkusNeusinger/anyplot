// anyplot.ai
// heatmap-annotated: Annotated Heatmap
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24
//# anyplot-orientation: square
import { ScatterChart } from "@mui/x-charts/ScatterChart";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const FONT = "system-ui, -apple-system, sans-serif";
const TITLE = "heatmap-annotated · javascript · muix · anyplot.ai";
const DOMAIN_MIN = -1;
const DOMAIN_MAX = 1;

// Columns: set these to your data's column names
const COL_VAR = "Column variable"; // role: x
const ROW_VAR = "Row variable"; // role: y
const CORRELATION = "Pearson r"; // role: value

// Data: replace this block with your own records
const data: Record<string, string | number>[] = [
  { [ROW_VAR]: "Sleep", [COL_VAR]: "Sleep", [CORRELATION]: 1.0 },
  { [ROW_VAR]: "Sleep", [COL_VAR]: "Exercise", [CORRELATION]: 0.35 },
  { [ROW_VAR]: "Sleep", [COL_VAR]: "Screen Time", [CORRELATION]: -0.42 },
  { [ROW_VAR]: "Sleep", [COL_VAR]: "Stress", [CORRELATION]: -0.58 },
  { [ROW_VAR]: "Sleep", [COL_VAR]: "Water", [CORRELATION]: 0.22 },
  { [ROW_VAR]: "Sleep", [COL_VAR]: "Steps", [CORRELATION]: 0.31 },
  { [ROW_VAR]: "Sleep", [COL_VAR]: "Mood", [CORRELATION]: 0.61 },

  { [ROW_VAR]: "Exercise", [COL_VAR]: "Sleep", [CORRELATION]: 0.35 },
  { [ROW_VAR]: "Exercise", [COL_VAR]: "Exercise", [CORRELATION]: 1.0 },
  { [ROW_VAR]: "Exercise", [COL_VAR]: "Screen Time", [CORRELATION]: -0.28 },
  { [ROW_VAR]: "Exercise", [COL_VAR]: "Stress", [CORRELATION]: -0.33 },
  { [ROW_VAR]: "Exercise", [COL_VAR]: "Water", [CORRELATION]: 0.45 },
  { [ROW_VAR]: "Exercise", [COL_VAR]: "Steps", [CORRELATION]: 0.82 },
  { [ROW_VAR]: "Exercise", [COL_VAR]: "Mood", [CORRELATION]: 0.57 },

  { [ROW_VAR]: "Screen Time", [COL_VAR]: "Sleep", [CORRELATION]: -0.42 },
  { [ROW_VAR]: "Screen Time", [COL_VAR]: "Exercise", [CORRELATION]: -0.28 },
  { [ROW_VAR]: "Screen Time", [COL_VAR]: "Screen Time", [CORRELATION]: 1.0 },
  { [ROW_VAR]: "Screen Time", [COL_VAR]: "Stress", [CORRELATION]: 0.49 },
  { [ROW_VAR]: "Screen Time", [COL_VAR]: "Water", [CORRELATION]: -0.18 },
  { [ROW_VAR]: "Screen Time", [COL_VAR]: "Steps", [CORRELATION]: -0.39 },
  { [ROW_VAR]: "Screen Time", [COL_VAR]: "Mood", [CORRELATION]: -0.44 },

  { [ROW_VAR]: "Stress", [COL_VAR]: "Sleep", [CORRELATION]: -0.58 },
  { [ROW_VAR]: "Stress", [COL_VAR]: "Exercise", [CORRELATION]: -0.33 },
  { [ROW_VAR]: "Stress", [COL_VAR]: "Screen Time", [CORRELATION]: 0.49 },
  { [ROW_VAR]: "Stress", [COL_VAR]: "Stress", [CORRELATION]: 1.0 },
  { [ROW_VAR]: "Stress", [COL_VAR]: "Water", [CORRELATION]: -0.15 },
  { [ROW_VAR]: "Stress", [COL_VAR]: "Steps", [CORRELATION]: -0.36 },
  { [ROW_VAR]: "Stress", [COL_VAR]: "Mood", [CORRELATION]: -0.71 },

  { [ROW_VAR]: "Water", [COL_VAR]: "Sleep", [CORRELATION]: 0.22 },
  { [ROW_VAR]: "Water", [COL_VAR]: "Exercise", [CORRELATION]: 0.45 },
  { [ROW_VAR]: "Water", [COL_VAR]: "Screen Time", [CORRELATION]: -0.18 },
  { [ROW_VAR]: "Water", [COL_VAR]: "Stress", [CORRELATION]: -0.15 },
  { [ROW_VAR]: "Water", [COL_VAR]: "Water", [CORRELATION]: 1.0 },
  { [ROW_VAR]: "Water", [COL_VAR]: "Steps", [CORRELATION]: 0.28 },
  { [ROW_VAR]: "Water", [COL_VAR]: "Mood", [CORRELATION]: 0.19 },

  { [ROW_VAR]: "Steps", [COL_VAR]: "Sleep", [CORRELATION]: 0.31 },
  { [ROW_VAR]: "Steps", [COL_VAR]: "Exercise", [CORRELATION]: 0.82 },
  { [ROW_VAR]: "Steps", [COL_VAR]: "Screen Time", [CORRELATION]: -0.39 },
  { [ROW_VAR]: "Steps", [COL_VAR]: "Stress", [CORRELATION]: -0.36 },
  { [ROW_VAR]: "Steps", [COL_VAR]: "Water", [CORRELATION]: 0.28 },
  { [ROW_VAR]: "Steps", [COL_VAR]: "Steps", [CORRELATION]: 1.0 },
  { [ROW_VAR]: "Steps", [COL_VAR]: "Mood", [CORRELATION]: 0.52 },

  { [ROW_VAR]: "Mood", [COL_VAR]: "Sleep", [CORRELATION]: 0.61 },
  { [ROW_VAR]: "Mood", [COL_VAR]: "Exercise", [CORRELATION]: 0.57 },
  { [ROW_VAR]: "Mood", [COL_VAR]: "Screen Time", [CORRELATION]: -0.44 },
  { [ROW_VAR]: "Mood", [COL_VAR]: "Stress", [CORRELATION]: -0.71 },
  { [ROW_VAR]: "Mood", [COL_VAR]: "Water", [CORRELATION]: 0.19 },
  { [ROW_VAR]: "Mood", [COL_VAR]: "Steps", [CORRELATION]: 0.52 },
  { [ROW_VAR]: "Mood", [COL_VAR]: "Mood", [CORRELATION]: 1.0 },
];

// Plot: reads only data and the constants above
const xCategories = Array.from(new Set(data.map((r) => String(r[COL_VAR]))));
const yCategories = Array.from(new Set(data.map((r) => String(r[ROW_VAR]))));

// Imprint diverging ramp (fields stops): value share 0..1 of the -1..1 domain
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const points = data.map((row, id) => ({
  id,
  x: xCategories.indexOf(String(row[COL_VAR])),
  y: yCategories.indexOf(String(row[ROW_VAR])),
  z: Number(row[CORRELATION]),
}));

// One rounded rectangle per cell, sized from the drawing area; text switches by the cell's luminance
function CellMarker({ x, y, color, dataIndex }: { x: number; y: number; color: string; dataIndex: number }) {
  const { width, height } = useDrawingArea();
  const cw = width / xCategories.length;
  const ch = height / yCategories.length;
  const n = parseInt(color.slice(1), 16);
  const luminance = (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
  return (
    <g>
      <rect x={x - cw / 2 + 2} y={y - ch / 2 + 2} width={cw - 4} height={ch - 4} rx={4} fill={color} />
      <text
        x={x}
        y={y}
        textAnchor="middle"
        dominantBaseline="central"
        fontSize={20}
        fontWeight="600"
        fill={luminance > 0.55 ? "#1A1A17" : "#FAF8F1"}
        fontFamily={FONT}
      >
        {points[dataIndex].z.toFixed(2)}
      </text>
    </g>
  );
}

export default function Chart() {
  const margin = { left: 20, top: 96, right: 118, bottom: 28 };
  const subtitle = `${CORRELATION} matrix (${xCategories.length} × ${yCategories.length})`;
  const tick = { fontSize: 15, fill: t.inkSoft, fontFamily: FONT };

  return (
    <ScatterChart
      width={W}
      height={H}
      margin={margin}
      skipAnimation
      hideLegend={false}
      series={[{ id: "cells", data: points, markerSize: 1 }]}
      xAxis={[
        {
          id: "vars_x",
          min: -0.5,
          max: xCategories.length - 0.5,
          height: 54,
          tickInterval: xCategories.map((_, i) => i),
          valueFormatter: (v: number) => xCategories[v] ?? "",
          tickLabelStyle: tick,
          disableLine: true,
          disableTicks: true,
        },
      ]}
      yAxis={[
        {
          id: "vars_y",
          min: -0.5,
          max: yCategories.length - 0.5,
          reverse: true,
          width: 128,
          tickInterval: yCategories.map((_, i) => i),
          valueFormatter: (v: number) => yCategories[v] ?? "",
          tickLabelStyle: tick,
          disableLine: true,
          disableTicks: true,
        },
      ]}
      zAxis={[
        {
          id: "r",
          min: DOMAIN_MIN,
          max: DOMAIN_MAX,
          colorMap: {
            type: "continuous",
            min: DOMAIN_MIN,
            max: DOMAIN_MAX,
            color: (v: number) => rampAt(t.divFields, v),
          },
        },
      ]}
      slots={{ marker: CellMarker, legend: ContinuousColorLegend }}
      slotProps={{
        legend: {
          axisDirection: "z",
          direction: "vertical",
          thickness: 20,
          minLabel: "-1.0",
          maxLabel: "1.0",
          labelPosition: "end",
          sx: {
            position: "fixed",
            left: W - 96,
            top: 96,
            height: H - 96 - 28 - 54,
            margin: 0,
            fontSize: 14,
            color: t.inkSoft,
          },
        },
      }}
    >
      <text x={W / 2} y={38} textAnchor="middle" fontSize={22} fontWeight="600" fill={t.ink} fontFamily={FONT}>
        {TITLE}
      </text>
      <text x={W / 2} y={64} textAnchor="middle" fontSize={15} fill={t.inkSoft} fontFamily={FONT}>
        {subtitle}
      </text>
      <text x={W - 96} y={84} fontSize={14} fontWeight="600" fill={t.inkSoft} fontFamily={FONT}>
        {CORRELATION}
      </text>
    </ScatterChart>
  );
}
