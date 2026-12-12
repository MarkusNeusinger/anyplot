// anyplot.ai
// logistic-regression: Logistic Regression Curve Plot
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const PROBABILITY_AXIS_LABEL = "Probability";
const DECISION_THRESHOLD = 0.5;
const X_PAD_FRAC = 0.03;
const Y_PAD_FRAC = 0.08;
const JITTER_SPREAD = 0.14;
const MIDPOINT_LABEL_PROB = DECISION_THRESHOLD + 0.12; // annotation height, above the threshold
const POINT_ALPHA_HEX = "99"; // ~0.60 alpha
const CLASS_LABELS: Record<number, string> = {
  0: "Not converted (y = 0)",
  1: "Converted (y = 1)",
};

const SEMANTIC_COLORS: Record<number, string> = {
  0: t.palette[4],
  1: t.palette[0],
};

// Columns: set these to your data's column names
const SCORE = "Customer engagement score"; // role: x
const OUTCOME = "Converted"; // role: y
const PROBABILITY = "Fitted probability"; // role: probability
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper

// Data: replace this block with your own records, one object per observation
const N_POINTS = 180;
const GD_ITERATIONS = 600;
const GD_LR = 0.5;
const Z95 = 1.96;
const sigmoid = (z: number) => 1 / (1 + Math.exp(-z));
let seed = 42 >>> 0;
const rawScores: number[] = [];
for (let i = 0; i < N_POINTS; i++) {
  seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
  rawScores.push(Math.round((seed / 4294967296) * 1000) / 10);
}
const rawConverted: number[] = [];
for (let i = 0; i < N_POINTS; i++) {
  seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
  rawConverted.push(seed / 4294967296 < sigmoid(0.09 * (rawScores[i] - 55)) ? 1 : 0);
}

// Logistic fit by gradient descent on standardized x, Wald CI on the logit scale
const fitMean = rawScores.reduce((a, b) => a + b, 0) / N_POINTS;
const fitStd = Math.sqrt(rawScores.reduce((a, b) => a + (b - fitMean) ** 2, 0) / N_POINTS);
const zs = rawScores.map((v) => (v - fitMean) / fitStd);
let b0 = 0;
let b1 = 0;
for (let iter = 0; iter < GD_ITERATIONS; iter++) {
  let grad0 = 0;
  let grad1 = 0;
  for (let i = 0; i < N_POINTS; i++) {
    const err = sigmoid(b0 + b1 * zs[i]) - rawConverted[i];
    grad0 += err;
    grad1 += err * zs[i];
  }
  b0 -= (GD_LR * grad0) / N_POINTS;
  b1 -= (GD_LR * grad1) / N_POINTS;
}
let info00 = 0;
let info01 = 0;
let info11 = 0;
for (let i = 0; i < N_POINTS; i++) {
  const p = sigmoid(b0 + b1 * zs[i]);
  const w = p * (1 - p);
  info00 += w;
  info01 += w * zs[i];
  info11 += w * zs[i] * zs[i];
}
const det = info00 * info11 - info01 * info01;
const varB0 = info11 / det;
const varB1 = info00 / det;
const covB01 = -info01 / det;

const data: Array<Record<string, number>> = rawScores
  .map((x, i) => {
    const eta = b0 + b1 * zs[i];
    const se = Math.sqrt(Math.max(0, varB0 + 2 * zs[i] * covB01 + zs[i] * zs[i] * varB1));
    return {
      [SCORE]: x,
      [OUTCOME]: rawConverted[i],
      [PROBABILITY]: sigmoid(eta),
      [CI_LOWER]: sigmoid(eta - Z95 * se),
      [CI_UPPER]: sigmoid(eta + Z95 * se),
    };
  })
  .sort((p, q) => p[SCORE] - q[SCORE]);

// Plot: reads only data and the constants above
let jitterSeed = 1337 >>> 0;
const isNum = (v: unknown) => typeof v === "number" && Number.isFinite(v);
const observed = data.filter((r) => isNum(r[SCORE]) && isNum(r[OUTCOME]));
const jitteredRows = observed.map((r, idx) => {
  jitterSeed = (Math.imul(1664525, jitterSeed) + 1013904223) >>> 0;
  const jitter = (jitterSeed / 4294967296 - 0.5) * JITTER_SPREAD;
  return { id: idx, x: r[SCORE], yBin: r[OUTCOME], yJittered: r[OUTCOME] + jitter };
});
const outcomeBins = [0, 1];

// Rows with a complete fit, left to right; a missing value drops that row from the curve
const curveRows = observed
  .filter((r) => isNum(r[PROBABILITY]) && isNum(r[CI_LOWER]) && isNum(r[CI_UPPER]))
  .sort((p, q) => p[SCORE] - q[SCORE]);
const curveXs = curveRows.map((r) => r[SCORE]);
const curveY = curveRows.map((r) => r[PROBABILITY]);
const ciLower = curveRows.map((r) => r[CI_LOWER]);
const ciUpper = curveRows.map((r) => r[CI_UPPER]);

// Decision boundary: first crossing of the threshold, interpolated between rows
let midpointX = curveXs[0];
for (let i = 1; i < curveXs.length; i++) {
  if (curveY[i - 1] < DECISION_THRESHOLD && curveY[i] >= DECISION_THRESHOLD) {
    const f = (DECISION_THRESHOLD - curveY[i - 1]) / (curveY[i] - curveY[i - 1]);
    midpointX = curveXs[i - 1] + f * (curveXs[i] - curveXs[i - 1]);
    break;
  }
}
const accuracy =
  curveRows.filter((r) => (r[PROBABILITY] >= DECISION_THRESHOLD ? 1 : 0) === r[OUTCOME]).length /
  curveRows.length;

const rawXMin = Math.min(...curveXs);
const rawXMax = Math.max(...curveXs);
const xSpan = rawXMax - rawXMin;
const xDataMin = rawXMin - xSpan * X_PAD_FRAC;
const xDataMax = rawXMax + xSpan * X_PAD_FRAC;
const yAxisMin = -Y_PAD_FRAC;
const yAxisMax = 1 + Y_PAD_FRAC;

const scatterSeries = outcomeBins.map((bin, idx) => {
  const rows = jitteredRows.filter((r) => r.yBin === bin);
  return {
    type: "scatter" as const,
    id: `class-${idx}`,
    data: rows.map((r) => ({
      x: r.x,
      y: r.yJittered,
      id: `${idx}-${r.id}`,
    })),
    label: CLASS_LABELS[bin],
    color: `${SEMANTIC_COLORS[bin]}${POINT_ALPHA_HEX}`,
    markerSize: 7,
    xAxisId: "engagement",
    yAxisId: "probability",
  };
});

function LogisticOverlay() {
  const xScale = useXScale("engagement") as (v: number) => number;
  const yScale = useYScale("probability") as (v: number) => number;

  const upperPts = curveXs.map((x, i) => [xScale(x), yScale(ciUpper[i])]);
  const lowerPts = curveXs.map((x, i) => [xScale(x), yScale(ciLower[i])]);
  const bandPts = [...upperPts, ...lowerPts.slice().reverse()];
  const bandD =
    bandPts
      .map((p, i) => `${i === 0 ? "M" : "L"}${p[0].toFixed(1)},${p[1].toFixed(1)}`)
      .join(" ") + " Z";

  const curveD = curveXs
    .map((x, i) => `${i === 0 ? "M" : "L"}${xScale(x).toFixed(1)},${yScale(curveY[i]).toFixed(1)}`)
    .join(" ");

  const markerX = xScale(midpointX);
  const markerY = yScale(DECISION_THRESHOLD);
  const labelX = markerX - 68;
  const labelY = yScale(MIDPOINT_LABEL_PROB);

  return (
    <g>
      <path d={bandD} fill={t.ink} fillOpacity={0.14} stroke="none" />
      <path
        d={curveD}
        fill="none"
        stroke={t.ink}
        strokeWidth={3}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle
        cx={markerX}
        cy={markerY}
        r={5.5}
        fill={t.pageBg}
        stroke={t.ink}
        strokeWidth={2}
      />
      <text x={labelX} y={labelY} fontSize={14} fill={t.inkSoft} textAnchor="end">
        <tspan x={labelX} dy={0}>{`Midpoint ≈ ${midpointX.toFixed(1)}`}</tspan>
        <tspan x={labelX} dy={19}>{`Accuracy at p=${DECISION_THRESHOLD}: ${(accuracy * 100).toFixed(0)}%`}</tspan>
      </text>
    </g>
  );
}

const TITLE = "logistic-regression · javascript · muix · anyplot.ai";
const TITLE_HEIGHT = 64;

const LEGEND_ITEMS = [
  ...outcomeBins.map((b) => ({
    type: "circle" as const,
    color: SEMANTIC_COLORS[b],
    label: CLASS_LABELS[b],
  })),
  { type: "line" as const, color: t.ink, label: "Fitted probability (95% CI)" },
];

// Legend sits in the plot's empty upper-left area (few conversions at low scores)
const MARGIN = { top: 24, right: 64, bottom: 20, left: 20 };
const X_AXIS_HEIGHT = 60;
const Y_AXIS_WIDTH = 76;
const LEGEND_TOP_PROB = 0.88;
const plotHeight = height - TITLE_HEIGHT - MARGIN.top - MARGIN.bottom - X_AXIS_HEIGHT;
const legendTop =
  TITLE_HEIGHT +
  MARGIN.top +
  (plotHeight * (yAxisMax - LEGEND_TOP_PROB)) / (yAxisMax - yAxisMin);
const legendLeft = MARGIN.left + Y_AXIS_WIDTH + 24;

export default function Chart() {
  return (
    <div style={{ width, height, backgroundColor: t.pageBg, position: "relative" }}>
      <div
        style={{
          height: TITLE_HEIGHT,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 22,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <div
        style={{
          position: "absolute",
          top: legendTop,
          left: legendLeft,
          zIndex: 1,
          display: "flex",
          flexDirection: "column",
          gap: 6,
          alignItems: "flex-start",
        }}
      >
        {LEGEND_ITEMS.map((item) => (
          <div key={item.label} style={{ display: "flex", alignItems: "center", gap: 8 }}>
            {item.type === "circle" ? (
              <span
                style={{
                  width: 10,
                  height: 10,
                  borderRadius: "50%",
                  backgroundColor: item.color,
                  flexShrink: 0,
                }}
              />
            ) : (
              <span
                style={{
                  width: 18,
                  height: 3,
                  backgroundColor: item.color,
                  flexShrink: 0,
                }}
              />
            )}
            <span style={{ fontSize: 14, color: t.ink }}>{item.label}</span>
          </div>
        ))}
      </div>
      <ChartsContainer
        width={width}
        height={height - TITLE_HEIGHT}
        skipAnimation
        margin={MARGIN}
        series={scatterSeries}
        xAxis={[
          {
            id: "engagement",
            scaleType: "linear",
            data: curveXs,
            min: xDataMin,
            max: xDataMax,
            height: X_AXIS_HEIGHT,
            label: SCORE,
            tickNumber: 6,
            valueFormatter: (v: number | null) =>
              v === null ? "" : `${Math.round(v)}`,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            id: "probability",
            min: yAxisMin,
            max: yAxisMax,
            width: Y_AXIS_WIDTH,
            label: PROBABILITY_AXIS_LABEL,
            tickInterval: [0, 0.2, 0.4, 0.6, 0.8, 1],
            valueFormatter: (v: number | null) => (v != null ? v.toFixed(1) : ""),
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
      >
        <ChartsGrid horizontal />
        <ScatterPlot skipAnimation />
        <LogisticOverlay />
        <ChartsXAxis axisId="engagement" />
        <ChartsYAxis axisId="probability" />
        <ChartsReferenceLine
          y={DECISION_THRESHOLD}
          axisId="probability"
          label={`Decision threshold (p = ${DECISION_THRESHOLD})`}
          labelAlign="start"
          labelStyle={{ fill: t.inkSoft, fontSize: 14 }}
          lineStyle={{ stroke: t.inkSoft, strokeDasharray: "8 5", strokeWidth: 1.5 }}
        />
      </ChartsContainer>
    </div>
  );
}
