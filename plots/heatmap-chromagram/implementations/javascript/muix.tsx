// anyplot.ai
// heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { useDrawingArea, useXScale, useZColorScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const { width, height } = window.ANYPLOT_SIZE;
const TITLE = "heatmap-chromagram · javascript · muix · anyplot.ai";
const FONT = "Inter, system-ui, sans-serif";
const PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const LEGEND_W = 110;
const LEGEND_H = 520;

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: time
const PITCH_CLASS = "Pitch class"; // role: pitch_class
const ENERGY = "Energy"; // role: energy
const CHORD = "Chord";

// Data: replace this block with your own records
const N_FRAMES = 80;
const SEC_PER_FRAME = 0.05;

const CHORD_SECTIONS = [
  { label: "C major", pcs: [0, 4, 7], start: 0, end: 20 },
  { label: "G major", pcs: [7, 11, 2], start: 20, end: 40 },
  { label: "A minor", pcs: [9, 0, 4], start: 40, end: 60 },
  { label: "F major", pcs: [5, 9, 0], start: 60, end: 80 },
].map((c) => ({ ...c, overtones: c.pcs.map((p) => (p + 7) % 12) }));

let lcgState = 42 >>> 0;
const data: Record<string, string | number>[] = PITCH_CLASSES.flatMap((pitchName, pc) =>
  Array.from({ length: N_FRAMES }, (_, f) => {
    lcgState = (((lcgState * 1664525) >>> 0) + 1013904223) >>> 0;
    const randVal = lcgState / 0x100000000;
    const chord = CHORD_SECTIONS.find((c) => f >= c.start && f < c.end)!;
    const rawEnergy = chord.pcs.includes(pc)
      ? 0.65 + randVal * 0.3
      : chord.overtones.includes(pc)
        ? 0.22 + randVal * 0.18
        : randVal * 0.16;
    return {
      [TIME]: Number((f * SEC_PER_FRAME).toFixed(3)),
      [PITCH_CLASS]: pitchName,
      [ENERGY]: Number(Math.min(1, rawEnergy).toFixed(4)),
      [CHORD]: chord.label,
    };
  }),
);

// Plot: reads only data and the constants above
const pitchOrder = Array.from(new Set(data.map((r) => String(r[PITCH_CLASS]))));
const pitchIndexMap = new Map<string, number>(pitchOrder.map((p, idx) => [p, idx]));
const uniqueTimes = Array.from(new Set(data.map((r) => Number(r[TIME])))).sort((a, b) => a - b);
const frameStepSec = uniqueTimes[1] - uniqueTimes[0];
const minTimeSec = uniqueTimes[0];
const maxTimeSec = uniqueTimes[uniqueTimes.length - 1] + frameStepSec;
const timeUnitMatch = TIME.match(/\(([^)]+)\)/);
const timeUnit = timeUnitMatch ? timeUnitMatch[1] : "";

const timeToChord = new Map<number, string>();
for (const r of data) {
  const tVal = Number(r[TIME]);
  if (!timeToChord.has(tVal)) {
    timeToChord.set(tVal, String(r[CHORD]));
  }
}

type ChordSpan = { label: string; startSec: number; endSec: number };
const chordSpans: ChordSpan[] = [];
for (const tVal of uniqueTimes) {
  const lbl = timeToChord.get(tVal)!;
  const last = chordSpans[chordSpans.length - 1];
  if (!last || last.label !== lbl) {
    chordSpans.push({ label: lbl, startSec: tVal, endSec: tVal + frameStepSec });
  } else {
    last.endSec = tVal + frameStepSec;
  }
}
const chordDividers = chordSpans.slice(1).map((c) => c.startSec);

const energies = data.map((r) => Number(r[ENERGY]));
const energyMin = Math.min(...energies);
const energyMax = Math.max(...energies);

// Imprint sequential ramp (fields stops): cells fill the plot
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

const cells = data.map((row, idx) => {
  const timeSec = Number(row[TIME]);
  const pcIdx = pitchIndexMap.get(String(row[PITCH_CLASS]))!;
  return {
    key: `${pcIdx}-${idx}`,
    pcIdx,
    timeSec,
    nextTimeSec: timeSec + frameStepSec,
    energy: Number(row[ENERGY]),
  };
});

function ChromagramLayer() {
  const { top, height: gH } = useDrawingArea();
  const xScale = useXScale() as (v: number) => number;
  const colorScale = useZColorScale() as (v: number) => string;

  const nRows = pitchOrder.length;
  const step = gH / nRows;

  return (
    <g>
      {cells.map((cell) => {
        const x0 = xScale(cell.timeSec);
        const x1 = xScale(cell.nextTimeSec);
        return (
          <rect
            key={cell.key}
            x={x0}
            y={top + (nRows - 1 - cell.pcIdx) * step}
            width={x1 - x0 + 0.5}
            height={step + 0.5}
            fill={colorScale(cell.energy)}
          />
        );
      })}

      {/* Chord-change vertical dividers */}
      {chordDividers.map((sec) => {
        const sx = xScale(sec);
        return (
          <line
            key={sec}
            x1={sx}
            y1={top}
            x2={sx}
            y2={top + gH}
            stroke={t.ink}
            strokeOpacity={0.45}
            strokeWidth={2.5}
          />
        );
      })}

      {/* Chord section headers */}
      {chordSpans.map((c) => {
        const midSec = (c.startSec + c.endSec) / 2;
        return (
          <text
            key={`${c.label}-${c.startSec}`}
            x={xScale(midSec)}
            y={top - 12}
            textAnchor="middle"
            fontSize={14}
            fontWeight={600}
            fill={t.inkSoft}
            fontFamily={FONT}
          >
            {c.label}
          </text>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const chordProgressionText = chordSpans.map((c) => c.label).join(" → ");
  const subtitle = `${ENERGY} across ${pitchOrder.length} ${PITCH_CLASS}es · ${chordProgressionText} (${uniqueTimes.length} frames)`;

  return (
    <ChartsDataProvider
      width={width - LEGEND_W}
      height={height}
      series={[]}
      skipAnimation
      zAxis={[
        {
          colorMap: {
            type: "continuous",
            min: energyMin,
            max: energyMax,
            color: (v: number) => rampAt(t.seqFields, v),
          },
        },
      ]}
      xAxis={[
        {
          scaleType: "linear",
          min: minTimeSec,
          max: maxTimeSec,
          height: 56,
          label: TIME,
          valueFormatter: (v: number) => `${v.toFixed(1)}${timeUnit}`,
          tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
          labelStyle: { fontSize: 15, fill: t.ink, fontFamily: FONT },
        },
      ]}
      yAxis={[
        {
          scaleType: "band",
          data: [...pitchOrder].reverse(),
          width: 82,
          label: PITCH_CLASS,
          tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
          labelStyle: { fontSize: 15, fill: t.ink, fontFamily: FONT },
        },
      ]}
      margin={{ left: 20, right: 24, top: 112, bottom: 24 }}
    >
      <ChartsWrapper
        legendPosition={{ vertical: "middle", horizontal: "end" }}
        legendDirection="vertical"
        sx={{ width, height }}
      >
        <Box
          sx={{
            gridArea: "legend",
            width: LEGEND_W,
            height: LEGEND_H,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            fontFamily: FONT,
          }}
        >
          <Typography sx={{ color: t.ink, fontSize: 15, fontFamily: FONT, mb: "8px" }}>
            {ENERGY}
          </Typography>
          <ContinuousColorLegend
            direction="vertical"
            thickness={20}
            labelPosition="end"
            minLabel={({ value }) => Number(value).toFixed(1)}
            maxLabel={({ value }) => Number(value).toFixed(1)}
            sx={{ flex: 1, color: t.inkSoft, fontSize: 14, fontFamily: FONT }}
          />
        </Box>
        <ChartsSurface>
          <text
        x={width / 2}
        y={38}
        textAnchor="middle"
        fontSize={22}
        fontWeight={600}
        fill={t.ink}
        fontFamily={FONT}
      >
        {TITLE}
      </text>
      <text
        x={width / 2}
        y={64}
        textAnchor="middle"
        fontSize={15}
        fill={t.inkSoft}
        fontFamily={FONT}
      >
        {subtitle}
      </text>
          <ChromagramLayer />
          <ChartsXAxis />
          <ChartsYAxis />
        </ChartsSurface>
      </ChartsWrapper>
    </ChartsDataProvider>
  );
}
