// anyplot.ai
// eye-diagram-basic: Signal Integrity Eye Diagram
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Imprint sequential ramp (fields stops: colored cells fill the plot), sampled at a 0..1 share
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
const TIME_BINS = 100; // density cells across the time window
const VOLTAGE_BINS = 56; // density cells across the voltage range
const DENSITY_LABEL = "Traces per cell (log scale)";
const TITLE = "eye-diagram-basic · javascript · muix · anyplot.ai";
const LEGEND_TICKS = [3, 10, 30]; // round trace counts labelled along the log color bar
const TITLE_H = 84;
const LEGEND_W = 150;

// Columns: set these to your data's column names
const TIME = "Time (UI)"; // role: time
const VOLTAGE = "Voltage (V)"; // role: voltage
const TRACE = "Trace"; // role: trace_id

// Data: replace this block with your own records, one object per row
// 300 overlaid 2-UI windows of a simulated NRZ bit stream, bit edges at 0, 1 and 2 UI: sigmoid band-limited edges,
// Gaussian timing jitter (sigma 3 % of a UI) and additive noise (sigma 5 % of the 1 V swing)
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return state / 0x100000000;
  };
  const randn = () => {
    const u = rand() || 1e-10;
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rand());
  };
  const edge = (x: number) => 1 / (1 + Math.exp(-12 * x));
  const rows: { [TIME]: number; [VOLTAGE]: number; [TRACE]: number }[] = [];
  for (let trace = 1; trace <= 300; trace++) {
    const b0 = rand() > 0.5 ? 1 : 0;
    const b1 = rand() > 0.5 ? 1 : 0;
    const b2 = rand() > 0.5 ? 1 : 0;
    const b3 = rand() > 0.5 ? 1 : 0;
    const j0 = randn() * 0.03;
    const j1 = randn() * 0.03;
    const j2 = randn() * 0.03;
    for (let s = 0; s < 200; s++) {
      const time = (s / 199) * 2;
      const voltage =
        b0 +
        (b1 - b0) * edge(time - j0) +
        (b2 - b1) * edge(time - 1 - j1) +
        (b3 - b2) * edge(time - 2 - j2) +
        randn() * 0.05;
      rows.push({ [TIME]: time, [VOLTAGE]: voltage, [TRACE]: trace });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const samples = data.filter((d) => Number.isFinite(d[TIME]) && Number.isFinite(d[VOLTAGE]));
const timeMin = samples.reduce((m, d) => Math.min(m, d[TIME]), Infinity);
const timeMax = samples.reduce((m, d) => Math.max(m, d[TIME]), -Infinity);
const voltageMin = samples.reduce((m, d) => Math.min(m, d[VOLTAGE]), Infinity);
const voltageMax = samples.reduce((m, d) => Math.max(m, d[VOLTAGE]), -Infinity);
const timeStep = (timeMax - timeMin) / TIME_BINS;
const voltageStep = (voltageMax - voltageMin) / VOLTAGE_BINS;

// Trace density: the number of distinct traces that pass through each time × voltage cell
const tracesByCell = new Map<number, Set<number>>();
samples.forEach((d) => {
  const ti = Math.min(Math.floor((d[TIME] - timeMin) / timeStep), TIME_BINS - 1);
  const vi = Math.min(Math.floor((d[VOLTAGE] - voltageMin) / voltageStep), VOLTAGE_BINS - 1);
  const key = ti * VOLTAGE_BINS + vi;
  const traces = tracesByCell.get(key) ?? new Set<number>();
  traces.add(d[TRACE]);
  tracesByCell.set(key, traces);
});
const cells = [...tracesByCell].map(([key, traces]) => {
  const ti = Math.floor(key / VOLTAGE_BINS);
  const vi = key % VOLTAGE_BINS;
  return {
    id: key,
    x: timeMin + (ti + 0.5) * timeStep,
    y: voltageMin + (vi + 0.5) * voltageStep,
    colorValue: Math.log(traces.size),
  };
});
const logCountMax = Math.max(...cells.map((c) => c.colorValue));
const traceCount = new Set(samples.map((d) => d[TRACE])).size;
const subtitle = `${traceCount} overlaid traces · ${Math.round(samples.length / traceCount)} samples per trace · ${TIME_BINS} × ${VOLTAGE_BINS} density cells`;

// Square density marker: each scatter point is one cell, sized from the chart's own axis scales
function CellMarker({ x, y, color }: { x: number; y: number; color: string }) {
  const xScale = useXScale() as unknown as (v: number) => number;
  const yScale = useYScale() as unknown as (v: number) => number;
  const w = Math.abs(xScale(timeStep) - xScale(0)) + 0.5;
  const h = Math.abs(yScale(voltageStep) - yScale(0)) + 0.5;
  return <rect x={x - w / 2} y={y - h / 2} width={w} height={h} fill={color} />;
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <Box sx={{ width, height, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, pt: "20px", textAlign: "center", boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, mt: "6px" }}>{subtitle}</Typography>
      </Box>
      <ChartsDataProvider
        width={width - LEGEND_W}
        height={height - TITLE_H}
        series={[{ type: "scatter", id: "density", data: cells, markerSize: 6 }]}
        skipAnimation
        margin={{ top: 12, right: 24, bottom: 20, left: 24 }}
        xAxis={[
          {
            scaleType: "linear",
            min: timeMin,
            max: timeMax,
            label: TIME,
            height: 68,
            tickNumber: 9,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: voltageMin,
            max: voltageMax,
            label: VOLTAGE,
            width: 56,
            tickNumber: 8,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        zAxis={[
          {
            colorMap: { type: "continuous", min: 0, max: logCountMax, color: (v: number) => rampAt(t.seqFields, v) },
          },
        ]}
      >
        <ChartsWrapper
          legendPosition={{ vertical: "middle", horizontal: "end" }}
          legendDirection="vertical"
          sx={{ width, height: height - TITLE_H }}
        >
          <Box
            sx={{
              gridArea: "legend",
              width: LEGEND_W,
              height: 460,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
            }}
          >
            <Typography sx={{ fontSize: 15, color: t.ink, textAlign: "center", lineHeight: 1.3, maxWidth: 120, mb: "10px" }}>
              {DENSITY_LABEL}
            </Typography>
            <Box sx={{ position: "relative", flex: 1, width: "100%", display: "flex", justifyContent: "center" }}>
              <ContinuousColorLegend
                direction="vertical"
                thickness={20}
                labelPosition="end"
                minLabel={({ value }) => String(Math.round(Math.exp(Number(value))))}
                maxLabel={({ value }) => String(Math.round(Math.exp(Number(value))))}
                sx={{ height: "100%", color: t.inkSoft, fontSize: 14 }}
              />
              {LEGEND_TICKS.filter((v) => Math.log(v) < logCountMax).map((v) => (
                <Typography
                  key={v}
                  sx={{
                    position: "absolute",
                    left: "calc(50% + 14px)",
                    top: `${(1 - Math.log(v) / logCountMax) * 100}%`,
                    transform: "translateY(-50%)",
                    fontSize: 14,
                    color: t.inkSoft,
                  }}
                >
                  {v}
                </Typography>
              ))}
            </Box>
          </Box>
          <ChartsSurface
            sx={{
              "& .MuiChartsAxis-line": { stroke: t.inkSoft },
              "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
            }}
          >
            <ScatterPlot slots={{ marker: CellMarker as never }} />
            <ChartsXAxis />
            <ChartsYAxis />
          </ChartsSurface>
        </ChartsWrapper>
      </ChartsDataProvider>
    </Box>
  );
}
