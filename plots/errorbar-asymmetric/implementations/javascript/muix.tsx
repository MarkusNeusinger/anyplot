// anyplot.ai
// errorbar-asymmetric: Asymmetric Error Bars Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif";
const TITLE = "errorbar-asymmetric · javascript · muix · anyplot.ai";
const TITLE_HEIGHT = 58;
const SUBTITLE_HEIGHT = 42;
const MARGIN = { top: 20, right: 48, bottom: 20, left: 24 };
const PLATEAU_SPREAD_SHARE = 0.85;
const Y_PAD_TOP_SHARE = 0.12;
const Y_PAD_BOTTOM_SHARE = 0.04;
const CAP_HALF_WIDTH = 16;
const MARKER_RADIUS = 10;
const POINT_COLOR = t.palette[0];

// Columns: set these to your data's column names
const DOSE = "Nitrogen dose (kg/ha)"; // role: x
const YIELD_GAIN = "Median yield increase (%)"; // role: y
const LOWER_ERROR = "10th percentile gap (%)"; // role: error_lower
const UPPER_ERROR = "90th percentile gap (%)"; // role: error_upper

// Data: replace this block with your own records
const data = [
  { [DOSE]: 0, [YIELD_GAIN]: 1, [LOWER_ERROR]: 1, [UPPER_ERROR]: 2 },
  { [DOSE]: 40, [YIELD_GAIN]: 8, [LOWER_ERROR]: 3, [UPPER_ERROR]: 5 },
  { [DOSE]: 80, [YIELD_GAIN]: 19, [LOWER_ERROR]: 4, [UPPER_ERROR]: 8 },
  { [DOSE]: 120, [YIELD_GAIN]: 29, [LOWER_ERROR]: 6, [UPPER_ERROR]: 11 },
  { [DOSE]: 160, [YIELD_GAIN]: 35, [LOWER_ERROR]: 7, [UPPER_ERROR]: 13 },
  { [DOSE]: 200, [YIELD_GAIN]: 38, [LOWER_ERROR]: 8, [UPPER_ERROR]: 11 },
  { [DOSE]: 240, [YIELD_GAIN]: 36, [LOWER_ERROR]: 10, [UPPER_ERROR]: 9 },
];

// Plot: reads only data and the constants above
const doses = data.map((r) => Number(r[DOSE]));
const doseStep = Math.min(...doses.slice(1).map((d, i) => d - doses[i]));
const xMin = Math.min(...doses) - doseStep / 2;
const xMax = Math.max(...doses) + doseStep / 2;
const centralValues = data.map((r) => Number(r[YIELD_GAIN]));
const lowerErrors = data.map((r) => Number(r[LOWER_ERROR]));
const upperErrors = data.map((r) => Number(r[UPPER_ERROR]));
const totalSpreads = lowerErrors.map((lo, i) => lo + upperErrors[i]);

const lowerBounds = centralValues.map((v, i) => v - lowerErrors[i]);
const upperBounds = centralValues.map((v, i) => v + upperErrors[i]);

const rawYMin = Math.min(...lowerBounds);
const rawYMax = Math.max(...upperBounds);
const ySpan = rawYMax - rawYMin;
const yMin = Math.min(0, rawYMin - ySpan * Y_PAD_BOTTOM_SHARE);
const yMax = rawYMax + ySpan * Y_PAD_TOP_SHARE;

const maxSpread = Math.max(...totalSpreads);
const plateauStartIndex = totalSpreads.findIndex((s) => s >= maxSpread * PLATEAU_SPREAD_SHARE);
const plateauEndIndex = totalSpreads.findLastIndex((s) => s >= maxSpread * PLATEAU_SPREAD_SHARE);
const PLATEAU_ANNOTATION = `Spread ≥ ${Math.round(PLATEAU_SPREAD_SHARE * 100)}% of maximum`;
const BOUNDS_LABEL = "10th–90th percentile range";
const medianSeries = {
  type: "scatter" as const,
  id: "median",
  label: YIELD_GAIN,
  color: POINT_COLOR,
  markerSize: MARKER_RADIUS,
  highlightScope: { highlight: "item" as const, fade: "none" as const },
  data: data.map((r, i) => ({ id: i, x: doses[i], y: centralValues[i] })),
};

// The error arms and caps: MUI X has no error-bar series, so this layer draws them
function ErrorBars() {
  const xScale = useXScale() as any;
  const yScale = useYScale() as any;

  const [yRange0, yRange1] = yScale.range();
  const plotTop = Math.min(yRange0, yRange1);
  const plotBottom = Math.max(yRange0, yRange1);

  const showPlateau = plateauStartIndex >= 0 && plateauEndIndex >= plateauStartIndex;
  const plateauX0 = showPlateau ? xScale(doses[plateauStartIndex] - doseStep / 2) : 0;
  const plateauX1 = showPlateau ? xScale(doses[plateauEndIndex] + doseStep / 2) : 0;

  return (
    <g>
      {showPlateau && (
        <g>
          <rect
            x={plateauX0}
            y={plotTop}
            width={plateauX1 - plateauX0}
            height={plotBottom - plotTop}
            fill={t.elevatedBg}
            stroke={t.grid}
            strokeDasharray="4 4"
            opacity={0.75}
          />
          <text
            x={(plateauX0 + plateauX1) / 2}
            y={plotTop + 24}
            textAnchor="middle"
            fontSize={14}
            fontStyle="italic"
            fontFamily={FONT}
            fill={t.inkSoft}
          >
            {PLATEAU_ANNOTATION}
          </text>
        </g>
      )}

      {doses.map((dose, i) => {
        const cx = xScale(dose);
        const yTop = yScale(upperBounds[i]);
        const yBottom = yScale(lowerBounds[i]);
        const capHalfWidth = CAP_HALF_WIDTH;

        return (
          <g key={dose}>
            <line
              x1={cx}
              x2={cx}
              y1={yTop}
              y2={yBottom}
              stroke={POINT_COLOR}
              strokeWidth={3}
            />
            <line
              x1={cx - capHalfWidth}
              x2={cx + capHalfWidth}
              y1={yTop}
              y2={yTop}
              stroke={POINT_COLOR}
              strokeWidth={3}
            />
            <line
              x1={cx - capHalfWidth}
              x2={cx + capHalfWidth}
              y1={yBottom}
              y2={yBottom}
              stroke={POINT_COLOR}
              strokeWidth={3}
            />
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const chartWidth = window.ANYPLOT_SIZE.width;
  const chartHeight = window.ANYPLOT_SIZE.height - TITLE_HEIGHT - SUBTITLE_HEIGHT;

  return (
    <Box
      sx={{
        width: chartWidth,
        height: window.ANYPLOT_SIZE.height,
        backgroundColor: t.pageBg,
        display: "flex",
        flexDirection: "column",
        fontFamily: FONT,
      }}
    >
      <Box
        sx={{
          height: TITLE_HEIGHT,
          display: "flex",
          alignItems: "flex-end",
          justifyContent: "center",
          pb: "4px",
          flexShrink: 0,
        }}
      >
        <Typography sx={{ color: t.ink, fontSize: 22, fontWeight: 600, fontFamily: FONT }}>
          {TITLE}
        </Typography>
      </Box>
      <Box
        sx={{
          height: SUBTITLE_HEIGHT,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: "28px",
          flexShrink: 0,
        }}
      >
        <Box sx={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <Box
            sx={{
              width: 14,
              height: 14,
              borderRadius: "50%",
              backgroundColor: POINT_COLOR,
              border: `2px solid ${t.pageBg}`,
              boxShadow: `0 0 0 1px ${POINT_COLOR}`,
            }}
          />
          <Typography sx={{ color: t.ink, fontSize: 16, fontFamily: FONT }}>
            {YIELD_GAIN}
          </Typography>
        </Box>
        <Box sx={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <svg width={16} height={22} viewBox="0 0 16 22">
            <line x1={3} x2={13} y1={2} y2={2} stroke={POINT_COLOR} strokeWidth={2.5} />
            <line x1={3} x2={13} y1={20} y2={20} stroke={POINT_COLOR} strokeWidth={2.5} />
            <line x1={8} x2={8} y1={2} y2={20} stroke={POINT_COLOR} strokeWidth={2.5} />
          </svg>
          <Typography sx={{ color: t.inkSoft, fontSize: 16, fontFamily: FONT }}>
            {BOUNDS_LABEL}
          </Typography>
        </Box>
      </Box>

      <ChartsContainer
        skipAnimation
        width={chartWidth}
        height={chartHeight}
        margin={MARGIN}
        series={[medianSeries]}
        xAxis={[
          {
            id: "dose",
            scaleType: "linear",
            min: xMin,
            max: xMax,
            tickInterval: doses,
            height: 60,
            label: DOSE,
            labelStyle: { fontSize: 16, fontWeight: 600, fill: t.ink, fontFamily: FONT },
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft, fontFamily: FONT },
            tickSize: 0,
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: yMin,
            max: yMax,
            width: 84,
            label: YIELD_GAIN,
            labelStyle: { fontSize: 16, fontWeight: 600, fill: t.ink, fontFamily: FONT },
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft, fontFamily: FONT },
            tickSize: 0,
          },
        ]}
        sx={{
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeOpacity: 0.5 },
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 3 },
        }}
      >
        <ChartsGrid horizontal />
        <ErrorBars />
        <ScatterPlot />
        <ChartsXAxis />
        <ChartsYAxis />
      </ChartsContainer>
    </Box>
  );
}
