// anyplot.ai
// boxen-basic: Basic Boxen Plot (Letter-Value Plot)
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { BarPlot } from "@mui/x-charts/BarChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";

const t = window.ANYPLOT_TOKENS;

// Constants
const MAX_LEVELS = 5;
const WIDTH_FACTORS = [1.0, 0.8, 0.62, 0.46, 0.32];
const LEVEL_MIX = [0.9, 0.76, 0.62, 0.5, 0.4];
const LEVEL_NAMES = [
  "Fourths (50%)",
  "Eighths (75%)",
  "Sixteenths (87.5%)",
  "32nds (93.8%)",
  "64ths (96.9%)",
];
const Y_PAD = 0.04;
const BASE_WIDTH_SHARE = 0.56;
const MEDIAN_HALF_THICKNESS = 0.006;
const HEADER_H = 108;

// Columns: set these to your data's column names
const CATEGORY = "Service endpoint"; // role: category
const VALUE = "Response time (ms)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  let state = 42;
  const endpoints = [
    { name: "/api/search", medianMs: 45, sigma: 0.3 },
    { name: "/api/profile", medianMs: 65, sigma: 0.35 },
    { name: "/api/checkout", medianMs: 120, sigma: 0.45 },
    { name: "/api/upload", medianMs: 260, sigma: 0.55 },
  ];
  const nPerEndpoint = 1500;
  const rows: { [key: string]: string | number }[] = [];

  for (const ep of endpoints) {
    const mu = Math.log(ep.medianMs);
    for (let i = 0; i < nPerEndpoint; i += 1) {
      state = (state * 1664525 + 1013904223) % 4294967296;
      const u1 = Math.max(state / 4294967296, 1e-9);
      state = (state * 1664525 + 1013904223) % 4294967296;
      const u2 = state / 4294967296;
      const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
      const val = Math.exp(mu + ep.sigma * z);
      rows.push({
        [CATEGORY]: ep.name,
        [VALUE]: Number(val.toFixed(2)),
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const categories: string[] = [];
for (const row of data) {
  const c = String(row[CATEGORY]);
  if (!categories.includes(c)) categories.push(c);
}

const bgInt = parseInt(t.pageBg.slice(1), 16);
const bgRgb = [(bgInt >> 16) & 255, (bgInt >> 8) & 255, bgInt & 255];

// The value axis is linear in log10(value): bars stack on it, a log scale cannot stack
const lg = Math.log10;

const categoryStats = categories.map((name, ci) => {
  const values = data
    .filter((row) => String(row[CATEGORY]) === name)
    .map((row) => row[VALUE])
    .filter((v) => v != null && Number.isFinite(Number(v)))
    .map(Number)
    .sort((a, b) => a - b);
  const n = values.length;

  let depth = (n + 1) / 2;
  const medLo = Math.floor(depth) - 1;
  const medHi = Math.ceil(depth) - 1;
  const median = (values[medLo] + values[medHi]) / 2;

  const boxes: { lower: number; upper: number }[] = [];
  for (let i = 0; i < MAX_LEVELS; i += 1) {
    const nextDepth = (Math.floor(depth) + 1) / 2;
    if (nextDepth === depth) break;
    depth = nextDepth;
    const loIdx1 = Math.floor(depth) - 1;
    const loIdx2 = Math.ceil(depth) - 1;
    const lower = (values[loIdx1] + values[loIdx2]) / 2;

    const upDepth = n - depth + 1;
    const hiIdx1 = Math.floor(upDepth) - 1;
    const hiIdx2 = Math.ceil(upDepth) - 1;
    const upper = (values[hiIdx1] + values[hiIdx2]) / 2;

    boxes.push({ lower, upper });
  }

  const outer = boxes[boxes.length - 1] ?? { lower: median, upper: median };
  const outliers = values.filter((v) => v < outer.lower || v > outer.upper);

  const colHex = t.palette[ci % t.palette.length];
  const colInt = parseInt(colHex.slice(1), 16);
  const colRgb = [(colInt >> 16) & 255, (colInt >> 8) & 255, colInt & 255];
  const levelFills = LEVEL_MIX.map((mix) => {
    const r = Math.round(bgRgb[0] + (colRgb[0] - bgRgb[0]) * mix);
    const g = Math.round(bgRgb[1] + (colRgb[1] - bgRgb[1]) * mix);
    const b = Math.round(bgRgb[2] + (colRgb[2] - bgRgb[2]) * mix);
    return `rgb(${r}, ${g}, ${b})`;
  });

  return { name, median, boxes, outer, outliers, color: colHex, levelFills };
});

const allExtremes = categoryStats.flatMap((s) => [
  s.outer.lower,
  s.outer.upper,
  ...s.outliers,
]);
const yMin = lg(Math.min(...allExtremes)) - Y_PAD;
const yMax = lg(Math.max(...allExtremes)) + Y_PAD;
const levelsDrawn = Math.max(...categoryStats.map((s) => s.boxes.length));
const levelLabels = LEVEL_NAMES.slice(0, levelsDrawn);
const levelIdx = Array.from({ length: levelsDrawn }, (_, i) => i);

const yTicks: number[] = [];
for (let e = Math.floor(yMin); e <= Math.ceil(yMax); e += 1) {
  for (const m of [1, 2, 5]) {
    const v = lg(m * 10 ** e);
    if (v >= yMin && v <= yMax) yTicks.push(v);
  }
}

// One band axis per level (its own box width) and one for the median mark; all share the
// category order, and each carries a colorMap so every endpoint shades in its own color
const gapFor = (factor: number) => 1 - BASE_WIDTH_SHARE * factor;
const bandAxis = (id: string, factor: number, colors: string[], visible: boolean) => ({
  id,
  data: categories,
  scaleType: "band" as const,
  categoryGapRatio: gapFor(factor),
  barGapRatio: -1, // every stack of a band lands on the same spot, centered
  colorMap: { type: "ordinal" as const, values: categories, colors },
  ...(visible
    ? {
        height: 64,
        label: CATEGORY,
        labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 },
        tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
      }
    : { position: "none" as const }),
});

const xAxes = [
  ...levelIdx.map((i) =>
    bandAxis(
      `level${i}`,
      WIDTH_FACTORS[i],
      categoryStats.map((s) => s.levelFills[i]),
      i === 0,
    ),
  ),
  bandAxis("median", WIDTH_FACTORS[0], categories.map(() => t.ink), false),
  {
    id: "points",
    scaleType: "linear" as const,
    min: 0,
    max: categories.length,
    position: "none" as const,
  },
];

// Deepest level first so the wider, inner boxes paint over the narrow outer ones.
// Each level is an invisible base (0 to lower edge) plus a visible segment (lower to upper).
const boxSeries = [...levelIdx].reverse().flatMap((i) => [
  {
    type: "bar" as const,
    id: `base${i}`,
    stack: `level${i}`,
    xAxisId: `level${i}`,
    yAxisId: "latency",
    data: categoryStats.map((s) => (s.boxes[i] ? lg(s.boxes[i].lower) : null)),
  },
  {
    type: "bar" as const,
    id: `box${i}`,
    stack: `level${i}`,
    xAxisId: `level${i}`,
    yAxisId: "latency",
    label: LEVEL_NAMES[i],
    data: categoryStats.map((s) =>
      s.boxes[i] ? lg(s.boxes[i].upper) - lg(s.boxes[i].lower) : null,
    ),
  },
]);

const medianSeries = [
  {
    type: "bar" as const,
    id: "baseMedian",
    stack: "median",
    xAxisId: "median",
    yAxisId: "latency",
    data: categoryStats.map((s) => lg(s.median) - MEDIAN_HALF_THICKNESS),
  },
  {
    type: "bar" as const,
    id: "boxMedian",
    stack: "median",
    xAxisId: "median",
    yAxisId: "latency",
    label: "Median",
    data: categoryStats.map(() => 2 * MEDIAN_HALF_THICKNESS),
  },
];

const outlierSeries = categoryStats.map((s, ci) => ({
  type: "scatter" as const,
  id: `outliers${ci}`,
  xAxisId: "points",
  yAxisId: "latency",
  color: s.color,
  markerSize: 3.5,
  data: s.outliers.map((v, k) => ({ id: k, x: ci + 0.5, y: lg(v) })),
}));

const TITLE = "API Response Times · boxen-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `${data.length.toLocaleString("en-US")} observations · ${categories.length} groups (${CATEGORY}) · ${levelsDrawn} letter-value levels`;

const invisible = (id: string) => ({
  [`& [data-series="${id}"] .MuiBarChart-element`]: {
    fillOpacity: 0,
    strokeOpacity: 0,
  },
});

export default function Chart() {
  const chartHeight = window.ANYPLOT_SIZE.height - HEADER_H;
  const legendSwatches = categoryStats[0].levelFills;
  const brand = t.palette[0];

  return (
    <div
      style={{
        width: window.ANYPLOT_SIZE.width,
        height: window.ANYPLOT_SIZE.height,
        background: t.pageBg,
        fontFamily: "Inter, system-ui, sans-serif",
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 6,
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>
          {TITLE}
        </div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 22,
            fontSize: 14,
            color: t.inkSoft,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
            <div style={{ width: 16, height: 2.5, background: t.ink }} />
            <span>Median</span>
          </div>
          {levelLabels.map((label, idx) => (
            <div
              key={label}
              style={{ display: "flex", alignItems: "center", gap: 7 }}
            >
              <div
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: 3,
                  background: legendSwatches[idx],
                }}
              />
              <span>{label}</span>
            </div>
          ))}
          <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
            <div
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                background: brand,
              }}
            />
            <span>Outliers</span>
          </div>
        </div>
      </div>

      <ChartsContainer
        width={window.ANYPLOT_SIZE.width}
        height={chartHeight}
        series={[...boxSeries, ...medianSeries, ...outlierSeries]}
        skipAnimation
        margin={{ top: 20, right: 40, bottom: 20, left: 40 }}
        xAxis={xAxes}
        yAxis={[
          {
            id: "latency",
            scaleType: "linear",
            min: yMin,
            max: yMax,
            width: 88,
            label: VALUE,
            labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            tickInterval: yTicks,
            valueFormatter: (v: number) =>
              Math.round(10 ** v).toLocaleString("en-US"),
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": {
            stroke: t.grid,
            opacity: 0.65,
            strokeDasharray: "3 4",
          },
          "& .MuiBarChart-element": { stroke: t.pageBg, strokeWidth: 1 },
          ...Object.assign(
            {},
            ...levelIdx.map((i) => invisible(`base${i}`)),
            invisible("baseMedian"),
          ),
        }}
      >
        <ChartsGrid horizontal />
        <BarPlot />
        <ScatterPlot />
        <ChartsXAxis axisId="level0" />
        <ChartsYAxis axisId="latency" />
      </ChartsContainer>
    </div>
  );
}
