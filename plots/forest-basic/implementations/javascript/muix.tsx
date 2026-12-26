// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { useXScale, useYScale, useDrawingArea } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "Systolic BP Reduction · forest-basic · javascript · muix · anyplot.ai";
const POOLED_LABEL = "Pooled Effect (Random Effects)";
const NULL_LABEL = "No difference";
const NULL_EFFECT = 0;
const Z_95 = 1.95996;

const X_PAD_SHARE = 0.12;
const Y_PAD_TOP = 0.75;
const Y_PAD_BOTTOM = 0.95;
const POOLED_ROW_GAP = 1.6;
const MAX_MARKER_HALF = 16.5;
const CAP_HALF = 6;
const POOLED_HALF_H = 13;
const STUDIES_ID = "studies";
const POOLED_ID = "pooled";

const TITLE_HEIGHT = 56;
const SUBTITLE_HEIGHT = 36;
const MARGIN = { top: 20, right: 48, bottom: 20, left: 16 };
const X_AXIS_HEIGHT = 56;
const Y_AXIS_WIDTH = 228;

// Columns: set these to your data's column names
const STUDY = "Study"; // role: study
const EFFECT = "Mean difference in SBP (mmHg)"; // role: effect_size
const CI_LOWER = "95% CI lower"; // role: ci_lower
const CI_UPPER = "95% CI upper"; // role: ci_upper
const WEIGHT = "Study weight"; // role: weight

const AXIS_TITLE = `${EFFECT} · lines show 95% confidence intervals`;

// Data: replace this block with your own records
const data: Record<string, string | number>[] = [
  { [STUDY]: "Anderson et al. 2019", [EFFECT]: -4.2, [CI_LOWER]: -6.6, [CI_UPPER]: -1.8, [WEIGHT]: 13.7 },
  { [STUDY]: "Chen et al. 2020", [EFFECT]: -6.8, [CI_LOWER]: -8.4, [CI_UPPER]: -5.2, [WEIGHT]: 22.3 },
  { [STUDY]: "Dubois et al. 2020", [EFFECT]: -3.1, [CI_LOWER]: -8.1, [CI_UPPER]: 1.9, [WEIGHT]: 4.2 },
  { [STUDY]: "Fernandez et al. 2021", [EFFECT]: -8.5, [CI_LOWER]: -11.9, [CI_UPPER]: -5.1, [WEIGHT]: 8.1 },
  { [STUDY]: "Garcia et al. 2021", [EFFECT]: -5.0, [CI_LOWER]: -9.2, [CI_UPPER]: -0.8, [WEIGHT]: 5.7 },
  { [STUDY]: "Halvorsen et al. 2022", [EFFECT]: -7.3, [CI_LOWER]: -9.3, [CI_UPPER]: -5.3, [WEIGHT]: 17.4 },
  { [STUDY]: "Ivanova et al. 2022", [EFFECT]: -2.0, [CI_LOWER]: -7.6, [CI_UPPER]: 3.6, [WEIGHT]: 3.4 },
  { [STUDY]: "Kowalski et al. 2023", [EFFECT]: -6.1, [CI_LOWER]: -7.5, [CI_UPPER]: -4.7, [WEIGHT]: 25.2 },
];

// Plot: reads only data and the constants above
const nStudies = data.length;
const studyRecords = data.map((r, i) => {
  const name = String(r[STUDY]);
  const effect = Number(r[EFFECT]);
  const lower = Number(r[CI_LOWER]);
  const upper = Number(r[CI_UPPER]);
  const weight = Number(r[WEIGHT]);
  const se = (upper - lower) / (2 * Z_95);
  const invVar = 1 / (se * se);
  return { name, effect, lower, upper, weight, se, invVar, y: nStudies - i };
});

const sumInvVar = studyRecords.reduce((s, r) => s + r.invVar, 0);
const fixedMean = studyRecords.reduce((s, r) => s + r.invVar * r.effect, 0) / sumInvVar;
const qStat = studyRecords.reduce((s, r) => s + r.invVar * Math.pow(r.effect - fixedMean, 2), 0);
const df = nStudies - 1;
const cDenom = sumInvVar - studyRecords.reduce((s, r) => s + r.invVar * r.invVar, 0) / sumInvVar;
const tauSq = Math.max(0, (qStat - df) / cDenom);

const reWeights = studyRecords.map((r) => 1 / (r.se * r.se + tauSq));
const sumReWeights = reWeights.reduce((s, w) => s + w, 0);
const pooledEffect = studyRecords.reduce((s, r, idx) => s + reWeights[idx] * r.effect, 0) / sumReWeights;
const pooledSe = Math.sqrt(1 / sumReWeights);
const pooledLower = pooledEffect - Z_95 * pooledSe;
const pooledUpper = pooledEffect + Z_95 * pooledSe;

const maxWeight = Math.max(...studyRecords.map((s) => s.weight));

// Square area exactly proportional to weight: side scales with sqrt(weight)
const rows = studyRecords.map((s) => ({
  ...s,
  halfSize: MAX_MARKER_HALF * Math.sqrt(s.weight / maxWeight),
}));

const overallY = 1 - POOLED_ROW_GAP;
const yTicks = [...rows.map((r) => r.y), overallY];
const yLabels = new Map<number, string>(
  yTicks.map((y) => [y, y === overallY ? POOLED_LABEL : rows.find((r) => r.y === y)!.name]),
);

const rawXMin = Math.min(...rows.map((s) => s.lower), pooledLower, NULL_EFFECT);
const rawXMax = Math.max(...rows.map((s) => s.upper), pooledUpper, NULL_EFFECT);
const rawXSpan = rawXMax - rawXMin;
const xMin = rawXMin - rawXSpan * X_PAD_SHARE;
const xMax = rawXMax + rawXSpan * X_PAD_SHARE;

// Marker slot for ScatterPlot: MUI X hands each point its pixel position (x, y) and its series id.
// A study point draws its capped interval and a weight-sized square; the pooled point draws the diamond.
function ForestMarker({ seriesId, dataIndex, x, y }: { seriesId: string | number; dataIndex: number; x: number; y: number }) {
  const xScale = useXScale() as (v: number) => number;
  if (seriesId === POOLED_ID) {
    return (
      <polygon
        points={`${xScale(pooledLower)},${y} ${x},${y - POOLED_HALF_H} ${xScale(pooledUpper)},${y} ${x},${y + POOLED_HALF_H}`}
        fill={t.ink}
      />
    );
  }
  const r = rows[dataIndex];
  const x1 = xScale(r.lower);
  const x2 = xScale(r.upper);
  return (
    <g>
      <line x1={x1} x2={x2} y1={y} y2={y} stroke={t.palette[0]} strokeWidth={2.2} />
      <line x1={x1} x2={x1} y1={y - CAP_HALF} y2={y + CAP_HALF} stroke={t.palette[0]} strokeWidth={2.2} />
      <line x1={x2} x2={x2} y1={y - CAP_HALF} y2={y + CAP_HALF} stroke={t.palette[0]} strokeWidth={2.2} />
      <rect x={x - r.halfSize} y={y - r.halfSize} width={r.halfSize * 2} height={r.halfSize * 2} fill={t.palette[0]} />
    </g>
  );
}

// Thin divider between the studies and the pooled row, positioned by the chart's scale
function PooledDivider() {
  const yScale = useYScale() as (v: number) => number;
  const area = useDrawingArea();
  const dividerY = yScale((rows[rows.length - 1].y + overallY) / 2);
  return <line x1={area.left} x2={area.left + area.width} y1={dividerY} y2={dividerY} stroke={t.grid} strokeWidth={1} />;
}

export default function Chart() {
  const chartWidth = window.ANYPLOT_SIZE.width;
  const chartHeight = window.ANYPLOT_SIZE.height - TITLE_HEIGHT - SUBTITLE_HEIGHT;
  const subtitle = `${EFFECT} · squares sized by ${WEIGHT} · diamond = pooled effect`;

  return (
    <Box
      sx={{
        width: chartWidth,
        height: window.ANYPLOT_SIZE.height,
        display: "flex",
        flexDirection: "column",
      }}
    >
      <Box
        sx={{
          height: TITLE_HEIGHT,
          display: "flex",
          alignItems: "flex-end",
          justifyContent: "center",
          flexShrink: 0,
        }}
      >
        <Typography sx={{ color: t.ink, fontSize: 22, fontWeight: 600 }}>{TITLE}</Typography>
      </Box>
      <Box
        sx={{
          height: SUBTITLE_HEIGHT,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          flexShrink: 0,
        }}
      >
        <Typography sx={{ color: t.inkSoft, fontSize: 15 }}>{subtitle}</Typography>
      </Box>

      <ChartsContainer
        skipAnimation
        width={chartWidth}
        height={chartHeight}
        margin={MARGIN}
        series={[
          {
            type: "scatter",
            id: STUDIES_ID,
            label: "Studies",
            color: t.palette[0],
            data: rows.map((r) => ({ x: r.effect, y: r.y, id: r.name })),
          },
          {
            type: "scatter",
            id: POOLED_ID,
            label: POOLED_LABEL,
            color: t.ink,
            data: [{ x: pooledEffect, y: overallY, id: POOLED_ID }],
          },
        ]}
        xAxis={[
          {
            scaleType: "linear",
            min: xMin,
            max: xMax,
            tickMinStep: 1,
            height: X_AXIS_HEIGHT,
            label: AXIS_TITLE,
            labelStyle: { fontSize: 15, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: overallY - Y_PAD_BOTTOM,
            max: nStudies + Y_PAD_TOP,
            width: Y_AXIS_WIDTH,
            tickInterval: yTicks,
            valueFormatter: (v: number) => yLabels.get(v) ?? "",
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            tickSize: 4,
            disableLine: true,
          },
        ]}
        sx={{ "& .MuiChartsGrid-line": { stroke: t.grid, strokeOpacity: 0.5 } }}
      >
        <ChartsGrid vertical />
        <ChartsReferenceLine
          x={NULL_EFFECT}
          label={NULL_LABEL}
          labelAlign="end"
          labelStyle={{ fontSize: 14, fill: t.inkSoft }}
          lineStyle={{ stroke: t.inkSoft, strokeDasharray: "6 4", strokeWidth: 1.5 }}
        />
        <PooledDivider />
        <ScatterPlot slots={{ marker: ForestMarker }} />
        <ChartsXAxis />
        <ChartsYAxis />
      </ChartsContainer>
    </Box>
  );
}
