// anyplot.ai
// heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MEAN = "Cycle mean, blade-root flapwise moment (kN·m)"; // role: mean
const AMPLITUDE = "Cycle amplitude, half-range (kN·m)"; // role: amplitude
const COUNT = "Cycle count"; // role: count

// Data: replace this block with your own records, one object per amplitude-mean bin
// Synthetic wind-turbine blade-root flapwise bending moment: a slow operating
// trend (gusts, pitch changes) carries fast turbulent fluctuations. Three-point
// rainflow counting (ASTM E1049; full cycles weigh 1, the residual half-cycles
// 0.5) reduces it to cycles, binned into a 20 x 20 amplitude-by-mean matrix.
const data = (() => {
  let state = 42 >>> 0;
  const rng = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };

  const signal = Array.from({ length: 6000 }, (_, i) => {
    const trend = 620 + 180 * Math.sin((2 * Math.PI * i) / 900) + 90 * Math.sin((2 * Math.PI * i) / 2600 + 1.1);
    const turbulence =
      140 * Math.sin((2 * Math.PI * i) / 41) +
      70 * Math.sin((2 * Math.PI * i) / 17 + 0.6) +
      40 * Math.sin((2 * Math.PI * i) / 6.3 + 2.4) +
      50 * (rng() - 0.5);
    return trend + turbulence;
  });

  // Rainflow counting works on reversals only: keep the turning points
  const turningPoints = [signal[0]];
  for (let i = 1; i < signal.length - 1; i += 1) {
    if (signal[i] > signal[i - 1] !== signal[i + 1] > signal[i]) turningPoints.push(signal[i]);
  }
  turningPoints.push(signal[signal.length - 1]);

  const stack: number[] = [];
  const cycles: { amplitude: number; mean: number; weight: number }[] = [];
  for (const point of turningPoints) {
    stack.push(point);
    while (stack.length >= 3) {
      const n = stack.length;
      const innerRange = Math.abs(stack[n - 2] - stack[n - 3]);
      const outerRange = Math.abs(stack[n - 1] - stack[n - 2]);
      if (innerRange > outerRange) break;
      cycles.push({ amplitude: innerRange / 2, mean: (stack[n - 2] + stack[n - 3]) / 2, weight: 1 });
      stack.splice(n - 3, 2);
    }
  }
  for (let i = 0; i < stack.length - 1; i += 1) {
    cycles.push({ amplitude: Math.abs(stack[i + 1] - stack[i]) / 2, mean: (stack[i + 1] + stack[i]) / 2, weight: 0.5 });
  }

  const binCount = 20;
  const amplitudeMax = Math.max(...cycles.map((c) => c.amplitude));
  const meanMin = Math.min(...cycles.map((c) => c.mean));
  const meanMax = Math.max(...cycles.map((c) => c.mean));
  const amplitudeWidth = amplitudeMax / binCount;
  const meanWidth = (meanMax - meanMin) / binCount;
  const weights = new Array(binCount * binCount).fill(0);
  for (const c of cycles) {
    const a = Math.min(binCount - 1, Math.floor(c.amplitude / amplitudeWidth));
    const m = Math.min(binCount - 1, Math.floor((c.mean - meanMin) / meanWidth));
    weights[a * binCount + m] += c.weight;
  }
  return weights.map((w, k) => ({
    [MEAN]: Number((meanMin + ((k % binCount) + 0.5) * meanWidth).toFixed(1)),
    [AMPLITUDE]: Number(((Math.floor(k / binCount) + 0.5) * amplitudeWidth).toFixed(1)),
    [COUNT]: Math.round(w),
  }));
})();

// Plot: reads only data and the constants above
// Imprint sequential ramp for filled cells (fields stops of the active theme), sampled by the value's share 0..1
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) =>
        Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f)
          .toString(16)
          .padStart(2, "0"),
      )
      .join("")
  );
};
const meanCenters = [...new Set(data.map((d) => d[MEAN]))].sort((a, b) => a - b);
const amplitudeCenters = [...new Set(data.map((d) => d[AMPLITUDE]))].sort((a, b) => a - b);
// Bin width = the smallest step between neighbouring bin centres
const meanBin = Math.min(...meanCenters.slice(1).map((v, i) => v - meanCenters[i]));
const amplitudeBin = Math.min(...amplitudeCenters.slice(1).map((v, i) => v - amplitudeCenters[i]));

const counted = data.filter((d) => d[COUNT] > 0);
const empty = data.filter((d) => !(d[COUNT] > 0));
const countMin = Math.min(...counted.map((d) => d[COUNT]));
const countMax = Math.max(...counted.map((d) => d[COUNT]));
const totalCycles = counted.reduce((s, d) => s + d[COUNT], 0);
const peak = counted.filter((d) => d[COUNT] === countMax).slice(0, 1);

const toPoint = (d: (typeof data)[number], i: number) => ({
  id: i,
  x: d[MEAN],
  y: d[AMPLITUDE],
  z: Math.log(d[COUNT]),
});

const TITLE = "heatmap-rainflow · javascript · muix · anyplot.ai";
const SUBTITLE = `${totalCycles.toLocaleString("en-US")} counted cycles in ${meanCenters.length} × ${amplitudeCenters.length} bins · empty bins left unfilled · outlined: peak bin, ${countMax.toLocaleString("en-US")} cycles`;
const HEADER_H = 82;
const LEGEND_W = 130;
const CELL_GAP = 2; // px between neighbouring cells
const MARGIN = { top: 16, right: 24, bottom: 16, left: 24 };
const Y_AXIS_W = 84;
const X_AXIS_H = 64;
const BAR_H = 400; // colour bar length in px
// Round counts labelled along the log colour bar
const COUNT_TICKS = [1, 2, 5, 10, 20, 50].filter((v) => v >= countMin && v <= countMax);
const tickShare = (v: number) => (Math.log(v) - Math.log(countMin)) / (Math.log(countMax) - Math.log(countMin));

// Scatter marker slot: each point becomes a square covering its bin, minus the gap.
// The series positions the points; only the glyph is swapped.
const { width: W, height: H } = window.ANYPLOT_SIZE;
const CELL_W = (W - LEGEND_W - MARGIN.left - MARGIN.right - Y_AXIS_W) / meanCenters.length - CELL_GAP;
const CELL_H = (H - HEADER_H - MARGIN.top - MARGIN.bottom - X_AXIS_H) / amplitudeCenters.length - CELL_GAP;

function BinMarker({ seriesId, x, y, color }: { seriesId: string; x: number; y: number; color: string }) {
  const isEmpty = seriesId === "empty";
  const isPeak = seriesId === "peak";
  return (
    <rect
      x={x - CELL_W / 2}
      y={y - CELL_H / 2}
      width={CELL_W}
      height={CELL_H}
      fill={isEmpty || isPeak ? "none" : color}
      stroke={isEmpty ? t.grid : isPeak ? t.pageBg : "none"}
      strokeWidth={isEmpty ? 1 : isPeak ? 3 : 0}
    />
  );
}

export default function Chart() {
  const chartH = H - HEADER_H;

  return (
    <Box sx={{ width: W, height: H, bgcolor: t.pageBg, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <Box sx={{ height: HEADER_H, pt: "16px", textAlign: "center", boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.3 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, lineHeight: 1.5 }}>{SUBTITLE}</Typography>
      </Box>
      <ChartsDataProvider
        width={W - LEGEND_W}
        height={chartH}
        skipAnimation
        margin={MARGIN}
        series={[
          { type: "scatter", id: "empty", data: empty.map(toPoint).map((p) => ({ ...p, z: 0 })), markerSize: 1 },
          { type: "scatter", id: "counted", data: counted.map(toPoint), markerSize: 1 },
          { type: "scatter", id: "peak", data: peak.map(toPoint), markerSize: 1 },
        ]}
        xAxis={[
          {
            scaleType: "linear",
            min: meanCenters[0] - meanBin / 2,
            max: meanCenters[meanCenters.length - 1] + meanBin / 2,
            height: X_AXIS_H,
            label: MEAN,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: amplitudeCenters[0] - amplitudeBin / 2,
            max: amplitudeCenters[amplitudeCenters.length - 1] + amplitudeBin / 2,
            width: Y_AXIS_W,
            label: AMPLITUDE,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        // Log colour scale: rainflow matrices are heavily right-skewed
        zAxis={[
          {
            colorMap: {
              type: "continuous",
              min: Math.log(countMin),
              max: Math.log(countMax),
              color: (v: number) => rampAt(t.seqFields, v),
            },
          },
        ]}
      >
        <ChartsWrapper
          legendPosition={{ vertical: "middle", horizontal: "end" }}
          legendDirection="vertical"
          sx={{ width: W, height: chartH }}
        >
          <Box
            sx={{
              gridArea: "legend",
              width: LEGEND_W,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
            }}
          >
            <Typography sx={{ color: t.ink, fontSize: 15, mb: "10px", textAlign: "center", lineHeight: 1.3 }}>
              {COUNT}
              <br />
              (log scale)
            </Typography>
            <Box sx={{ position: "relative", width: LEGEND_W, height: BAR_H }}>
              <ContinuousColorLegend
                direction="vertical"
                thickness={20}
                labelPosition="end"
                minLabel=""
                maxLabel=""
                sx={{ position: "absolute", left: 20, top: 0, height: BAR_H, width: 24 }}
              />
              {COUNT_TICKS.map((v) => (
                <Typography
                  key={v}
                  sx={{
                    position: "absolute",
                    left: 52,
                    bottom: `calc(${tickShare(v) * 100}% - 6px)`, // the gradient sits 6 px below the box top
                    transform: "translateY(50%)",
                    color: t.inkSoft,
                    fontSize: 14,
                    lineHeight: 1,
                  }}
                >
                  {v.toLocaleString("en-US")}
                </Typography>
              ))}
            </Box>
          </Box>
          <ChartsSurface>
            <ScatterPlot slots={{ marker: BinMarker }} />
            <ChartsXAxis />
            <ChartsYAxis />
          </ChartsSurface>
        </ChartsWrapper>
      </ChartsDataProvider>
    </Box>
  );
}
