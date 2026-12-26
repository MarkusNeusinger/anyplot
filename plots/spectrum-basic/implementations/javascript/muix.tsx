// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot, AreaPlot } from "@mui/x-charts/LineChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { ChartsAxisHighlight } from "@mui/x-charts/ChartsAxisHighlight";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const PEAK_PROMINENCE_DB = 15; // a local maximum counts as a dominant peak this far above the median level
const MAX_PEAK_LABELS = 5;
const Y_HEADROOM_DB = 10; // room above the highest peak for its label
const FREQ_STEP_HZ = 100; // vertical gridlines
const LEVEL_STEP_DB = 10; // horizontal gridlines

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const LEVEL = "Level (dBFS)"; // role: amplitude

// Data: replace this block with your own records, one object per row
// Magnitude spectrum of a plucked low E guitar string: 15 harmonics of 82.4 Hz falling from
// -15 to -62 dBFS over a noise floor that sinks toward -90 dBFS, in 1 Hz bins from 0 to 1,500 Hz
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (Math.imul(seed, 1103515245) + 12345) | 0;
    return (seed >>> 0) / 4294967296;
  };
  const harmonics = Array.from({ length: 15 }, (_, i) => ({
    freq: 82.4 * (i + 1),
    levelDb: -15 - 47 * (i / 14) ** 1.5,
  }));
  return Array.from({ length: 1501 }, (_, f) => {
    const floorDb = -68 - 22 * (f / 1500) + (rand() - 0.5) * 3;
    const peakDb = Math.max(-200, ...harmonics.map((h) => h.levelDb - 4 * ((f - h.freq) / 1.5) ** 2));
    const powerDb = 10 * Math.log10(10 ** (floorDb / 10) + 10 ** (peakDb / 10));
    return { [FREQUENCY]: f, [LEVEL]: Math.round(powerDb * 10) / 10 };
  });
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FREQUENCY] != null && d[LEVEL] != null).sort((a, b) => a[FREQUENCY] - b[FREQUENCY]);
const freqs = rows.map((d) => d[FREQUENCY]);
const levels = rows.map((d) => d[LEVEL]);

const median = [...levels].sort((a, b) => a - b)[Math.floor(levels.length / 2)];
const peaks = rows
  .filter(
    (d, i) =>
      i > 0 &&
      i < rows.length - 1 &&
      d[LEVEL] > levels[i - 1] &&
      d[LEVEL] >= levels[i + 1] &&
      d[LEVEL] - median >= PEAK_PROMINENCE_DB,
  )
  .sort((a, b) => b[LEVEL] - a[LEVEL])
  .slice(0, MAX_PEAK_LABELS);

const yMin = Math.floor(Math.min(...levels) / LEVEL_STEP_DB) * LEVEL_STEP_DB;
const yMax = Math.ceil(Math.max(...levels) / LEVEL_STEP_DB) * LEVEL_STEP_DB + Y_HEADROOM_DB;
const xMin = Math.min(...freqs);
const xMax = Math.max(...freqs);
const steps = (lo: number, hi: number, step: number) =>
  Array.from({ length: Math.floor((hi - lo) / step) + 1 }, (_, i) => lo + i * step);
const xTicks = steps(Math.ceil(xMin / FREQ_STEP_HZ) * FREQ_STEP_HZ, xMax, FREQ_STEP_HZ);
const yTicks = steps(yMin, yMax, LEVEL_STEP_DB);
const peakLabels = peaks.map((p) => `${p[FREQUENCY]} Hz`);

const TITLE = "spectrum-basic · javascript · muix · anyplot.ai";
const SUBTITLE = "Plucked low E guitar string";
const HEADER_H = 80;
const LABEL_CHAR_W = 8.6;

function PeakMarkers() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g>
      {peaks.map((p, i) => {
        const cx = xScale(p[FREQUENCY]);
        const cy = yScale(p[LEVEL]);
        const w = peakLabels[i].length * LABEL_CHAR_W + 10;
        return (
          <g key={p[FREQUENCY]}>
            <circle cx={cx} cy={cy} r={6} fill={t.palette[0]} stroke={t.pageBg} strokeWidth={2} />
            <rect x={cx - w / 2} y={cy - 36} width={w} height={22} fill={t.pageBg} />
            <text x={cx} y={cy - 20} textAnchor="middle" fontSize={14} fontWeight={600} fill={t.ink}>
              {peakLabels[i]}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <div style={{ width, height, background: t.pageBg, display: "flex", flexDirection: "column" }}>
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          gap: 8,
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
      </div>
      <ChartsContainer
        width={width}
        height={height - HEADER_H}
        margin={{ top: 12, right: 40, bottom: 12, left: 24 }}
        skipAnimation
        series={[
          {
            type: "line",
            id: "spectrum",
            data: levels,
            label: LEVEL,
            color: t.palette[0],
            showMark: false,
            curve: "linear",
            area: true,
            baseline: "min",
            valueFormatter: (v) => (v == null ? "" : `${v.toFixed(1).replace("-", "−")} dBFS`),
          },
        ]}
        xAxis={[
          {
            data: freqs,
            scaleType: "linear",
            min: xMin,
            max: xMax,
            tickInterval: xTicks,
            valueFormatter: (v, context) => (context.location === "tooltip" ? `${v} Hz` : `${v}`),
            label: FREQUENCY,
            height: 62,
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            min: yMin,
            max: yMax,
            tickInterval: yTicks,
            label: LEVEL,
            width: 76,
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        sx={{
          "& .MuiLineChart-line": { strokeWidth: 2.5 },
          "& .MuiLineChart-area": { fillOpacity: 0.12 },
          "& .MuiChartsGrid-line": { stroke: t.grid },
        }}
      >
        <ChartsGrid horizontal vertical />
        <AreaPlot skipAnimation />
        <LinePlot skipAnimation />
        <PeakMarkers />
        <ChartsAxisHighlight x="line" />
        <ChartsXAxis />
        <ChartsYAxis />
        <ChartsTooltip />
      </ChartsContainer>
    </div>
  );
}
