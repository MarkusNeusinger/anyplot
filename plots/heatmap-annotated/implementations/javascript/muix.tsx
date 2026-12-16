// anyplot.ai
// heatmap-annotated: Annotated Heatmap
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24
//# anyplot-orientation: square
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const FONT = "system-ui, -apple-system, sans-serif";
const TITLE = "heatmap-annotated · javascript · muix · anyplot.ai";
const DOMAIN_MIN = -1;
const DOMAIN_MAX = 1;
const BAR_STEPS = 64;
const COLORBAR_TICKS = [-1.0, -0.5, 0.0, 0.5, 1.0];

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
const N = xCategories.length;
const M = yCategories.length;

// Imprint diverging ramp for fields (page-colored midpoint), position 0..1 -> hex
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorOf = (v: number) => rampAt(t.divFields, (v - DOMAIN_MIN) / (DOMAIN_MAX - DOMAIN_MIN));
const textOn = (hex: string) => {
  const ch = (k: number) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  const luminance = (0.299 * ch(0) + 0.587 * ch(1) + 0.114 * ch(2)) / 255;
  return luminance > 0.55 ? "#1A1A17" : "#FAF8F1";
};

const points = data.map((row, i) => ({
  id: i,
  x: xCategories.indexOf(String(row[COL_VAR])),
  y: M - 1 - yCategories.indexOf(String(row[ROW_VAR])),
  z: Number(row[CORRELATION]),
}));

// Each point is drawn as a rounded tile with its value, sized from the grid's drawing area
function CellMarker({ dataIndex, x, y, color }: { dataIndex: number; x: number; y: number; color: string }) {
  const { width, height } = useDrawingArea();
  const cw = width / N;
  const ch = height / M;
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
        fill={textOn(color)}
        fontFamily={FONT}
      >
        {points[dataIndex].z.toFixed(2)}
      </text>
    </g>
  );
}

function ColorBar() {
  const { left, top, width, height } = useDrawingArea();
  const barX = left + width + 26;
  return (
    <g>
      <defs>
        <linearGradient id="divGrad" x1="0" y1="1" x2="0" y2="0">
          {Array.from({ length: BAR_STEPS + 1 }, (_, k) => (
            <stop
              key={k}
              offset={`${(100 * k) / BAR_STEPS}%`}
              stopColor={colorOf(DOMAIN_MIN + ((DOMAIN_MAX - DOMAIN_MIN) * k) / BAR_STEPS)}
            />
          ))}
        </linearGradient>
      </defs>
      <text x={barX + 10} y={top - 14} textAnchor="middle" fontSize={14} fontWeight="600" fill={t.inkSoft} fontFamily={FONT}>
        {CORRELATION}
      </text>
      <rect x={barX} y={top} width={20} height={height} fill="url(#divGrad)" rx={3} />
      {COLORBAR_TICKS.map((tick) => {
        const ty = top + height * (1 - (tick - DOMAIN_MIN) / (DOMAIN_MAX - DOMAIN_MIN));
        return (
          <g key={tick}>
            <line x1={barX + 20} y1={ty} x2={barX + 27} y2={ty} stroke={t.inkSoft} strokeWidth={1} />
            <text x={barX + 32} y={ty} dominantBaseline="central" fontSize={14} fill={t.inkSoft} fontFamily={FONT}>
              {tick.toFixed(1)}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const margin = { left: 20, top: 96, right: 118, bottom: 28 };
  const subtitle = `${CORRELATION} matrix (${N} × ${M})`;
  const tickStyle = { fontSize: 15, fill: t.inkSoft, fontFamily: FONT };

  return (
    <ChartsContainer
      width={W}
      height={H}
      margin={margin}
      skipAnimation
      series={[{ type: "scatter", id: "cells", data: points, markerSize: 10 }]}
      xAxis={[
        {
          id: "vars_x",
          scaleType: "linear",
          min: -0.5,
          max: N - 0.5,
          height: 54,
          tickInterval: xCategories.map((_, i) => i),
          valueFormatter: (v: number) => xCategories[v] ?? "",
          tickLabelStyle: tickStyle,
        },
      ]}
      yAxis={[
        {
          id: "vars_y",
          scaleType: "linear",
          min: -0.5,
          max: M - 0.5,
          width: 128,
          tickInterval: yCategories.map((_, i) => i),
          valueFormatter: (v: number) => yCategories[M - 1 - v] ?? "",
          tickLabelStyle: tickStyle,
        },
      ]}
      zAxis={[
        {
          id: "corr",
          data: points.map((p) => p.z),
          min: DOMAIN_MIN,
          max: DOMAIN_MAX,
          colorMap: { type: "continuous", min: DOMAIN_MIN, max: DOMAIN_MAX, color: (v: number) => rampAt(t.divFields, v) },
        },
      ]}
    >
      <text x={W / 2} y={38} textAnchor="middle" fontSize={22} fontWeight="600" fill={t.ink} fontFamily={FONT}>
        {TITLE}
      </text>
      <text x={W / 2} y={64} textAnchor="middle" fontSize={15} fill={t.inkSoft} fontFamily={FONT}>
        {subtitle}
      </text>
      <ScatterPlot slots={{ marker: CellMarker }} />
      <ColorBar />
      <ChartsXAxis axisId="vars_x" />
      <ChartsYAxis axisId="vars_y" />
    </ChartsContainer>
  );
}
