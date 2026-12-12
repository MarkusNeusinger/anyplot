// anyplot.ai
// arc-basic: Basic Arc Diagram
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { LineChart } from "@mui/x-charts/LineChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const NODE_SIZE = 9;
const STEPS_PER_UNIT = 20;
const Y_DOMAIN_MAX = 1.05;
const MIN_ARC_HEIGHT = 0.12;
const MAX_ARC_SPAN = 0.88;
const STROKE_MIN_PX = 2.6;
const STROKE_MAX_PX = 3.8;
const STROKE_ALPHA_MIN = 0.85;
const STROKE_ALPHA_MAX = 0.9;
const SEMANTIC_COLORS: Record<string, string> = {
  Activates: t.palette[0],
  Represses: t.palette[4],
};

// Columns: set these to your data's column names
const SOURCE = "Source gene"; // role: source
const TARGET = "Target gene"; // role: target
const WEIGHT = "Interaction strength"; // role: weights
const INTERACTION_TYPE = "Regulation type"; // role: extra

// Data: replace this block with your own records, one object per row
const data = [
  { [SOURCE]: "zfx-a", [TARGET]: "zfx-b", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-b", [TARGET]: "zfx-c", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-c", [TARGET]: "zfx-d", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-d", [TARGET]: "zfx-e", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-e", [TARGET]: "zfx-f", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-f", [TARGET]: "zfx-g", [WEIGHT]: 4, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "zfx-g", [TARGET]: "zfx-h", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-h", [TARGET]: "zfx-i", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-i", [TARGET]: "zfx-j", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-j", [TARGET]: "zfx-k", [WEIGHT]: 4, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-k", [TARGET]: "zfx-l", [WEIGHT]: 1, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "zfx-l", [TARGET]: "zfx-m", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-m", [TARGET]: "zfx-n", [WEIGHT]: 2, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "zfx-n", [TARGET]: "zfx-o", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-o", [TARGET]: "zfx-p", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-p", [TARGET]: "zfx-q", [WEIGHT]: 1, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-q", [TARGET]: "zfx-r", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-c", [TARGET]: "zfx-h", [WEIGHT]: 3, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "zfx-f", [TARGET]: "zfx-o", [WEIGHT]: 4, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-h", [TARGET]: "zfx-j", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-j", [TARGET]: "zfx-r", [WEIGHT]: 1, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "zfx-a", [TARGET]: "zfx-r", [WEIGHT]: 1, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "zfx-d", [TARGET]: "zfx-k", [WEIGHT]: 2, [INTERACTION_TYPE]: "Represses" },
];

// Plot: reads only data and the constants above
const nodes = [
  ...new Set([...data.map((d) => d[SOURCE]), ...data.map((d) => d[TARGET])]),
];
const nodeIndex = Object.fromEntries(nodes.map((n, i) => [n, i]));
const maxDistance = nodes.length - 1;

const types = [...new Set(data.map((d) => d[INTERACTION_TYPE]))];
const usedColors = new Set(
  types.map((k) => SEMANTIC_COLORS[k]).filter(Boolean),
);
const unusedPalette = t.palette.filter((c) => !usedColors.has(c));
let unusedIdx = 0;
const typeColor: Record<string, string> = {};
const typeDash: Record<string, string | undefined> = {};
types.forEach((k, i) => {
  typeColor[k] = SEMANTIC_COLORS[k] ?? unusedPalette[unusedIdx++];
  typeDash[k] = i % 2 === 1 ? "6 4" : undefined;
});

const weights = data.map((d) => d[WEIGHT]);
const minWeight = Math.min(...weights);
const maxWeight = Math.max(...weights);
const weightSpan = Math.max(1e-9, maxWeight - minWeight);

// One shared x grid; each arc is a series that is a parabola over its own span
// and null elsewhere, so the line chart draws the arcs as ordinary lines.
const gridSize = maxDistance * STEPS_PER_UNIT + 1;
const grid = Array.from({ length: gridSize }, (_, k) => k / STEPS_PER_UNIT);

const arcs = data.map((row, i) => {
  const a = Math.min(nodeIndex[row[SOURCE]], nodeIndex[row[TARGET]]);
  const b = Math.max(nodeIndex[row[SOURCE]], nodeIndex[row[TARGET]]);
  const apex = MIN_ARC_HEIGHT + MAX_ARC_SPAN * ((b - a) / maxDistance);
  const strength = (row[WEIGHT] - minWeight) / weightSpan;
  return {
    id: `arc-${i}`,
    type: "line" as const,
    curve: "linear" as const,
    showMark: false,
    color: typeColor[row[INTERACTION_TYPE]],
    data: grid.map((x) =>
      x < a || x > b ? null : (4 * apex * (x - a) * (b - x)) / (b - a) ** 2,
    ),
    width: STROKE_MIN_PX + strength * (STROKE_MAX_PX - STROKE_MIN_PX),
    alpha: STROKE_ALPHA_MIN + strength * (STROKE_ALPHA_MAX - STROKE_ALPHA_MIN),
    dash: typeDash[row[INTERACTION_TYPE]],
  };
});

const nodeSeries = {
  id: "nodes",
  type: "line" as const,
  showMark: true,
  color: t.palette[0],
  data: grid.map((x) => (Number.isInteger(x) ? 0 : null)),
};

const arcStyles = Object.fromEntries(
  arcs.map((arc) => [
    `& .MuiLineChart-line[data-series="${arc.id}"]`,
    {
      strokeWidth: arc.width,
      strokeOpacity: arc.alpha,
      strokeDasharray: arc.dash,
      strokeLinecap: "round",
    },
  ]),
);

const TITLE = "arc-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `${nodes.length} nodes · ${data.length} arcs · ${WEIGHT}: ${minWeight}–${maxWeight}`;
const HEADER_H = 100;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <div
      style={{
        width,
        height,
        backgroundColor: t.pageBg,
        display: "flex",
        flexDirection: "column",
        fontFamily:
          '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif',
      }}
    >
      <div
        style={{
          height: HEADER_H,
          padding: "14px 50px 0 50px",
          display: "flex",
          flexDirection: "column",
          boxSizing: "border-box",
        }}
      >
        <div
          style={{
            fontSize: 22,
            fontWeight: 600,
            color: t.ink,
            lineHeight: 1.25,
          }}
        >
          {TITLE}
        </div>
        <div style={{ fontSize: 15, color: t.inkSoft, marginTop: 4 }}>
          {SUBTITLE}
        </div>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 22,
            marginTop: 6,
            fontSize: 14,
            color: t.inkSoft,
          }}
        >
          {types.map((kind) => (
            <span
              key={kind}
              style={{ display: "inline-flex", alignItems: "center", gap: 7 }}
            >
              <svg width="20" height="4" style={{ display: "inline-block" }}>
                <line
                  x1="0"
                  y1="2"
                  x2="20"
                  y2="2"
                  stroke={typeColor[kind]}
                  strokeWidth="3"
                  strokeDasharray={typeDash[kind]}
                />
              </svg>
              <span>{kind}</span>
            </span>
          ))}
          <span>· Arc height ∝ sequence distance · Stroke width ∝ {WEIGHT}</span>
        </div>
      </div>
      <LineChart
        width={width}
        height={height - HEADER_H}
        skipAnimation
        hideLegend
        disableAxisListener
        margin={{ top: 20, bottom: 10, left: 60, right: 50 }}
        series={[...arcs, nodeSeries]}
        xAxis={[
          {
            id: "x",
            scaleType: "linear",
            data: grid,
            min: -maxDistance * 0.04,
            max: maxDistance * 1.04,
            height: 110,
            tickInterval: grid.filter((x) => Number.isInteger(x)),
            valueFormatter: (v: number) => nodes[Math.round(v)] ?? "",
            disableLine: true,
            disableTicks: true,
            tickLabelStyle: {
              angle: -40,
              textAnchor: "end",
              fontSize: 16,
              fontWeight: 500,
              fill: t.inkSoft,
            },
          },
        ]}
        yAxis={[
          {
            id: "y",
            scaleType: "linear",
            min: 0,
            max: Y_DOMAIN_MAX,
            position: "none",
          },
        ]}
        sx={{
          ...arcStyles,
          "& .MuiLineChart-mark": {
            r: NODE_SIZE,
            fill: t.palette[0],
            stroke: t.pageBg,
            strokeWidth: 1.5,
          },
        }}
      />
    </div>
  );
}
