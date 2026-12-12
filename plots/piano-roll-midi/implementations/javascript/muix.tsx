// anyplot.ai
// piano-roll-midi: MIDI Piano Roll Visualization
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { BarPlot } from "@mui/x-charts/BarChart";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { Box, Typography } from "@mui/material";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "piano-roll-midi · javascript · muix · anyplot.ai";
const BEATS_PER_MEASURE = 4;
const PITCH_PAD_SHARE = 0.08;
const MIN_PITCH_PAD_SEMITONES = 2;
const BEAT_PAD_SHARE = 0.012;
const TIME_AXIS_TITLE = "Time (measures)";
const PITCH_AXIS_TITLE = "Pitch (note)";
const NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const BLACK_SEMITONES = [1, 3, 6, 8, 10];

// Columns: set these to your data's column names
const START = "Onset (beats)"; // role: start
const DURATION = "Duration (beats)"; // role: duration
const PITCH = "Pitch (MIDI note)"; // role: pitch
const VELOCITY = "Velocity"; // role: velocity

// Data: replace this block with your own records
const data: Array<Record<string, number>> = [
  // Measure 1 (C major)
  { [START]: 0, [DURATION]: 4, [PITCH]: 48, [VELOCITY]: 78 },
  { [START]: 0, [DURATION]: 2, [PITCH]: 60, [VELOCITY]: 58 },
  { [START]: 0, [DURATION]: 2, [PITCH]: 64, [VELOCITY]: 58 },
  { [START]: 0, [DURATION]: 2, [PITCH]: 67, [VELOCITY]: 58 },
  { [START]: 2, [DURATION]: 2, [PITCH]: 60, [VELOCITY]: 64 },
  { [START]: 2, [DURATION]: 2, [PITCH]: 64, [VELOCITY]: 64 },
  { [START]: 2, [DURATION]: 2, [PITCH]: 67, [VELOCITY]: 64 },
  { [START]: 0, [DURATION]: 1, [PITCH]: 72, [VELOCITY]: 88 },
  { [START]: 1, [DURATION]: 1, [PITCH]: 74, [VELOCITY]: 82 },
  { [START]: 2, [DURATION]: 0.5, [PITCH]: 72, [VELOCITY]: 88 },
  { [START]: 2.5, [DURATION]: 0.5, [PITCH]: 71, [VELOCITY]: 82 },
  { [START]: 3, [DURATION]: 1, [PITCH]: 69, [VELOCITY]: 88 },

  // Measure 2 (C major)
  { [START]: 4, [DURATION]: 4, [PITCH]: 48, [VELOCITY]: 81 },
  { [START]: 4, [DURATION]: 2, [PITCH]: 60, [VELOCITY]: 60 },
  { [START]: 4, [DURATION]: 2, [PITCH]: 64, [VELOCITY]: 60 },
  { [START]: 4, [DURATION]: 2, [PITCH]: 67, [VELOCITY]: 60 },
  { [START]: 6, [DURATION]: 2, [PITCH]: 60, [VELOCITY]: 66 },
  { [START]: 6, [DURATION]: 2, [PITCH]: 64, [VELOCITY]: 66 },
  { [START]: 6, [DURATION]: 2, [PITCH]: 67, [VELOCITY]: 66 },
  { [START]: 4, [DURATION]: 1, [PITCH]: 72, [VELOCITY]: 91 },
  { [START]: 5, [DURATION]: 1, [PITCH]: 74, [VELOCITY]: 85 },
  { [START]: 6, [DURATION]: 0.5, [PITCH]: 72, [VELOCITY]: 91 },
  { [START]: 6.5, [DURATION]: 0.5, [PITCH]: 71, [VELOCITY]: 85 },
  { [START]: 7, [DURATION]: 1, [PITCH]: 69, [VELOCITY]: 91 },

  // Measure 3 (A minor)
  { [START]: 8, [DURATION]: 4, [PITCH]: 45, [VELOCITY]: 84 },
  { [START]: 8, [DURATION]: 2, [PITCH]: 57, [VELOCITY]: 62 },
  { [START]: 8, [DURATION]: 2, [PITCH]: 60, [VELOCITY]: 62 },
  { [START]: 8, [DURATION]: 2, [PITCH]: 64, [VELOCITY]: 62 },
  { [START]: 10, [DURATION]: 2, [PITCH]: 57, [VELOCITY]: 68 },
  { [START]: 10, [DURATION]: 2, [PITCH]: 60, [VELOCITY]: 68 },
  { [START]: 10, [DURATION]: 2, [PITCH]: 64, [VELOCITY]: 68 },
  { [START]: 8, [DURATION]: 1, [PITCH]: 69, [VELOCITY]: 94 },
  { [START]: 9, [DURATION]: 1, [PITCH]: 71, [VELOCITY]: 88 },
  { [START]: 10, [DURATION]: 0.5, [PITCH]: 69, [VELOCITY]: 94 },
  { [START]: 10.5, [DURATION]: 0.5, [PITCH]: 67, [VELOCITY]: 88 },
  { [START]: 11, [DURATION]: 1, [PITCH]: 65, [VELOCITY]: 94 },

  // Measure 4 (A minor)
  { [START]: 12, [DURATION]: 4, [PITCH]: 45, [VELOCITY]: 87 },
  { [START]: 12, [DURATION]: 2, [PITCH]: 57, [VELOCITY]: 64 },
  { [START]: 12, [DURATION]: 2, [PITCH]: 60, [VELOCITY]: 64 },
  { [START]: 12, [DURATION]: 2, [PITCH]: 64, [VELOCITY]: 64 },
  { [START]: 14, [DURATION]: 2, [PITCH]: 57, [VELOCITY]: 70 },
  { [START]: 14, [DURATION]: 2, [PITCH]: 60, [VELOCITY]: 70 },
  { [START]: 14, [DURATION]: 2, [PITCH]: 64, [VELOCITY]: 70 },
  { [START]: 12, [DURATION]: 1, [PITCH]: 69, [VELOCITY]: 97 },
  { [START]: 13, [DURATION]: 1, [PITCH]: 71, [VELOCITY]: 91 },
  { [START]: 14, [DURATION]: 0.5, [PITCH]: 69, [VELOCITY]: 97 },
  { [START]: 14.5, [DURATION]: 0.5, [PITCH]: 67, [VELOCITY]: 91 },
  { [START]: 15, [DURATION]: 1, [PITCH]: 65, [VELOCITY]: 97 },

  // Measure 5 (F major)
  { [START]: 16, [DURATION]: 4, [PITCH]: 53, [VELOCITY]: 90 },
  { [START]: 16, [DURATION]: 2, [PITCH]: 65, [VELOCITY]: 66 },
  { [START]: 16, [DURATION]: 2, [PITCH]: 69, [VELOCITY]: 66 },
  { [START]: 16, [DURATION]: 2, [PITCH]: 72, [VELOCITY]: 66 },
  { [START]: 18, [DURATION]: 2, [PITCH]: 65, [VELOCITY]: 72 },
  { [START]: 18, [DURATION]: 2, [PITCH]: 69, [VELOCITY]: 72 },
  { [START]: 18, [DURATION]: 2, [PITCH]: 72, [VELOCITY]: 72 },
  { [START]: 16, [DURATION]: 1, [PITCH]: 74, [VELOCITY]: 100 },
  { [START]: 17, [DURATION]: 1, [PITCH]: 76, [VELOCITY]: 94 },
  { [START]: 18, [DURATION]: 0.5, [PITCH]: 74, [VELOCITY]: 100 },
  { [START]: 18.5, [DURATION]: 0.5, [PITCH]: 74, [VELOCITY]: 94 },
  { [START]: 19, [DURATION]: 1, [PITCH]: 71, [VELOCITY]: 100 },

  // Measure 6 (F major)
  { [START]: 20, [DURATION]: 4, [PITCH]: 53, [VELOCITY]: 93 },
  { [START]: 20, [DURATION]: 2, [PITCH]: 65, [VELOCITY]: 68 },
  { [START]: 20, [DURATION]: 2, [PITCH]: 69, [VELOCITY]: 68 },
  { [START]: 20, [DURATION]: 2, [PITCH]: 72, [VELOCITY]: 68 },
  { [START]: 22, [DURATION]: 2, [PITCH]: 65, [VELOCITY]: 74 },
  { [START]: 22, [DURATION]: 2, [PITCH]: 69, [VELOCITY]: 74 },
  { [START]: 22, [DURATION]: 2, [PITCH]: 72, [VELOCITY]: 74 },
  { [START]: 20, [DURATION]: 1, [PITCH]: 74, [VELOCITY]: 103 },
  { [START]: 21, [DURATION]: 1, [PITCH]: 76, [VELOCITY]: 97 },
  { [START]: 22, [DURATION]: 0.5, [PITCH]: 74, [VELOCITY]: 103 },
  { [START]: 22.5, [DURATION]: 0.5, [PITCH]: 74, [VELOCITY]: 97 },
  { [START]: 23, [DURATION]: 1, [PITCH]: 71, [VELOCITY]: 103 },

  // Measure 7 (G major)
  { [START]: 24, [DURATION]: 4, [PITCH]: 55, [VELOCITY]: 96 },
  { [START]: 24, [DURATION]: 2, [PITCH]: 67, [VELOCITY]: 70 },
  { [START]: 24, [DURATION]: 2, [PITCH]: 71, [VELOCITY]: 70 },
  { [START]: 24, [DURATION]: 2, [PITCH]: 74, [VELOCITY]: 70 },
  { [START]: 26, [DURATION]: 2, [PITCH]: 67, [VELOCITY]: 76 },
  { [START]: 26, [DURATION]: 2, [PITCH]: 71, [VELOCITY]: 76 },
  { [START]: 26, [DURATION]: 2, [PITCH]: 74, [VELOCITY]: 76 },
  { [START]: 24, [DURATION]: 1, [PITCH]: 76, [VELOCITY]: 106 },
  { [START]: 25, [DURATION]: 1, [PITCH]: 77, [VELOCITY]: 100 },
  { [START]: 26, [DURATION]: 0.5, [PITCH]: 76, [VELOCITY]: 106 },
  { [START]: 26.5, [DURATION]: 0.5, [PITCH]: 69, [VELOCITY]: 100 },
  { [START]: 27, [DURATION]: 1, [PITCH]: 72, [VELOCITY]: 106 },

  // Measure 8 (G major)
  { [START]: 28, [DURATION]: 4, [PITCH]: 55, [VELOCITY]: 99 },
  { [START]: 28, [DURATION]: 2, [PITCH]: 67, [VELOCITY]: 72 },
  { [START]: 28, [DURATION]: 2, [PITCH]: 71, [VELOCITY]: 72 },
  { [START]: 28, [DURATION]: 2, [PITCH]: 74, [VELOCITY]: 72 },
  { [START]: 30, [DURATION]: 2, [PITCH]: 67, [VELOCITY]: 78 },
  { [START]: 30, [DURATION]: 2, [PITCH]: 71, [VELOCITY]: 78 },
  { [START]: 30, [DURATION]: 2, [PITCH]: 74, [VELOCITY]: 78 },
  { [START]: 28, [DURATION]: 1, [PITCH]: 76, [VELOCITY]: 109 },
  { [START]: 29, [DURATION]: 1, [PITCH]: 77, [VELOCITY]: 103 },
  { [START]: 30, [DURATION]: 0.5, [PITCH]: 76, [VELOCITY]: 109 },
  { [START]: 30.5, [DURATION]: 0.5, [PITCH]: 69, [VELOCITY]: 103 },
  { [START]: 31, [DURATION]: 1, [PITCH]: 72, [VELOCITY]: 109 },
];

// Plot: reads only data and the constants above
const notes = data.filter((n) =>
  [START, DURATION, PITCH, VELOCITY].every((k) => Number.isFinite(n[k])),
);
const pitches = notes.map((n) => n[PITCH]);
const velocities = notes.map((n) => n[VELOCITY]);
const endBeats = notes.map((n) => n[START] + n[DURATION]);
const totalBeats = Math.max(...endBeats);
const measures = Math.ceil(totalBeats / BEATS_PER_MEASURE);

const minPitch = Math.min(...pitches);
const maxPitch = Math.max(...pitches);
const pitchPad = Math.max(
  MIN_PITCH_PAD_SEMITONES,
  Math.round((maxPitch - minPitch) * PITCH_PAD_SHARE),
);
const pitchAxisMin = minPitch - pitchPad;
const pitchAxisMax = maxPitch + pitchPad;

const velocityMin = Math.min(...velocities);
const velocityMax = Math.max(...velocities);
const velocitySpan = velocityMax - velocityMin;

const beatPad = totalBeats * BEAT_PAD_SHARE;
const measureTicks = Array.from({ length: measures }, (_, i) => i * BEATS_PER_MEASURE);
const whiteKeyTicks: number[] = [];
const blackKeyPitches: number[] = [];
const noteNameByPitch: Record<number, string> = {};

for (let p = Math.ceil(pitchAxisMin); p <= Math.floor(pitchAxisMax); p += 1) {
  const semitone = ((p % 12) + 12) % 12;
  noteNameByPitch[p] = `${NOTE_NAMES[semitone]}${Math.floor(p / 12) - 1}`;
  if (BLACK_SEMITONES.includes(semitone)) blackKeyPitches.push(p);
  else whiteKeyTicks.push(p);
}

// Imprint sequential ramp (marks stops of the active theme), sampled at a 0..1 share
const rampAt = (stops: [number, string][], v: number) => {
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

const noteFills = notes.map((row) => rampAt(t.seqMarks, (row[VELOCITY] - velocityMin) / velocitySpan));
const rampGradient = `linear-gradient(to right, ${t.seqMarks.map(([p, c]: [number, string]) => `${c} ${p * 100}%`).join(", ")})`;

const beats = Array.from({ length: totalBeats + 1 }, (_, b) => b);
const pitchRows = Array.from({ length: pitchAxisMax - pitchAxisMin + 1 }, (_, i) => pitchAxisMax - i);
const rowIndex = new Map(pitchRows.map((p, i) => [p, i]));

// Each note is a stacked bar segment behind a transparent offset segment (the gap since the
// previous note of its row); one series per note carries its velocity colour.
const notesByRow = new Map<number, number[]>();
notes.forEach((n, i) => {
  const row = notesByRow.get(n[PITCH]) ?? [];
  row.push(i);
  notesByRow.set(n[PITCH], row);
});
notesByRow.forEach((row) => row.sort((a, b) => notes[a][START] - notes[b][START]));
const maxNotesInRow = Math.max(...[...notesByRow.values()].map((r) => r.length));

const rowSeries = (fill: (rowNotes: number[]) => number | null) =>
  pitchRows.map((p) => fill(notesByRow.get(p) ?? []));

const noteSeries: any[] = [];
for (let k = 0; k < maxNotesInRow; k += 1) {
  noteSeries.push({
    id: `gap-${k}`,
    type: "bar",
    stack: "notes",
    layout: "horizontal",
    xAxisId: "beats",
    yAxisId: "pitch",
    color: "transparent",
    data: rowSeries((r) => {
      if (r.length <= k) return null;
      const prevEnd = k === 0 ? 0 : notes[r[k - 1]][START] + notes[r[k - 1]][DURATION];
      return notes[r[k]][START] - prevEnd;
    }),
  });
  notesByRow.forEach((r, p) => {
    if (r.length <= k) return;
    const i = r[k];
    noteSeries.push({
      id: `note-${i}`,
      type: "bar",
      stack: "notes",
      layout: "horizontal",
      xAxisId: "beats",
      yAxisId: "pitch",
      color: noteFills[i],
      data: pitchRows.map((q) => (q === p ? notes[i][DURATION] : null)),
    });
  });
}

// Keyboard pattern: a full-width, full-row bar behind the notes for every black-key pitch
const shadeSeries = {
  id: "black-keys",
  type: "bar",
  layout: "horizontal",
  xAxisId: "shade",
  yAxisId: "shade",
  color: t.ink,
  data: pitchRows.map((p) => (blackKeyPitches.includes(p) ? totalBeats + 2 * beatPad : null)),
};

export default function Chart() {
  const size = window.ANYPLOT_SIZE;
  const padding = { top: 24, right: 28, bottom: 20, left: 28 };
  const titleBlockHeight = 46;
  const chartWidth = size.width - padding.left - padding.right;
  const chartHeight = size.height - padding.top - padding.bottom - titleBlockHeight;

  return (
    <Box
      sx={{
        width: size.width,
        height: size.height,
        backgroundColor: t.pageBg,
        boxSizing: "border-box",
        padding: `${padding.top}px ${padding.right}px ${padding.bottom}px ${padding.left}px`,
        display: "flex",
        flexDirection: "column",
      }}
    >
      <Box
        sx={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          mb: "14px",
          height: "32px",
        }}
      >
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1 }}>
          {TITLE}
        </Typography>
        <Box sx={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <Typography sx={{ fontSize: 14, color: t.inkSoft, lineHeight: 1 }}>
            {`${VELOCITY}: Soft (${velocityMin})`}
          </Typography>
          <Box
            sx={{
              width: 180,
              height: 12,
              borderRadius: "4px",
              background: rampGradient,
              border: `1px solid ${t.grid}`,
            }}
          />
          <Typography sx={{ fontSize: 14, color: t.inkSoft, lineHeight: 1 }}>
            {`Loud (${velocityMax})`}
          </Typography>
        </Box>
      </Box>
      <ChartsContainer
        width={chartWidth}
        height={chartHeight}
        series={[shadeSeries, ...noteSeries]}
        margin={{ left: 16, right: 24, top: 18, bottom: 12 }}
        xAxis={[
          {
            id: "beats",
            scaleType: "linear",
            min: -beatPad,
            max: totalBeats + beatPad,
            height: 54,
            tickInterval: beats,
            tickLabelInterval: (beat: number) => beat % BEATS_PER_MEASURE === 0,
            valueFormatter: (beat: number) => `M${Math.round(beat / BEATS_PER_MEASURE) + 1}`,
            label: TIME_AXIS_TITLE,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 15, fill: t.ink },
          },
          {
            id: "shade",
            scaleType: "linear",
            min: -beatPad,
            max: totalBeats + beatPad,
            position: "none",
          },
        ]}
        yAxis={[
          {
            id: "pitch",
            scaleType: "band",
            data: pitchRows,
            categoryGapRatio: 0.28,
            barGapRatio: -1,
            width: 68,
            tickLabelInterval: (pitch: number) => !blackKeyPitches.includes(pitch),
            valueFormatter: (pitch: number) => noteNameByPitch[pitch],
            label: PITCH_AXIS_TITLE,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 15, fill: t.ink },
          },
          {
            id: "shade",
            scaleType: "band",
            data: pitchRows,
            categoryGapRatio: 0,
            barGapRatio: -1,
            position: "none",
          },
        ]}
        disableAxisListener
        skipAnimation
        sx={{
          "& .MuiChartsGrid-verticalLine": { stroke: t.grid, strokeWidth: 1 },
          '& [data-series="black-keys"] .MuiBarChart-element': { fillOpacity: 0.05 },
          '& [data-series^="note-"] .MuiBarChart-element': { stroke: t.pageBg, strokeWidth: 1 },
        }}
      >
        <ChartsGrid vertical />
        {measureTicks.map((m) => (
          <ChartsReferenceLine
            key={`measure-${m}`}
            x={m}
            axisId="beats"
            lineStyle={{ stroke: t.ink, strokeOpacity: 0.28, strokeWidth: 1.5 }}
          />
        ))}
        <BarPlot borderRadius={3} skipAnimation />
        <ChartsYAxis axisId="pitch" />
        <ChartsXAxis axisId="beats" />
      </ChartsContainer>
    </Box>
  );
}
