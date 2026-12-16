// anyplot.ai
// diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24
//# anyplot-orientation: square

import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif";

// Constants
const LOWESS_GRID_COUNT = 36;
const LOWESS_SPAN = 0.5;
const TOP_INFLUENTIAL_COUNT = 3;
const COOK_LEVELS = [0.5, 1.0];
const COOK_GRID_COUNT = 80;
const AXIS_PAD_RATIO = 0.08;
const MARKER_SIZE = 6.5;

const acklamA = [-3.969683028665376e1, 2.209460984245205e2, -2.759285104469687e2, 1.38357751867269e2, -3.066479806614716e1, 2.506628277459239];
const acklamB = [-5.447609879822406e1, 1.615858368580409e2, -1.556989798598866e2, 6.680131188771972e1, -1.328068155288572e1];
const acklamC = [-7.784894002430293e-3, -3.223964580411365e-1, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
const acklamD = [7.784695709041462e-3, 3.224671290700398e-1, 2.445134137142996, 3.754408661907416];

// Columns: set these to your data's column names
const OBS_ID = "Observation"; // role: extra
const FITTED = "Fitted values"; // role: fitted
const RESIDUALS = "Residuals"; // role: residuals
const STD_RESIDUALS = "Standardized residuals"; // role: std_residuals
const LEVERAGE = "Leverage"; // role: leverage
const COOKS_D = "Cook's distance"; // role: cooks_d

// Data: replace this block with your own records
const data = (() => {
  const sampleSize = 56;
  const modelParams = 2;
  let seed = 20260905;
  const doses: number[] = [];
  for (let i = 0; i < sampleSize; i++) {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    const u = seed / 0x7fffffff;
    doses.push(4 + 92 * (i / (sampleSize - 1)) + (u - 0.5) * 3);
  }
  doses.sort((a, b) => a - b);

  const responses = doses.map((d) => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    const u1 = Math.max(seed / 0x7fffffff, 1e-9);
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    const u2 = seed / 0x7fffffff;
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    const trend = 18 + 2.9 * d - 0.012 * d * d;
    const noiseScale = 2.5 + 0.11 * d;
    return trend + z * noiseScale;
  });

  responses[10] += 34;
  doses[sampleSize - 2] = 118;
  responses[sampleSize - 2] -= 46;

  const doseMean = doses.reduce((a, b) => a + b, 0) / sampleSize;
  const responseMean = responses.reduce((a, b) => a + b, 0) / sampleSize;
  const sxx = doses.reduce((acc, d) => acc + (d - doseMean) ** 2, 0);
  const sxy = doses.reduce((acc, d, i) => acc + (d - doseMean) * (responses[i] - responseMean), 0);
  const olsSlope = sxy / sxx;
  const olsIntercept = responseMean - olsSlope * doseMean;

  const rawFitted = doses.map((d) => olsIntercept + olsSlope * d);
  const rawResiduals = responses.map((y, i) => y - rawFitted[i]);
  const rss = rawResiduals.reduce((acc, r) => acc + r * r, 0);
  const sigmaHat = Math.sqrt(rss / (sampleSize - modelParams));

  return doses.map((d, i) => {
    const h = 1 / sampleSize + (d - doseMean) ** 2 / sxx;
    const stdRes = rawResiduals[i] / (sigmaHat * Math.sqrt(1 - h));
    const cooks = (stdRes * stdRes * h) / (modelParams * (1 - h));
    return {
      [OBS_ID]: i + 1,
      [FITTED]: Number(rawFitted[i].toFixed(4)),
      [RESIDUALS]: Number(rawResiduals[i].toFixed(4)),
      [STD_RESIDUALS]: Number(stdRes.toFixed(4)),
      [LEVERAGE]: Number(h.toFixed(5)),
      [COOKS_D]: Number(cooks.toFixed(5)),
    };
  });
})();

// Plot: reads only data and the constants above
const n = data.length;
const fitted = data.map((r) => Number(r[FITTED]));
const residuals = data.map((r) => Number(r[RESIDUALS]));
const stdResiduals = data.map((r) => Number(r[STD_RESIDUALS]));
const leverage = data.map((r) => Number(r[LEVERAGE]));
const cooksD = data.map((r) => Number(r[COOKS_D]));
const scaleLocation = stdResiduals.map((r) => Math.sqrt(Math.abs(r)));
const p = Math.round(leverage.reduce((a, b) => a + b, 0));

const influentialIndices = cooksD
  .map((cooks, idx) => ({ idx, cooks }))
  .sort((a, b) => b.cooks - a.cooks)
  .slice(0, TOP_INFLUENTIAL_COUNT)
  .map((item) => item.idx);

const qqRanked = stdResiduals.map((v, i) => ({ v, origIdx: i })).sort((a, b) => a.v - b.v);
const theoreticalQuantiles = new Array<number>(n);
const qqTheoretical = new Array<number>(n);

qqRanked.forEach(({ origIdx }, rank) => {
  const pr = (rank + 0.5) / n;
  const low = 0.02425;
  let z = 0;
  if (pr < low) {
    const q = Math.sqrt(-2 * Math.log(pr));
    z =
      (((((acklamC[0] * q + acklamC[1]) * q + acklamC[2]) * q + acklamC[3]) * q + acklamC[4]) * q + acklamC[5]) /
      ((((acklamD[0] * q + acklamD[1]) * q + acklamD[2]) * q + acklamD[3]) * q + 1);
  } else if (pr > 1 - low) {
    const q = Math.sqrt(-2 * Math.log(1 - pr));
    z =
      -(((((acklamC[0] * q + acklamC[1]) * q + acklamC[2]) * q + acklamC[3]) * q + acklamC[4]) * q + acklamC[5]) /
      ((((acklamD[0] * q + acklamD[1]) * q + acklamD[2]) * q + acklamD[3]) * q + 1);
  } else {
    const q = pr - 0.5;
    const r = q * q;
    z =
      ((((((acklamA[0] * r + acklamA[1]) * r + acklamA[2]) * r + acklamA[3]) * r + acklamA[4]) * r + acklamA[5]) * q) /
      (((((acklamB[0] * r + acklamB[1]) * r + acklamB[2]) * r + acklamB[3]) * r + acklamB[4]) * r + 1);
  }
  theoreticalQuantiles[rank] = z;
  qqTheoretical[origIdx] = z;
});

const fittedMin = Math.min(...fitted);
const fittedMax = Math.max(...fitted);
const fittedSpan = fittedMax - fittedMin;
const fittedAxisMin = fittedMin - fittedSpan * AXIS_PAD_RATIO;
const fittedAxisMax = fittedMax + fittedSpan * AXIS_PAD_RATIO;

const fittedGrid = Array.from(
  { length: LOWESS_GRID_COUNT },
  (_, i) => fittedMin + (fittedSpan * i) / (LOWESS_GRID_COUNT - 1),
);

const lowessK = Math.max(3, Math.round(LOWESS_SPAN * n));
const residLowess: number[] = [];
const scaleLocLowess: number[] = [];

for (const x0 of fittedGrid) {
  const dists = fitted.map((xi) => Math.abs(xi - x0));
  const bandwidth = [...dists].sort((a, b) => a - b)[Math.min(lowessK - 1, n - 1)];
  let sw = 0;
  let swx = 0;
  let swxx = 0;
  let swyRes = 0;
  let swxyRes = 0;
  let swySL = 0;
  let swxySL = 0;
  for (let i = 0; i < n; i++) {
    const u = dists[i] / bandwidth;
    if (u >= 1) continue;
    const w = (1 - u ** 3) ** 3;
    sw += w;
    swx += w * fitted[i];
    swxx += w * fitted[i] * fitted[i];
    swyRes += w * residuals[i];
    swxyRes += w * fitted[i] * residuals[i];
    swySL += w * scaleLocation[i];
    swxySL += w * fitted[i] * scaleLocation[i];
  }
  const denom = sw * swxx - swx * swx;
  const b1Res = (sw * swxyRes - swx * swyRes) / denom;
  const b0Res = (swyRes - b1Res * swx) / sw;
  residLowess.push(b0Res + b1Res * x0);

  const b1SL = (sw * swxySL - swx * swySL) / denom;
  const b0SL = (swySL - b1SL * swx) / sw;
  scaleLocLowess.push(b0SL + b1SL * x0);
}

const residMin = Math.min(...residuals, ...residLowess);
const residMax = Math.max(...residuals, ...residLowess);
const residSpan = residMax - residMin;
const residAxisMin = residMin - residSpan * AXIS_PAD_RATIO;
const residAxisMax = residMax + residSpan * AXIS_PAD_RATIO;

const qqDataMin = Math.min(...theoreticalQuantiles);
const qqDataMax = Math.max(...theoreticalQuantiles);
const qqXSpan = qqDataMax - qqDataMin;
const qqXMin = qqDataMin - qqXSpan * AXIS_PAD_RATIO;
const qqXMax = qqDataMax + qqXSpan * AXIS_PAD_RATIO;

const stdResMin = Math.min(...stdResiduals);
const stdResMax = Math.max(...stdResiduals);
const stdResSpan = stdResMax - stdResMin;
const stdResAxisMin = stdResMin - stdResSpan * AXIS_PAD_RATIO;
const stdResAxisMax = stdResMax + stdResSpan * AXIS_PAD_RATIO;
const p4SymLim = Math.max(Math.abs(stdResAxisMin), Math.abs(stdResAxisMax));

const slMin = Math.min(...scaleLocation, ...scaleLocLowess);
const slMax = Math.max(...scaleLocation, ...scaleLocLowess);
const slSpan = slMax - slMin;
const slAxisMin = Math.max(0, slMin - slSpan * AXIS_PAD_RATIO);
const slAxisMax = slMax + slSpan * AXIS_PAD_RATIO;

const levMin = Math.min(...leverage);
const levMax = Math.max(...leverage);
const levSpan = levMax - levMin;
const levAxisMin = Math.max(0, levMin - levSpan * AXIS_PAD_RATIO);
const levAxisMax = levMax + levSpan * (AXIS_PAD_RATIO * 1.6);

const cookHStart = Math.max(levAxisMin, levSpan * 0.02);
const cookGrid = Array.from(
  { length: COOK_GRID_COUNT },
  (_, i) => cookHStart + ((levAxisMax - cookHStart) * i) / (COOK_GRID_COUNT - 1),
);

const POINT_COLOR = t.palette[0];
const SMOOTH_COLOR = t.palette[1];
const CONTOUR_COLOR = t.inkSoft;
const REF_LINE_STYLE = { stroke: t.inkSoft, strokeWidth: 1.5, strokeDasharray: "6 5", opacity: 0.75 };
const AXIS_LABEL_STYLE = { fill: t.ink, fontSize: 15, fontWeight: 600, fontFamily: FONT };
const TICK_LABEL_STYLE = { fill: t.inkSoft, fontSize: 14, fontFamily: FONT };
const CHART_MARGIN = { top: 14, right: 26, bottom: 4, left: 74 };

const LABEL_FONT_SIZE = 14;
const LABEL_CHAR_W = 8.6;
const LABEL_STYLE = { fontSize: LABEL_FONT_SIZE, fontWeight: 600, fontFamily: FONT };

type Anchor = "start" | "middle" | "end";

// Candidate label positions around a marker (dx, dy = baseline offset), in order of preference
const LABEL_CANDIDATES: { dx: number; dy: number; anchor: Anchor }[] = [
  { dx: 9, dy: -6, anchor: "start" },
  { dx: -9, dy: -6, anchor: "end" },
  { dx: 9, dy: 16, anchor: "start" },
  { dx: -9, dy: 16, anchor: "end" },
  { dx: 11, dy: 5, anchor: "start" },
  { dx: -11, dy: 5, anchor: "end" },
  { dx: 0, dy: -11, anchor: "middle" },
  { dx: 0, dy: 22, anchor: "middle" },
];

interface Box {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

function labelBox(tx: number, ty: number, text: string, anchor: Anchor): Box {
  const w = text.length * LABEL_CHAR_W;
  const x0 = anchor === "start" ? tx : anchor === "end" ? tx - w : tx - w / 2;
  return { x0, y0: ty - LABEL_FONT_SIZE * 0.78, x1: x0 + w, y1: ty + LABEL_FONT_SIZE * 0.2 };
}

function boxCircleGap(b: Box, cx: number, cy: number) {
  const nx = Math.max(b.x0, Math.min(cx, b.x1));
  const ny = Math.max(b.y0, Math.min(cy, b.y1));
  return Math.hypot(cx - nx, cy - ny);
}

interface PanelOverlayProps {
  xs: number[];
  ys: number[];
  qqLine?: boolean;
  cookContours?: boolean;
  clipId: string;
}

function PanelOverlay({ xs, ys, qqLine, cookContours, clipId }: PanelOverlayProps) {
  const xScale = useXScale() as (v: number) => number;
  const yScale = useYScale() as (v: number) => number;
  const { left, top, width, height } = useDrawingArea();

  const markers = xs.map((x, i) => ({ px: xScale(x), py: yScale(ys[i]) }));
  const labelled = influentialIndices.map((i) => ({ i, ...markers[i], text: String(data[i][OBS_ID]) }));
  const markerClearance = MARKER_SIZE + 2;

  // Pick, per label, the candidate that stays clear of other markers and placed labels
  // and keeps the label nearer to its own marker than to any other labelled one
  const placed: (Box & { tx: number; ty: number; anchor: Anchor; text: string })[] = [];
  labelled.forEach(({ i, px, py, text }) => {
    let best = { score: Infinity, tx: px, ty: py, anchor: "start" as Anchor, box: labelBox(px, py, text, "start") };
    LABEL_CANDIDATES.forEach(({ dx, dy, anchor }, order) => {
      const tx = px + dx;
      const ty = py + dy;
      const box = labelBox(tx, ty, text, anchor);
      const cx = (box.x0 + box.x1) / 2;
      const cy = (box.y0 + box.y1) / 2;
      let score = order * 0.5;
      if (box.x0 < left || box.x1 > left + width || box.y0 < top || box.y1 > top + height) score += 200;
      markers.forEach((m, j) => {
        if (j !== i && boxCircleGap(box, m.px, m.py) < markerClearance) score += 8;
      });
      labelled.forEach((o) => {
        if (o.i === i) return;
        if (boxCircleGap(box, o.px, o.py) < markerClearance) score += 100;
        if (Math.hypot(cx - o.px, cy - o.py) < 1.5 * Math.hypot(cx - px, cy - py)) score += 60;
      });
      placed.forEach((b) => {
        if (box.x0 < b.x1 && box.x1 > b.x0 && box.y0 < b.y1 && box.y1 > b.y0) score += 150;
      });
      if (score < best.score) best = { score, tx, ty, anchor, box };
    });
    placed.push({ ...best.box, tx: best.tx, ty: best.ty, anchor: best.anchor, text });
  });

  return (
    <g>
      <defs>
        <clipPath id={clipId}>
          <rect x={left} y={top} width={width} height={height} />
        </clipPath>
      </defs>

      {qqLine && (
        <g clipPath={`url(#${clipId})`}>
          <line
            x1={xScale(qqXMin)}
            y1={yScale(qqXMin)}
            x2={xScale(qqXMax)}
            y2={yScale(qqXMax)}
            stroke={t.inkSoft}
            strokeWidth={1.6}
            strokeDasharray="6 5"
            opacity={0.8}
          />
        </g>
      )}

      {cookContours && (
        <g clipPath={`url(#${clipId})`}>
          {COOK_LEVELS.flatMap((level) =>
            [1, -1].map((sign) => {
              const cookAt = (h: number) => sign * Math.sqrt((level * p * (1 - h)) / h);
              const path = cookGrid
                .map((h) => [xScale(h), yScale(cookAt(h))])
                .filter(([px, py]) => Number.isFinite(px) && Number.isFinite(py))
                .map(([px, py], idx) => `${idx === 0 ? "M" : "L"}${px.toFixed(1)},${py.toFixed(1)}`)
                .join(" ");
              const labelH = levAxisMax - levSpan * 0.04;
              const ly = yScale(cookAt(labelH)) + (sign > 0 ? -6 : 15);
              return (
                <g key={`${level}-${sign}`}>
                  <path d={path} fill="none" stroke={CONTOUR_COLOR} strokeWidth={1.7} strokeDasharray="5 4" />
                  {ly > top + 14 && ly < top + height - 6 && (
                    <text
                      x={xScale(labelH) - 6}
                      y={ly}
                      textAnchor="end"
                      fill={t.ink}
                      stroke={t.pageBg}
                      strokeWidth={3.5}
                      paintOrder="stroke"
                      style={LABEL_STYLE}
                    >
                      {level.toFixed(1)}
                    </text>
                  )}
                </g>
              );
            }),
          )}
        </g>
      )}

      {placed.map(({ tx, ty, anchor, text }) => (
        <text
          key={text}
          x={tx}
          y={ty}
          textAnchor={anchor}
          fill={t.ink}
          stroke={t.pageBg}
          strokeWidth={3.5}
          paintOrder="stroke"
          style={LABEL_STYLE}
        >
          {text}
        </text>
      ))}
    </g>
  );
}

const panels = [
  {
    key: "p1",
    title: `1. ${RESIDUALS} vs ${FITTED}`,
    x: { min: fittedAxisMin, max: fittedAxisMax, label: FITTED, data: fittedGrid },
    y: { min: residAxisMin, max: residAxisMax, label: RESIDUALS },
    xs: fitted,
    ys: residuals,
    smooth: residLowess,
    zeroLine: true,
  },
  {
    key: "p2",
    title: "2. Normal Q-Q",
    x: { min: qqXMin, max: qqXMax, label: "Theoretical quantiles" },
    y: { min: stdResAxisMin, max: stdResAxisMax, label: STD_RESIDUALS },
    xs: qqTheoretical,
    ys: stdResiduals,
    qqLine: true,
  },
  {
    key: "p3",
    title: "3. Scale-Location",
    x: { min: fittedAxisMin, max: fittedAxisMax, label: FITTED, data: fittedGrid },
    y: { min: slAxisMin, max: slAxisMax, label: `√|${STD_RESIDUALS}|` },
    xs: fitted,
    ys: scaleLocation,
    smooth: scaleLocLowess,
  },
  {
    key: "p4",
    title: `4. ${RESIDUALS} vs ${LEVERAGE}`,
    x: { min: levAxisMin, max: levAxisMax, label: LEVERAGE },
    y: { min: -p4SymLim, max: p4SymLim, label: STD_RESIDUALS },
    xs: leverage,
    ys: stdResiduals,
    zeroLine: true,
    cookContours: true,
  },
];

export default function Chart() {
  const W = window.ANYPLOT_SIZE.width;
  const H = window.ANYPLOT_SIZE.height;
  const padX = 20;
  const padBottom = 14;
  const headerH = 74;
  const subTitleH = 30;
  const gap = 16;
  const rowH = Math.floor((H - headerH - padBottom - gap) / 2);
  const colW = Math.floor((W - padX * 2 - gap) / 2);
  const chartH = rowH - subTitleH;
  const chartW = colW;

  return (
    <div
      style={{
        width: W,
        height: H,
        backgroundColor: t.pageBg,
        display: "flex",
        flexDirection: "column",
        padding: `0 ${padX}px ${padBottom}px ${padX}px`,
        boxSizing: "border-box",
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
          gap: 4,
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 700, color: t.ink }}>
          diagnostic-regression-panel · javascript · muix · anyplot.ai
        </div>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 20,
            fontSize: 14,
            color: t.inkSoft,
          }}
        >
          <span>OLS diagnostics (n = {n}, p = {p})</span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <span
              style={{
                width: 10,
                height: 10,
                borderRadius: "50%",
                backgroundColor: POINT_COLOR,
                display: "inline-block",
              }}
            />
            {`${OBS_ID}s (top ${TOP_INFLUENTIAL_COUNT} by ${COOKS_D} labeled)`}
          </span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <span
              style={{
                width: 18,
                height: 2.5,
                backgroundColor: SMOOTH_COLOR,
                display: "inline-block",
              }}
            />
            LOWESS smoother
          </span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <span
              style={{
                width: 18,
                borderTop: `2px dashed ${CONTOUR_COLOR}`,
                display: "inline-block",
              }}
            />
            {`${COOKS_D} (${COOK_LEVELS.map((l) => l.toFixed(1)).join(", ")})`}
          </span>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: `${colW}px ${colW}px`,
          gridTemplateRows: `${rowH}px ${rowH}px`,
          columnGap: gap,
          rowGap: gap,
        }}
      >
        {panels.map((panel) => (
          <div key={panel.key} style={{ width: chartW, height: rowH }}>
            <div style={{ height: subTitleH, display: "flex", alignItems: "flex-end", paddingBottom: 4, paddingLeft: 74 }}>
              <span style={{ fontSize: 16, fontWeight: 600, color: t.ink }}>{panel.title}</span>
            </div>
            <ChartsContainer
              width={chartW}
              height={chartH}
              margin={CHART_MARGIN}
              skipAnimation
              xAxis={[
                {
                  id: `${panel.key}x`,
                  scaleType: "linear",
                  ...panel.x,
                  height: 54,
                  labelStyle: AXIS_LABEL_STYLE,
                  tickLabelStyle: TICK_LABEL_STYLE,
                },
              ]}
              yAxis={[
                {
                  id: `${panel.key}y`,
                  scaleType: "linear",
                  ...panel.y,
                  width: 74,
                  labelStyle: AXIS_LABEL_STYLE,
                  tickLabelStyle: TICK_LABEL_STYLE,
                },
              ]}
              series={[
                {
                  id: `${panel.key}-points`,
                  type: "scatter",
                  color: POINT_COLOR,
                  markerSize: MARKER_SIZE,
                  data: panel.xs.map((x, i) => ({ x, y: panel.ys[i], id: i })),
                },
                ...(panel.smooth
                  ? [
                      {
                        id: `${panel.key}-smooth`,
                        type: "line" as const,
                        color: SMOOTH_COLOR,
                        data: panel.smooth,
                        showMark: false,
                        curve: "natural" as const,
                      },
                    ]
                  : []),
              ]}
            >
              <ChartsGrid horizontal vertical />
              {panel.zeroLine && <ChartsReferenceLine y={0} lineStyle={REF_LINE_STYLE} />}
              <ScatterPlot />
              {panel.smooth && <LinePlot />}
              <ChartsXAxis axisId={`${panel.key}x`} />
              <ChartsYAxis axisId={`${panel.key}y`} />
              <PanelOverlay
                xs={panel.xs}
                ys={panel.ys}
                qqLine={panel.qqLine}
                cookContours={panel.cookContours}
                clipId={`clip-${panel.key}`}
              />
            </ChartsContainer>
          </div>
        ))}
      </div>
    </div>
  );
}
