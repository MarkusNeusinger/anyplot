// anyplot.ai
// network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import * as React from "react";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const INK_MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const MAX_DRAWN = 8; // a wider layer draws half of this above and half below a vertical ellipsis
const NODE_RADIUS = 17;

// Columns: set these to your data's column names
const LAYER_ORDER = "Layer order"; // role: layer_order
const LAYER_NAME = "Layer"; // role: layer_name
const LAYER_TYPE = "Layer type"; // role: layer_type
const UNITS = "Units"; // role: units
const ACTIVATION = "Activation"; // role: activation

// Data: replace this block with your own records, one object per row
// A crop recommender: 7 soil and weather readings (N, P, K, temperature,
// humidity, pH, rainfall) in, a probability for each of 22 crops out
const data = [
  { [LAYER_ORDER]: 1, [LAYER_NAME]: "Soil & weather input", [LAYER_TYPE]: "input", [UNITS]: 7, [ACTIVATION]: null },
  { [LAYER_ORDER]: 2, [LAYER_NAME]: "Hidden 1", [LAYER_TYPE]: "hidden", [UNITS]: 128, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 3, [LAYER_NAME]: "Hidden 2", [LAYER_TYPE]: "hidden", [UNITS]: 64, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 4, [LAYER_NAME]: "Hidden 3", [LAYER_TYPE]: "hidden", [UNITS]: 32, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 5, [LAYER_NAME]: "Crop output", [LAYER_TYPE]: "output", [UNITS]: 22, [ACTIVATION]: "softmax" },
];

// Plot: reads only data and the constants above
const layers = [...data]
  .filter((d) => d[UNITS] != null)
  .sort((a, b) => a[LAYER_ORDER] - b[LAYER_ORDER]);
const half = Math.floor(MAX_DRAWN / 2);

// Each layer: the unit numbers it draws (top to bottom), their y slots, and its ellipsis slot
const columns = layers.map((d, col) => {
  const units = Math.max(0, Math.round(d[UNITS]));
  const clipped = units > MAX_DRAWN;
  const shown = clipped
    ? [...Array(half).keys()].map((k) => k + 1).concat([...Array(half).keys()].map((k) => units - half + k + 1))
    : [...Array(units).keys()].map((k) => k + 1);
  const slots = shown.length + (clipped ? 1 : 0);
  const slotY = (k: number) => (slots - 1) / 2 - k;
  const nodes = shown.map((unit, k) => ({
    x: col,
    y: slotY(clipped && k >= half ? k + 1 : k),
    id: `${d[LAYER_NAME]} · unit ${unit} of ${units}`,
  }));
  return { row: d, col, units, nodes, ellipsisY: clipped ? slotY(half) : null };
});

const maxSlots = Math.max(...columns.map((c) => c.nodes.length + (c.ellipsisY == null ? 0 : 1)));
const yTop = (maxSlots - 1) / 2 + 0.6;
const yBottom = -(maxSlots - 1) / 2 - 0.6;

const types = [...new Set(layers.map((d) => d[LAYER_TYPE]))];
const typeColor = Object.fromEntries(types.map((ty, i) => [ty, t.palette[i]]));

// Links: one line series per pair of drawn circles in neighbouring layers
const links = columns.slice(0, -1).flatMap((left, i) =>
  left.nodes.flatMap((a, ia) =>
    columns[i + 1].nodes.map((b, ib) => ({
      type: "line" as const,
      id: `link-${i}-${ia}-${ib}`,
      color: INK_MUTED,
      data: columns.map((c) => (c.col === i ? a.y : c.col === i + 1 ? b.y : null)),
      connectNulls: false,
      showMark: false,
      curve: "linear" as const,
      disableHighlight: true,
    })),
  ),
);

const nodeSeries = types.map((ty) => ({
  type: "scatter" as const,
  id: `nodes-${ty}`,
  label: `${String(ty).charAt(0).toUpperCase()}${String(ty).slice(1)} layer`,
  color: typeColor[ty],
  markerSize: NODE_RADIUS,
  data: columns.filter((c) => c.row[LAYER_TYPE] === ty).flatMap((c) => c.nodes),
  valueFormatter: (v: { id: string }) => v.id,
}));

const ellipsisSeries = {
  type: "scatter" as const,
  id: "ellipsis",
  color: t.inkSoft,
  markerSize: 3.5,
  data: columns
    .filter((c) => c.ellipsisY != null)
    .flatMap((c) => [-0.22, 0, 0.22].map((dy, k) => ({ x: c.col, y: c.ellipsisY + dy, id: `${c.row[LAYER_NAME]}-dot-${k}` }))),
};

function LayerLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  const baseY = yScale(yBottom) + 30;
  return (
    <g>
      {columns.map((c) => {
        const x = xScale(c.col);
        const activation = c.row[ACTIVATION];
        return (
          <text key={`label-${c.col}`} x={x} y={baseY} textAnchor="middle" fill={t.inkSoft} fontSize={15}>
            <tspan x={x} fontSize={17} fontWeight={600} fill={t.ink}>
              {c.row[LAYER_NAME]}
            </tspan>
            <tspan x={x} dy={24}>
              {`${c.units.toLocaleString("en-US")} units`}
            </tspan>
            {activation != null && activation !== "" ? (
              <tspan x={x} dy={21} fontStyle="italic">
                {activation}
              </tspan>
            ) : null}
          </text>
        );
      })}
    </g>
  );
}

const TITLE = "Crop Recommender · network-neural-feedforward · javascript · muix · anyplot.ai";
const TITLE_SIZE = Math.max(15, Math.round((22 * 67) / Math.max(67, TITLE.length)));
const HEADER_H = 64;
const LEGEND_H = 44;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <div style={{ width, height, display: "flex", flexDirection: "column" }}>
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          alignItems: "flex-end",
          justifyContent: "center",
          fontSize: TITLE_SIZE,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsDataProvider
        width={width}
        height={height - HEADER_H - LEGEND_H}
        margin={{ top: 20, right: 90, bottom: 110, left: 90 }}
        skipAnimation
        series={[...links, ellipsisSeries, ...nodeSeries]}
        xAxis={[
          {
            id: "x",
            scaleType: "linear",
            data: columns.map((c) => c.col),
            min: -0.35,
            max: columns.length - 0.65,
            position: "none",
          },
        ]}
        yAxis={[{ id: "y", scaleType: "linear", min: yBottom, max: yTop, position: "none" }]}
      >
        <ChartsWrapper legendPosition={{ vertical: "top", horizontal: "center" }} legendDirection="horizontal">
          <ChartsLegend sx={{ fontSize: 16, color: t.inkSoft }} />
          <ChartsSurface
            sx={{
              "& .MuiLineChart-line": { strokeWidth: 1.1, strokeOpacity: 0.42 },
              "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 2 },
            }}
          >
            <LinePlot />
            <ScatterPlot />
            <LayerLabels />
          </ChartsSurface>
          <ChartsTooltip trigger="item" />
        </ChartsWrapper>
      </ChartsDataProvider>
    </div>
  );
}
