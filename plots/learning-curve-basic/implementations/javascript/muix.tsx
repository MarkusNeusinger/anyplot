// anyplot.ai
// learning-curve-basic: Model Learning Curve
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-23
import { LineChart } from "@mui/x-charts/LineChart";
import { Box, Typography } from "@mui/material";

const t = window.ANYPLOT_TOKENS;

// Constants
const METRIC = "Classification Accuracy (%)"; // the score both curves report, as a 0–1 fraction

// Columns: set these to your data's column names
const TRAIN_SIZE = "Training Set Size (labeled emails)"; // role: train_sizes
const FOLD = "Fold"; // role: fold
const TRAIN_SCORE = "Training score"; // role: train_scores
const VAL_SCORE = "Validation score"; // role: validation_scores

// Data: replace this block with your own records, one object per training size and fold
// A spam-filter classifier evaluated at 10 training-set sizes via 8-fold
// cross-validation. Training accuracy drifts slightly downward as the fixed
// model has to fit more varied examples, while validation accuracy climbs and
// the two converge — but don't fully close — as more labeled email tightens
// the spread across folds.
const data = (() => {
  // size, training mean, training spread, validation mean, validation spread
  const levels = [
    [200, 0.985, 0.012, 0.76, 0.055],
    [400, 0.978, 0.01, 0.82, 0.045],
    [800, 0.968, 0.009, 0.868, 0.035],
    [1200, 0.96, 0.008, 0.892, 0.028],
    [1600, 0.955, 0.007, 0.905, 0.023],
    [2000, 0.951, 0.006, 0.913, 0.02],
    [2400, 0.948, 0.006, 0.919, 0.017],
    [2800, 0.946, 0.005, 0.923, 0.015],
    [3200, 0.944, 0.005, 0.926, 0.014],
    [3600, 0.943, 0.004, 0.928, 0.013],
  ];
  // fixed fold deviations: mean 0, sample std 1 (8 folds)
  const dev = [-1.4, -0.9, -0.5, -0.15, 0.2, 0.55, 0.9, 1.3];
  const dm = dev.reduce((a, v) => a + v, 0) / dev.length;
  const ds = Math.sqrt(dev.reduce((a, v) => a + (v - dm) ** 2, 0) / (dev.length - 1));
  const z = dev.map((v) => (v - dm) / ds);
  const valOrder = [3, 6, 0, 5, 2, 7, 1, 4]; // validation folds deviate in a different order
  return levels.flatMap(([size, tm, ts, vm, vs]) =>
    z.map((zi, f) => ({
      [TRAIN_SIZE]: size,
      [FOLD]: f + 1,
      [TRAIN_SCORE]: Math.round((tm + ts * zi) * 1e5) / 1e5,
      [VAL_SCORE]: Math.round((vm + vs * z[valOrder[f]]) * 1e5) / 1e5,
    })),
  );
})();

// Plot: reads only data and the constants above
const sizes = [...new Set(data.map((d) => d[TRAIN_SIZE]).filter((x) => x != null))].sort((a, b) => a - b);
const meanStd = (col) =>
  sizes.map((s) => {
    const v = data.filter((d) => d[TRAIN_SIZE] === s).map((d) => d[col]).filter((x) => x != null);
    const m = v.reduce((a, x) => a + x, 0) / v.length;
    return { mean: m, std: Math.sqrt(v.reduce((a, x) => a + (x - m) ** 2, 0) / (v.length - 1)) };
  });
const train = meanStd(TRAIN_SCORE);
const val = meanStd(VAL_SCORE);
const trainMean = train.map((r) => r.mean);
const valMean = val.map((r) => r.mean);

// ±1 std-dev confidence band via the stacked-area trick: a fully transparent
// "lower" series carries the band's floor, and a "width" series (2×std)
// stacked on top of it fills exactly the [mean-std, mean+std] interval.
const trainLower = train.map((r) => r.mean - r.std);
const trainWidth = train.map((r) => 2 * r.std);
const valLower = val.map((r) => r.mean - r.std);
const valWidth = val.map((r) => 2 * r.std);

// y limits: the bands' extent, padded, capped at a perfect score
const bandLow = Math.min(...trainLower, ...valLower);
const bandHigh = Math.max(...train.map((r) => r.mean + r.std), ...val.map((r) => r.mean + r.std));
const pad = (bandHigh - bandLow) * 0.08;
const yMin = Math.max(0, bandLow - pad);
const yMax = Math.min(1, bandHigh + pad);

const TITLE = "learning-curve-basic · javascript · muix · anyplot.ai";
const pct = (v) => `${(v * 100).toFixed(1)}%`;

// --- Chart (default-exported component — the harness mounts it) ------------
export default function Chart() {
  const size = window.ANYPLOT_SIZE;
  const titleH = 64;
  const legendH = 40;
  const chartH = size.height - titleH - legendH;

  return (
    <Box
      sx={{
        width: size.width,
        height: size.height,
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
      }}
    >
      <Box sx={{ height: titleH, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <Typography sx={{ color: t.ink, fontSize: 22, fontWeight: 600 }}>{TITLE}</Typography>
      </Box>
      <LineChart
        width={size.width}
        height={chartH}
        skipAnimation
        margin={{ top: 20, right: 40, bottom: 8, left: 24 }}
        series={[
          { id: "trainLower", valueFormatter: () => null, data: trainLower, stack: "trainBand", area: true, curve: "linear", color: t.palette[0] },
          { id: "trainBand", valueFormatter: () => null, data: trainWidth, stack: "trainBand", area: true, curve: "linear", color: t.palette[0] },
          {
            id: "trainMean",
            data: trainMean,
            label: TRAIN_SCORE,
            color: t.palette[0],
            showMark: true,
            shape: "circle",
            curve: "linear",
            valueFormatter: pct,
          },
          { id: "valLower", valueFormatter: () => null, data: valLower, stack: "valBand", area: true, curve: "linear", color: t.palette[1] },
          { id: "valBand", valueFormatter: () => null, data: valWidth, stack: "valBand", area: true, curve: "linear", color: t.palette[1] },
          {
            id: "valMean",
            data: valMean,
            label: VAL_SCORE,
            color: t.palette[1],
            showMark: true,
            shape: "circle",
            curve: "linear",
            valueFormatter: pct,
          },
        ]}
        xAxis={[
          {
            data: sizes,
            scaleType: "linear",
            label: TRAIN_SIZE,
            height: 64,
            tickNumber: 10,
            tickLabelStyle: { fontSize: 14 },
            labelStyle: { fontSize: 16 },
          },
        ]}
        yAxis={[
          {
            min: yMin,
            max: yMax,
            label: METRIC,
            valueFormatter: (v) => `${Math.round(v * 100)}%`,
            width: 84,
            tickLabelStyle: { fontSize: 14 },
            labelStyle: { fontSize: 16 },
          },
        ]}
        grid={{ horizontal: true }}
        slotProps={{
          legend: {
            position: { vertical: "bottom", horizontal: "center" },
            direction: "horizontal",
            sx: {
              fontSize: 16,
              "& li:nth-of-type(1) .MuiChartsLegend-mark path:not(.MuiChartsLabelMark-fill)": { fill: t.palette[0] },
              "& li:nth-of-type(2) .MuiChartsLegend-mark path:not(.MuiChartsLabelMark-fill)": { fill: t.palette[1] },
            },
          },
        }}
        sx={{
          '& .MuiLineChart-line[data-series="trainMean"], & .MuiLineChart-line[data-series="valMean"]': {
            strokeWidth: 3,
          },
          '& .MuiLineChart-line[data-series="trainLower"], & .MuiLineChart-line[data-series="valLower"]': {
            stroke: "none",
          },
          '& .MuiLineChart-line[data-series="trainBand"]': { stroke: t.palette[0], strokeWidth: 1, strokeOpacity: 0.5 },
          '& .MuiLineChart-line[data-series="valBand"]': { stroke: t.palette[1], strokeWidth: 1, strokeOpacity: 0.5 },
          '& .MuiLineChart-area[data-series="trainLower"], & .MuiLineChart-area[data-series="valLower"]': {
            fillOpacity: 0,
          },
          '& .MuiLineChart-area[data-series="trainBand"], & .MuiLineChart-area[data-series="valBand"]': {
            fillOpacity: 0.18,
          },
          '& .MuiLineChart-mark[data-series="trainMean"]': { r: 7, fill: t.palette[0], stroke: t.pageBg, strokeWidth: 2 },
          '& .MuiLineChart-mark[data-series="valMean"]': { r: 7, fill: t.palette[1], stroke: t.pageBg, strokeWidth: 2 },
          "& .MuiChartsGrid-line": { stroke: t.grid },
        }}
      />
    </Box>
  );
}
