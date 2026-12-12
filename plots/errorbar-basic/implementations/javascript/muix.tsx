// anyplot.ai
// errorbar-basic: Basic Error Bar Plot
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24

import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif";
const TITLE = "errorbar-basic · javascript · muix · anyplot.ai";
const Y_PAD_SHARE = 0.14;
const CAP_HALF_WIDTH = 0.13; // in category spacings
const MARKER_SIZE = 10;
const SERIES_COLOR = t.palette[0];

// Columns: set these to your data's column names
const CONDITION = "Growth condition"; // role: x
const ELONGATION = "Mean stem elongation (cm / week)"; // role: y
const ERROR = "Standard deviation (cm / week)"; // role: error

// Data: replace this block with your own records
const data = [
  { [CONDITION]: "Control", [ELONGATION]: 4.2, [ERROR]: 0.5 },
  { [CONDITION]: "Low Temp", [ELONGATION]: 2.8, [ERROR]: 0.7 },
  { [CONDITION]: "High Temp", [ELONGATION]: 3.1, [ERROR]: 0.6 },
  { [CONDITION]: "Low pH", [ELONGATION]: 2.4, [ERROR]: 0.8 },
  { [CONDITION]: "High pH", [ELONGATION]: 3.6, [ERROR]: 0.5 },
  { [CONDITION]: "Drought", [ELONGATION]: 1.9, [ERROR]: 0.6 },
  { [CONDITION]: "Flood", [ELONGATION]: 2.2, [ERROR]: 0.9 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => String(d[CONDITION]));
const means = data.map((d) => Number(d[ELONGATION]));
const errors = data.map((d) => Number(d[ERROR]));
const lowers = means.map((m, i) => m - errors[i]);
const uppers = means.map((m, i) => m + errors[i]);

const span = Math.max(...uppers) - Math.min(...lowers);
const yMin = Math.min(...lowers) - span * Y_PAD_SHARE;
const yMax = Math.max(...uppers) + span * Y_PAD_SHARE;
const SUBTITLE = `Error bars: ± ${ERROR} · ${categories.length} ${CONDITION}s`;

// Whiskers and caps are line series: each segment is its own pair of points,
// separated by a null so the line breaks between groups.
const segments = (xs: number[][], ys: number[][]) => ({
  x: xs.flatMap((p) => [...p, null]).slice(0, -1),
  y: ys.flatMap((p) => [...p, null]).slice(0, -1),
});
const idx = categories.map((_, i) => i);
const whisker = segments(idx.map((i) => [i, i]), idx.map((i) => [lowers[i], uppers[i]]));
const caps = segments(
  idx.flatMap((i) => [[i - CAP_HALF_WIDTH, i + CAP_HALF_WIDTH], [i - CAP_HALF_WIDTH, i + CAP_HALF_WIDTH]]),
  idx.flatMap((i) => [[lowers[i], lowers[i]], [uppers[i], uppers[i]]]),
);

const valueAxis = { min: -0.5, max: categories.length - 0.5, scaleType: "linear" as const };

export default function Chart() {
  const W = window.ANYPLOT_SIZE.width;
  const H = window.ANYPLOT_SIZE.height;
  const headerH = 84;
  const lineSx = { strokeWidth: 3, strokeLinecap: "round" };

  return (
    <div
      style={{
        width: W,
        height: H,
        backgroundColor: t.pageBg,
        display: "flex",
        flexDirection: "column",
        fontFamily: FONT,
      }}
    >
      <div
        style={{
          height: headerH,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 6,
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
      </div>

      <ChartsContainer
        width={W}
        height={H - headerH}
        skipAnimation
        series={[
          {
            type: "line",
            id: "whiskers",
            xAxisId: "x-whisker",
            data: whisker.y,
            color: SERIES_COLOR,
            showMark: false,
            connectNulls: false,
          },
          {
            type: "line",
            id: "caps",
            xAxisId: "x-caps",
            data: caps.y,
            color: SERIES_COLOR,
            showMark: false,
            connectNulls: false,
          },
          {
            type: "scatter",
            id: "means",
            xAxisId: "x-means",
            color: SERIES_COLOR,
            markerSize: MARKER_SIZE,
            data: idx.map((i) => ({ id: i, x: i, y: means[i] })),
          },
        ]}
        xAxis={[
          {
            id: "x-means",
            ...valueAxis,
            height: 60,
            label: CONDITION,
            labelStyle: { fontSize: 16, fontWeight: 600, fill: t.ink, fontFamily: FONT },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
            tickInterval: idx,
            valueFormatter: (v: number) => categories[v] ?? "",
          },
          { id: "x-whisker", ...valueAxis, data: whisker.x, position: "none" },
          { id: "x-caps", ...valueAxis, data: caps.x, position: "none" },
        ]}
        yAxis={[
          {
            id: "y",
            scaleType: "linear",
            min: yMin,
            max: yMax,
            width: 88,
            label: ELONGATION,
            labelStyle: { fontSize: 16, fontWeight: 600, fill: t.ink, fontFamily: FONT },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
          },
        ]}
        margin={{ top: 20, bottom: 20, left: 24, right: 48 }}
        sx={{
          "& .MuiLineChart-line": lineSx,
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 3 },
        }}
      >
        <ChartsGrid horizontal />
        <LinePlot />
        <ScatterPlot />
        <ChartsXAxis axisId="x-means" />
        <ChartsYAxis axisId="y" />
      </ChartsContainer>
    </div>
  );
}
