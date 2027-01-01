// anyplot.ai
// arc-basic: Basic Arc Diagram
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const NODE_SIZE = 8;
const Y_DOMAIN_MAX = 1.05;
const X_PAD_SHARE = 0.04;
const STEPS_PER_HOP = 12; // grid points between two neighbouring nodes
const STROKE_PX_PER_STRENGTH = 2;
const STROKE_ALPHA = 0.88;
const DASH = "6 4";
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
  { [SOURCE]: "hydA", [TARGET]: "nifR", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "nifR", [TARGET]: "sulP", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "sulP", [TARGET]: "thrX", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "thrX", [TARGET]: "motK", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "motK", [TARGET]: "cheZ", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "cheZ", [TARGET]: "fliQ", [WEIGHT]: 4, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "fliQ", [TARGET]: "gltR", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "gltR", [TARGET]: "pheD", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "pheD", [TARGET]: "trpV", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "trpV", [TARGET]: "argN", [WEIGHT]: 4, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "argN", [TARGET]: "leuH", [WEIGHT]: 1, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "leuH", [TARGET]: "metW", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "metW", [TARGET]: "proB", [WEIGHT]: 2, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "proB", [TARGET]: "serJ", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "serJ", [TARGET]: "ilvK", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "ilvK", [TARGET]: "cysF", [WEIGHT]: 1, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "cysF", [TARGET]: "lysT", [WEIGHT]: 2, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "sulP", [TARGET]: "gltR", [WEIGHT]: 3, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "cheZ", [TARGET]: "serJ", [WEIGHT]: 4, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "gltR", [TARGET]: "trpV", [WEIGHT]: 3, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "trpV", [TARGET]: "lysT", [WEIGHT]: 1, [INTERACTION_TYPE]: "Represses" },
  { [SOURCE]: "hydA", [TARGET]: "lysT", [WEIGHT]: 1, [INTERACTION_TYPE]: "Activates" },
  { [SOURCE]: "thrX", [TARGET]: "argN", [WEIGHT]: 2, [INTERACTION_TYPE]: "Represses" },
];

// Plot: reads only data and the constants above
const nodes = [
  ...new Set([...data.map((d) => d[SOURCE]), ...data.map((d) => d[TARGET])]),
];
const nodeIndex = Object.fromEntries(nodes.map((n, i) => [n, i]));
const maxDistance = nodes.length - 1;
const longestSpan = Math.max(
  ...data.map((d) => Math.abs(nodeIndex[d[TARGET]] - nodeIndex[d[SOURCE]])),
);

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
  typeDash[k] = i % 2 === 1 ? DASH : undefined;
});

const weights = data.map((d) => d[WEIGHT]);
const minWeight = Math.min(...weights);
const maxWeight = Math.max(...weights);
const xPad = maxDistance * X_PAD_SHARE;

// A shared fine grid along the node line; each arc is a series that is a
// parabola between its two nodes (height proportional to the node distance)
// and null elsewhere, so MUI X draws every arc as a line series.
const grid = Array.from(
  { length: maxDistance * STEPS_PER_HOP + 1 },
  (_, k) => k / STEPS_PER_HOP,
);
const arcHeight = (a: number, b: number, x: number) => {
  const lo = Math.min(a, b);
  const hi = Math.max(a, b);
  if (x < lo || x > hi) return null;
  const half = (hi - lo) / 2;
  const u = (x - (lo + hi) / 2) / half;
  return (hi - lo) / longestSpan * (1 - u * u);
};

const arcSeries = data.map((row, i) => {
  const a = nodeIndex[row[SOURCE]];
  const b = nodeIndex[row[TARGET]];
  return {
    type: "line" as const,
    id: `arc-${i}`,
    label: `${row[SOURCE]} → ${row[TARGET]}`,
    data: grid.map((x) => arcHeight(a, b, x)),
    color: typeColor[row[INTERACTION_TYPE]],
    showMark: false,
    curve: "linear" as const,
    valueFormatter: (v: number | null) =>
      v == null ? "" : `${row[INTERACTION_TYPE]} · ${WEIGHT}: ${row[WEIGHT]}`,
  };
});

const nodeSeries = {
  type: "scatter" as const,
  id: "nodes",
  label: "Gene",
  color: t.palette[0],
  markerSize: NODE_SIZE,
  data: nodes.map((name, i) => ({ x: i, y: 0, id: name })),
  valueFormatter: (v: { id?: string | number } | null) => `${v?.id ?? ""}`,
};

// Per-arc stroke width, dash and opacity through the series selector
const arcStyles = Object.fromEntries(
  data.map((row, i) => [
    `& .MuiLineChart-line[data-series="arc-${i}"]`,
    {
      strokeWidth: STROKE_PX_PER_STRENGTH * row[WEIGHT],
      strokeDasharray: typeDash[row[INTERACTION_TYPE]],
      strokeOpacity: STROKE_ALPHA,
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
      <ChartsContainer
        width={width}
        height={height - HEADER_H}
        series={[...arcSeries, nodeSeries]}
        margin={{ top: 20, bottom: 20, left: 60, right: 50 }}
        xAxis={[
          {
            id: "x",
            scaleType: "linear",
            data: grid,
            min: -xPad,
            max: maxDistance + xPad,
            height: 90,
            tickInterval: nodes.map((_, i) => i),
            valueFormatter: (v: number) => nodes[Math.round(v)] ?? "",
            disableLine: true,
            tickSize: 16,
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
          "& .MuiLineChart-line": { fill: "none" },
          "& .MuiChartsAxis-tick": { stroke: "none" },
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 1.5 },
        }}
        skipAnimation
      >
        <LinePlot />
        <ScatterPlot />
        <ChartsXAxis />
        <ChartsTooltip trigger="item" />
      </ChartsContainer>
    </div>
  );
}
