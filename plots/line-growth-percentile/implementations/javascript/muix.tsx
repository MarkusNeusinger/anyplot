// anyplot.ai
// line-growth-percentile: Pediatric Growth Chart with Percentile Curves
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { LinePlot, MarkPlot } from "@mui/x-charts/LineChart";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const FONT = '"Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, sans-serif';
const MONO = '"JetBrains Mono", "SFMono-Regular", Menlo, monospace';
const BANDS: Array<{ loIdx: number; hiIdx: number; opacity: number }> = [
  { loIdx: 0, hiIdx: 1, opacity: 0.38 },
  { loIdx: 1, hiIdx: 2, opacity: 0.26 },
  { loIdx: 2, hiIdx: 4, opacity: 0.13 },
  { loIdx: 4, hiIdx: 5, opacity: 0.26 },
  { loIdx: 5, hiIdx: 6, opacity: 0.38 },
];
const X_PAD_SHARE = 0.02;
const Y_TOP_PAD_SHARE = 0.08;
const X_TICK_COUNT = 7;
const Y_TICK_STEP_KG = 2; // doubled for every doubling of the axis range beyond 20 kg

// Columns: set these to your data's column names
const AGE = "Age (months)"; // role: age_months
const PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]; // role: percentile_
const PATIENT_AGE = "Patient age (months)"; // role: patient_age
const PATIENT_VALUE = "Patient visit weight (kg)"; // role: patient_value
const MEASUREMENT = "Patient weight (kg)"; // role: measurement

// Data: replace this block with your own records
const Z_SCORES = [-1.88, -1.28, -0.67, 0, 0.67, 1.28, 1.88];
const PATIENT_VISITS: Record<number, number> = {
  0: 3.35,
  2: 5.1,
  4: 6.45,
  6: 7.65,
  9: 9.05,
  12: 10.2,
  15: 10.95,
  18: 11.65,
  21: 12.3,
  24: 13.15,
  30: 14.5,
  36: 15.9,
};

const data = Array.from({ length: 73 }, (_, i) => {
  const ageM = i / 2;
  const med = 3.3 + 1.9 * Math.log(1 + ageM / 0.9) + 0.11 * ageM;
  const spread = 0.108 + 0.036 * Math.exp(-0.5 * ageM) + 0.00037 * ageM;
  return {
    [AGE]: ageM,
    ...Object.fromEntries(
      PERCENTILES.map((col, i) => [
        col,
        Number((med * Math.exp(Z_SCORES[i] * spread)).toFixed(2)),
      ]),
    ),
    [PATIENT_AGE]: ageM in PATIENT_VISITS ? ageM : null,
    [PATIENT_VALUE]: ageM in PATIENT_VISITS ? PATIENT_VISITS[ageM] : null,
  } as Record<string, number | null>;
});

// Plot: reads only data and the constants above
const [P3, , , P50, , , P97] = PERCENTILES;
const ageUnitMatch = AGE.match(/\(([^)]+)\)/);
const ageUnitRaw = ageUnitMatch ? ageUnitMatch[1] : "";
const ageUnit = ageUnitRaw === "months" ? "mo" : ageUnitRaw;

const measUnitMatch = MEASUREMENT.match(/\(([^)]+)\)/);
const measUnit = measUnitMatch ? measUnitMatch[1] : "";

const sortedData = data.filter((d) => Number.isFinite(d[AGE])).sort((a, b) => a[AGE] - b[AGE]);
const ages = sortedData.map((d) => d[AGE]);
const rawXMin = Math.min(...ages);
const rawXMax = Math.max(...ages);
const xSpan = rawXMax - rawXMin;
const X_MIN = rawXMin - xSpan * X_PAD_SHARE;
const X_MAX = rawXMax + xSpan * X_PAD_SHARE;

const allRefValues = sortedData.flatMap((d) =>
  PERCENTILES.map((col) => d[col]),
);
const patientPoints = sortedData
  .filter(
    (d) =>
      d[PATIENT_AGE] != null &&
      d[PATIENT_VALUE] != null &&
      Number.isFinite(d[PATIENT_VALUE]),
  )
  .map((d) => ({
    age: d[PATIENT_AGE] as number,
    weight: d[PATIENT_VALUE] as number,
  }));
const patientAtAge = new Map(patientPoints.map((p) => [p.age, p.weight]));

const maxRefVal = Math.max(
  ...allRefValues.filter((v): v is number => v != null && Number.isFinite(v)),
  ...patientPoints.map((p) => p.weight),
);
const Y_MIN = 0;
const Y_MAX = maxRefVal * (1 + Y_TOP_PAD_SHARE);
const yStep =
  Y_TICK_STEP_KG * 2 ** Math.max(0, Math.ceil(Math.log2(Y_MAX / 20)));
const yTicks = Array.from(
  { length: Math.floor(Y_MAX / yStep) + 1 },
  (_, i) => i * yStep,
);

const BAND_COLOR = t.palette[2];
const PATIENT_COLOR = t.palette[0];

const PATIENT_ID = "patient";

const series = [
  ...PERCENTILES.map((col) => ({
    type: "line" as const,
    id: col,
    label: col,
    xAxisId: "age",
    yAxisId: "weight",
    data: sortedData.map((d) => d[col]),
    color: BAND_COLOR,
    curve: "linear" as const,
    showMark: false,
  })),
  {
    type: "line" as const,
    id: PATIENT_ID,
    label: PATIENT_VALUE,
    xAxisId: "age",
    yAxisId: "weight",
    data: ages.map((a) => patientAtAge.get(a) ?? null),
    color: PATIENT_COLOR,
    curve: "linear" as const,
    connectNulls: true,
    showMark: true,
    shape: "circle" as const,
  },
];

// Filled bands and right-margin labels: the parts line series can't draw
function BandLayer() {
  const xScale = useXScale("age") as (v: number) => number;
  const yScale = useYScale("weight") as (v: number) => number;

  return (
    <g>
      {/* Filled percentile bands (P3→P97) */}
      {BANDS.map((band, idx) => {
        const loCol = PERCENTILES[band.loIdx];
        const hiCol = PERCENTILES[band.hiIdx];
        // Scales return undefined for a missing value; Number() turns that into NaN
        const edge = (col: string, rows: typeof sortedData) =>
          rows
            .map((row) => [
              Number(xScale(row[AGE] as number)),
              Number(yScale(row[col] as number)),
            ])
            .filter(([px, py]) => Number.isFinite(px) && Number.isFinite(py))
            .map(([px, py]) => `${px.toFixed(1)} ${py.toFixed(1)}`);
        const d = `M ${[
          ...edge(hiCol, sortedData),
          ...edge(loCol, [...sortedData].reverse()),
        ].join(" L ")} Z`;

        return (
          <path
            key={`band-${idx}`}
            d={d}
            fill={BAND_COLOR}
            fillOpacity={band.opacity}
            stroke="none"
          />
        );
      })}
    </g>
  );
}

function PercentileLabels() {
  const xScale = useXScale("age") as (v: number) => number;
  const yScale = useYScale("weight") as (v: number) => number;
  const rightEdgeX = xScale(X_MAX) + 14; // beyond the plot area, clear of the grid lines
  const lastRow = sortedData[sortedData.length - 1];

  return (
    <g>
      {PERCENTILES.map((col) => {
        const isMedian = col === P50;
        return (
          <text
            key={`lbl-${col}`}
            x={rightEdgeX}
            y={yScale(lastRow[col])}
            fontSize={isMedian ? 16 : 14}
            fontWeight={isMedian ? 700 : 600}
            fontFamily={MONO}
            fill={isMedian ? t.ink : t.inkSoft}
            dominantBaseline="middle"
          >
            {col}
          </text>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const headerHeight = 84;
  const chartHeight = height - headerHeight;
  const firstVisit = patientPoints[0] ?? { age: rawXMin, weight: NaN };
  const lastVisit = patientPoints[patientPoints.length - 1] ?? {
    age: rawXMax,
    weight: NaN,
  };

  return (
    <div
      style={{
        width,
        height,
        background: t.pageBg,
        color: t.ink,
        fontFamily: FONT,
        display: "flex",
        flexDirection: "column",
        boxSizing: "border-box",
      }}
    >
      <div
        style={{
          height: headerHeight,
          padding: "14px 72px 4px 104px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          boxSizing: "border-box",
        }}
      >
        <div>
          <div
            style={{
              fontSize: 22,
              fontWeight: 700,
              color: t.ink,
              lineHeight: 1.2,
            }}
          >
            line-growth-percentile · javascript · muix · anyplot.ai
          </div>
          <div
            style={{
              fontSize: 14,
              color: t.inkSoft,
              marginTop: 4,
              fontFamily: MONO,
            }}
          >
            WHO-like reference (synthetic, {P3}–{P97}, {rawXMin}–{rawXMax}{" "}
            {ageUnit}) · {patientPoints.length} visits (
            {firstVisit.weight.toFixed(2)} {measUnit} at {firstVisit.age}{" "}
            {ageUnit} → {lastVisit.weight.toFixed(2)} {measUnit} at{" "}
            {lastVisit.age} {ageUnit})
          </div>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 24,
            fontSize: 15,
            color: t.ink,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span
              style={{
                width: 12,
                height: 12,
                borderRadius: "50%",
                background: PATIENT_COLOR,
                display: "inline-block",
              }}
            />
            <span>{MEASUREMENT}</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span
              style={{
                width: 24,
                height: 3,
                borderRadius: 2,
                background: BAND_COLOR,
                display: "inline-block",
              }}
            />
            <span>Median ({P50})</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span
              style={{
                width: 20,
                height: 14,
                borderRadius: 3,
                background: `${BAND_COLOR}42`,
                border: `1.5px solid ${BAND_COLOR}`,
                display: "inline-block",
                boxSizing: "border-box",
              }}
            />
            <span>
              Reference bands ({P3}–{P97})
            </span>
          </div>
        </div>
      </div>

      <ChartsContainer
        width={width}
        height={chartHeight}
        margin={{ left: 20, right: 72, top: 20, bottom: 20 }}
        skipAnimation
        series={series}
        xAxis={[
          {
            id: "age",
            data: ages,
            scaleType: "linear",
            min: X_MIN,
            max: X_MAX,
            height: 60,
            tickNumber: X_TICK_COUNT,
            label: AGE,
            labelStyle: { fontSize: 16, fontWeight: 600, fill: t.ink },
            tickLabelStyle: {
              fontSize: 14,
              fill: t.inkSoft,
              fontFamily: MONO,
            },
            valueFormatter: (v: number) => String(v),
          },
        ]}
        yAxis={[
          {
            id: "weight",
            scaleType: "linear",
            min: Y_MIN,
            max: Y_MAX,
            width: 84,
            tickInterval: yTicks,
            label: MEASUREMENT,
            labelStyle: { fontSize: 16, fontWeight: 600, fill: t.ink },
            tickLabelStyle: {
              fontSize: 14,
              fill: t.inkSoft,
              fontFamily: MONO,
            },
            valueFormatter: (v: number) => String(v),
          },
        ]}
        sx={{
          "& .MuiChartsGrid-line": { stroke: t.grid },
          "& .MuiLineChart-line": {
            strokeWidth: 1.3,
            strokeOpacity: 0.58,
            strokeLinecap: "round",
            strokeLinejoin: "round",
          },
          [`& .MuiLineChart-line[data-series="${P50}"]`]: {
            strokeWidth: 2.8,
            strokeOpacity: 0.94,
          },
          [`& .MuiLineChart-line[data-series="${PATIENT_ID}"]`]: {
            strokeWidth: 3.2,
            strokeOpacity: 1,
          },
          [`& .MuiLineChart-mark[data-series="${PATIENT_ID}"]`]: {
            r: 6.2,
            fill: PATIENT_COLOR,
            stroke: t.pageBg,
            strokeWidth: 2,
          },
        }}
      >
        <ChartsGrid horizontal />
        <BandLayer />
        <LinePlot />
        <MarkPlot />
        <PercentileLabels />
        <ChartsXAxis axisId="age" />
        <ChartsYAxis axisId="weight" />
        <ChartsTooltip trigger="item" />
      </ChartsContainer>
    </div>
  );
}
