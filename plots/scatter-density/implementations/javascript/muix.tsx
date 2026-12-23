// anyplot.ai
// scatter-density: Scatter Plot Colored by Point Density
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: square
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Imprint sequential ramp (marks stops of the theme): share 0..1 -> hex
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Constants
const TITLE = "scatter-density · javascript · muix · anyplot.ai";
const DENSITY_LABEL = "Point density, 2-D KDE (% of peak)";
const IDENTITY_LABEL = "1:1 line (prediction = actual)";
const DENSITY_TICKS = [0, 0.25, 0.5, 0.75, 1];
const AXIS_TICKS = 6; // about this many ticks on each axis
const HEADER_H = 92;
const LEGEND_W = 160;
const X_AXIS_H = 72;
const Y_AXIS_W = 84;
const MARKER_SIZE = 3;
const GRID = 200; // KDE grid cells per axis

// Columns: set these to your data's column names
const ACTUAL = "Actual final exam score (points)"; // role: x
const PREDICTED = "Predicted final exam score (points)"; // role: y

// Data: replace this block with your own records, one object per row
const makeLcg = (seed: number) => () => {
  seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
  return seed / 4294967296;
};
const rand = makeLcg(42);
const gauss = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
const drawStudent = () => {
  // exam scores are 0..100 points: draw again instead of piling values on the bounds
  for (;;) {
    const actual = rand() < 0.14 ? 48 + 13 * gauss() : 69 + 9 * gauss();
    const predicted = 0.88 * actual + 8.5 + (rand() < 0.1 ? 11 : 3.6) * gauss();
    if (Math.min(actual, predicted) >= 0 && Math.max(actual, predicted) <= 100) {
      return { [ACTUAL]: Math.round(actual * 10) / 10, [PREDICTED]: Math.round(predicted * 10) / 10 };
    }
  }
};
const data = Array.from({ length: 3200 }, drawStudent);

// Plot: reads only data and the constants above
const pts = data
  .filter((d) => d[ACTUAL] != null && d[PREDICTED] != null && Number.isFinite(d[ACTUAL]) && Number.isFinite(d[PREDICTED]))
  .map((d) => ({ x: Number(d[ACTUAL]), y: Number(d[PREDICTED]) }));
const n = pts.length;
const sd = (vals: number[]) => {
  const mean = vals.reduce((s, v) => s + v, 0) / vals.length;
  return Math.sqrt(vals.reduce((s, v) => s + (v - mean) ** 2, 0) / Math.max(1, vals.length - 1)) || 1;
};

// Gaussian 2-D KDE on axes scaled to unit standard deviation, Scott's bandwidth,
// binned on a grid (linear binning, separable smoothing) and read back at every point
const sx = sd(pts.map((p) => p.x));
const sy = sd(pts.map((p) => p.y));
const bw = Math.pow(n, -1 / 6);
const zs = pts.map((p) => [p.x / sx, p.y / sy]);
const lowZ = [0, 1].map((k) => Math.min(...zs.map((z) => z[k])));
const cell = [0, 1].map((k) => (Math.max(...zs.map((z) => z[k])) - lowZ[k]) / (GRID - 1) || 1);
const pos = zs.map((z) => [0, 1].map((k) => Math.min(GRID - 1.000001, (z[k] - lowZ[k]) / cell[k])));
let grid = new Float64Array(GRID * GRID);
pos.forEach(([gx, gy]) => {
  const [i, j] = [Math.floor(gx), Math.floor(gy)];
  const [fx, fy] = [gx - i, gy - j];
  grid[j * GRID + i] += (1 - fx) * (1 - fy);
  grid[j * GRID + i + 1] += fx * (1 - fy);
  grid[(j + 1) * GRID + i] += (1 - fx) * fy;
  grid[(j + 1) * GRID + i + 1] += fx * fy;
});
[0, 1].forEach((axis) => {
  const reach = Math.ceil((3 * bw) / cell[axis]);
  const kernel = Array.from({ length: 2 * reach + 1 }, (_, k) => Math.exp(-(((k - reach) * cell[axis]) ** 2) / (2 * bw * bw)));
  const out = new Float64Array(GRID * GRID);
  for (let j = 0; j < GRID; j++) {
    for (let i = 0; i < GRID; i++) {
      let s = 0;
      for (let k = -reach; k <= reach; k++) {
        const [a, b] = axis === 0 ? [i + k, j] : [i, j + k];
        if (a >= 0 && a < GRID && b >= 0 && b < GRID) s += kernel[k + reach] * grid[b * GRID + a];
      }
      out[j * GRID + i] = s;
    }
  }
  grid = out;
});
const rawDensity = pos.map(([gx, gy]) => {
  const [i, j] = [Math.floor(gx), Math.floor(gy)];
  const [fx, fy] = [gx - i, gy - j];
  return (
    grid[j * GRID + i] * (1 - fx) * (1 - fy) +
    grid[j * GRID + i + 1] * fx * (1 - fy) +
    grid[(j + 1) * GRID + i] * (1 - fx) * fy +
    grid[(j + 1) * GRID + i + 1] * fx * fy
  );
});
const peak = Math.max(...rawDensity);
const points = pts
  .map((p, i) => ({ id: i, x: p.x, y: p.y, z: rawDensity[i] / peak }))
  .sort((a, b) => a.z - b.z); // sparse first, so dense points are drawn on top

// One shared scale for both axes (same quantity), on round ticks
const lo = Math.min(...points.map((p) => Math.min(p.x, p.y)));
const hi = Math.max(...points.map((p) => Math.max(p.x, p.y)));
const rawStep = (hi - lo) / AXIS_TICKS;
const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= rawStep) ?? 10 * mag;
const axisMin = Math.floor(lo / step) * step;
const axisMax = Math.ceil(hi / step) * step;
const axisTicks = Array.from({ length: Math.round((axisMax - axisMin) / step) + 1 }, (_, i) => axisMin + i * step);
const corePct = Math.round((points.filter((p) => p.z >= 0.5).length / n) * 100);

const axisStyle = {
  tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
  labelStyle: { fontSize: 17, fill: t.ink },
};

function IdentityLabel() {
  const xScale = useXScale() as (v: number) => number;
  const yScale = useYScale() as (v: number) => number;
  // the low end of the diagonal, where the fringe is sparsest
  const at = axisMin + (axisMax - axisMin) * 0.06;
  return (
    <text
      x={xScale(at)}
      y={yScale(at)}
      dy={-12}
      textAnchor="start"
      transform={`rotate(-45 ${xScale(at)} ${yScale(at)})`}
      fontSize={15}
      fontWeight={600}
      fill={t.ink}
      stroke={t.pageBg}
      strokeWidth={4}
      paintOrder="stroke"
    >
      {IDENTITY_LABEL}
    </text>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartW = width - LEGEND_W;
  const chartH = height - HEADER_H;
  // equal aspect: a square drawing area, centred in the space left for it
  const side = Math.min(chartW - Y_AXIS_W - 48, chartH - X_AXIS_H - 40);
  const padX = (chartW - Y_AXIS_W - side) / 2;
  const padY = (chartH - X_AXIS_H - side) / 2;
  const subtitle = `${n.toLocaleString("en-US")} points · Gaussian KDE on standardized axes · ${corePct}% of points lie where density exceeds half its peak`;

  return (
    <div style={{ width, height, background: t.pageBg, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{ height: HEADER_H, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6 }}>
        <div style={{ fontSize: 24, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{subtitle}</div>
      </div>
      <ChartsDataProvider
        width={chartW}
        height={chartH}
        skipAnimation
        margin={{ top: padY, bottom: padY, left: padX - 12, right: padX + 12 }}
        series={[
          {
            type: "scatter",
            id: "students",
            data: points,
            zAxisId: "density",
            markerSize: MARKER_SIZE,
            valueFormatter: (v: { x: number; y: number; z?: number }) =>
              `actual ${v.x}, predicted ${v.y}, density ${Math.round((v.z ?? 0) * 100)}% of peak`,
          },
          {
            type: "line",
            id: "identity",
            data: [axisMin, axisMax],
            color: t.inkSoft,
            showMark: false,
            disableHighlight: true,
          },
        ]}
        xAxis={[{ scaleType: "linear", data: [axisMin, axisMax], min: axisMin, max: axisMax, tickInterval: axisTicks, label: ACTUAL, height: X_AXIS_H, ...axisStyle }]}
        yAxis={[{ min: axisMin, max: axisMax, tickInterval: axisTicks, label: PREDICTED, width: Y_AXIS_W, ...axisStyle }]}
        zAxis={[
          {
            id: "density",
            min: 0,
            max: 1,
            colorMap: { type: "continuous", min: 0, max: 1, color: (share: number) => rampAt(t.seqMarks, share) },
          },
        ]}
      >
        <ChartsWrapper
          legendPosition={{ vertical: "middle", horizontal: "end" }}
          legendDirection="vertical"
          sx={{ width: chartW + LEGEND_W, height: chartH }}
        >
          <div style={{ gridArea: "legend", width: LEGEND_W, height: side * 0.62, display: "flex", flexDirection: "column", alignItems: "center" }}>
            <div style={{ fontSize: 16, fontWeight: 600, color: t.ink, marginBottom: 14, textAlign: "center", width: LEGEND_W - 20 }}>
              {DENSITY_LABEL}
            </div>
            <div style={{ position: "relative", flex: 1, display: "flex", flexDirection: "column", width: 20 + 60 }}>
              <ContinuousColorLegend
                axisDirection="z"
                axisId="density"
                direction="vertical"
                thickness={20}
                minLabel=""
                maxLabel=""
                sx={{ flex: 1 }}
              />
              {DENSITY_TICKS.map((v) => (
                <div
                  key={v}
                  style={{ position: "absolute", left: 20 + 12, top: `${(1 - v) * 100}%`, transform: "translateY(-50%)", fontSize: 15, color: t.inkSoft }}
                >
                  {`${Math.round(v * 100)}%`}
                </div>
              ))}
            </div>
          </div>
          <div style={{ gridArea: "chart" }}>
            <ChartsSurface>
              <ChartsGrid horizontal vertical />
              <LinePlot skipAnimation />
              <ScatterPlot />
              <IdentityLabel />
              <ChartsXAxis />
              <ChartsYAxis />
            </ChartsSurface>
            <ChartsTooltip trigger="item" />
          </div>
        </ChartsWrapper>
      </ChartsDataProvider>
    </div>
  );
}
