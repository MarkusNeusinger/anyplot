// anyplot.ai
// histogram-density: Density Histogram
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { BarPlot } from "@mui/x-charts/BarChart";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { axisClasses } from "@mui/x-charts/ChartsAxis";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const FONT = "system-ui, -apple-system, sans-serif";
const TITLE = "histogram-density · javascript · muix · anyplot.ai";
const BIN_WIDTH = 2;
const TICK_EVERY_BINS = 2;
const Y_HEADROOM_RATIO = 0.15;
const CURVE_POINTS = 200;

const BRAND = t.palette[0];
const CURVE = t.palette[1];

// Columns: set these to your data's column names
const WEIGHT = "Package weight (g)"; // role: values

// Seeded LCG, uniform in (0, 1)
const makeLcg = (start: number) => {
  let state = start >>> 0;
  return () => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return state / 0x100000000;
  };
};

// Data: replace this block with your own records
const rand = makeLcg(7);
const data = Array.from({ length: 400 }, () => {
  const u1 = Math.max(rand(), 1e-10);
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return { [WEIGHT]: Number((500 + z * 6).toFixed(3)) };
});

// Plot: reads only data and the constants above
const weights = data.map((r) => r[WEIGHT]);
const n = weights.length;
const dataMin = Math.min(...weights);
const dataMax = Math.max(...weights);
const binWidth = BIN_WIDTH;
const axisMin = Math.floor(dataMin / binWidth) * binWidth;
const axisMax = Math.ceil(dataMax / binWidth) * binWidth;
const BIN_COUNT = Math.max(1, Math.round((axisMax - axisMin) / binWidth));

const binCounts = new Array(BIN_COUNT).fill(0);
for (const w of weights) {
  const idx = Math.min(BIN_COUNT - 1, Math.floor((w - axisMin) / binWidth));
  binCounts[idx] += 1;
}

const density = binCounts.map((c) => c / (n * binWidth));
const binCenters = binCounts.map((_, i) => axisMin + (i + 0.5) * binWidth);
const binEdges = Array.from({ length: BIN_COUNT + 1 }, (_, i) => axisMin + i * binWidth);
const tickEdges = binEdges.filter((_, i) => i % TICK_EVERY_BINS === 0);

const sampleMean = weights.reduce((s, w) => s + w, 0) / n;
const sampleSd = Math.sqrt(
  weights.reduce((s, w) => s + (w - sampleMean) ** 2, 0) / (n - 1),
);
const curveX = Array.from(
  { length: CURVE_POINTS },
  (_, i) => axisMin + ((axisMax - axisMin) * i) / (CURVE_POINTS - 1),
);
const normalPdf = curveX.map((x) => {
  const z = (x - sampleMean) / sampleSd;
  return Math.exp(-0.5 * z * z) / (sampleSd * Math.sqrt(2 * Math.PI));
});

const yMax = Math.max(...density, ...normalPdf) * (1 + Y_HEADROOM_RATIO);

const unitMatch = WEIGHT.match(/\(([^)]+)\)/);
const unitStr = unitMatch ? unitMatch[1] : "";
const unitSuffix = unitStr ? ` ${unitStr}` : "";
const SUBTITLE = `${WEIGHT} (n = ${n}, bin width = ${binWidth.toFixed(2)}${unitSuffix}) · Mean ${sampleMean.toFixed(1)}${unitSuffix}, SD ${sampleSd.toFixed(1)}${unitSuffix}`;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const HEADER_H = 76;
  const LEGEND_H = 40;

  return (
    <Box
      sx={{
        width,
        height,
        bgcolor: t.pageBg,
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      <Typography
        sx={{
          fontSize: 22,
          fontWeight: 600,
          color: t.ink,
          pt: "14px",
          px: "40px",
          pb: 0,
          lineHeight: 1.2,
          fontFamily: FONT,
        }}
      >
        {TITLE}
      </Typography>
      <Typography
        sx={{
          fontSize: 15,
          fontWeight: 400,
          color: t.inkSoft,
          px: "40px",
          pt: "4px",
          pb: 0,
          lineHeight: 1.2,
          fontFamily: FONT,
        }}
      >
        {SUBTITLE}
      </Typography>

      <ChartsDataProvider
        width={width}
        height={height - HEADER_H - LEGEND_H}
        series={[
          {
            type: "bar",
            id: "observed",
            data: density,
            label: `Observed density (${BIN_COUNT} bins)`,
            labelMarkType: "square",
            color: BRAND,
            xAxisId: "bin-axis",
          },
          {
            type: "line",
            id: "fitted",
            data: normalPdf,
            label: "Fitted Normal PDF",
            labelMarkType: "line",
            color: CURVE,
            showMark: false,
            curve: "monotoneX",
            xAxisId: "weight-axis",
          },
        ]}
        xAxis={[
          {
            id: "bin-axis",
            scaleType: "band",
            data: binCenters,
            categoryGapRatio: 0.02,
            position: "none",
          },
          {
            id: "weight-axis",
            scaleType: "linear",
            position: "bottom",
            data: curveX,
            min: axisMin,
            max: axisMax,
            height: 60,
            label: WEIGHT,
            valueFormatter: (v: number) => v.toFixed(0),
            tickInterval: tickEdges,
            labelStyle: { fontSize: 15, fill: t.ink, fontFamily: FONT },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
          },
        ]}
        yAxis={[
          {
            id: "density-axis",
            min: 0,
            max: yMax,
            width: 96,
            label: unitStr ? `Probability Density (1/${unitStr})` : "Probability Density",
            valueFormatter: (v: number) => v.toFixed(3),
            labelStyle: { fontSize: 15, fill: t.ink, fontFamily: FONT },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
          },
        ]}
        margin={{ top: 20, right: 40, bottom: 20, left: 20 }}
        skipAnimation
      >
        <ChartsWrapper
          legendPosition={{ horizontal: "start", vertical: "top" }}
          legendDirection="horizontal"
        >
          <ChartsLegend
            sx={{
              fontSize: 14,
              fontWeight: 600,
              color: t.ink,
              fontFamily: FONT,
              px: "40px",
              pt: "8px",
              gap: "24px",
            }}
          />
          <ChartsSurface>
            <ChartsGrid
              horizontal
              sx={{ "& line": { stroke: t.grid, strokeWidth: 0.8 } }}
            />
            <BarPlot skipAnimation />
            <LinePlot
              skipAnimation
              slotProps={{ line: { sx: { strokeWidth: 3.5 } } }}
            />
            <ChartsXAxis
              axisId="weight-axis"
              sx={{
                [`& .${axisClasses.line}`]: { stroke: t.grid },
                [`& .${axisClasses.tick}`]: { stroke: t.grid },
              }}
            />
            <ChartsYAxis
              axisId="density-axis"
              sx={{
                [`& .${axisClasses.line}`]: { stroke: t.grid },
                [`& .${axisClasses.tick}`]: { stroke: t.grid },
              }}
            />
          </ChartsSurface>
          <ChartsTooltip />
        </ChartsWrapper>
      </ChartsDataProvider>
    </Box>
  );
}
