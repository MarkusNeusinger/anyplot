// anyplot.ai
// heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { BAR_CHART_PLUGINS, BarPlot } from "@mui/x-charts/BarChart";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";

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
const uniqueTimes = Array.from(new Set(data.map((r) => Number(r[TIME])))).sort((a, b) => a - b);
const timeUnit = TIME.match(/\(([^)]+)\)/)?.[1] ?? "";
const energies = data.map((r) => r[ENERGY]).filter((v) => v != null).map(Number);
const energyMin = Math.min(...energies);
const energyMax = Math.max(...energies);
// A missing cell is NaN, which rampAt draws as nothing
const energyOf = (pc: string, tm: number) => {
  const v = data.find((r) => r[PITCH_CLASS] === pc && Number(r[TIME]) === tm)?.[ENERGY];
  return v == null ? NaN : Number(v);
};
const progression = Array.from(new Set(data.map((r) => String(r[CHORD])))).join(" → ");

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
const cellColor = (v: number) => rampAt(t.seqFields, (v - energyMin) / (energyMax - energyMin));

// One stacked series per pitch class: every frame is a unit-high bar coloured by its energy
const series = pitchOrder.map((pc) => {
  const values = uniqueTimes.map((tm) => energyOf(pc, tm));
  return {
    type: "bar" as const,
    id: pc,
    label: pc,
    stack: "chroma",
    data: values.map(() => 1),
    color: cellColor(energyMax),
    colorGetter: ({ dataIndex }: { dataIndex: number }) => cellColor(values[dataIndex]),
    valueFormatter: (_: number | null, { dataIndex }: { dataIndex: number }) =>
      Number.isFinite(values[dataIndex]) ? values[dataIndex].toFixed(2) : "",
  };
});

const legendTicks = [0, 0.2, 0.4, 0.6, 0.8].filter((v) => v >= energyMin && v <= energyMax);

export default function Chart() {
  const subtitle = `${ENERGY} across ${pitchOrder.length} ${PITCH_CLASS.toLowerCase()}es · ${progression} (${uniqueTimes.length} frames)`;

  return (
    <ChartsDataProvider
      width={width - LEGEND_W}
      height={height}
      series={series}
      plugins={BAR_CHART_PLUGINS}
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
          scaleType: "band",
          data: uniqueTimes,
          categoryGapRatio: 0,
          barGapRatio: 0,
          height: 56,
          label: TIME,
          tickInterval: (v: number) => Math.abs(v / 0.2 - Math.round(v / 0.2)) < 1e-6,
          tickLabelInterval: (v: number) => Math.abs(v / 0.2 - Math.round(v / 0.2)) < 1e-6,
          valueFormatter: (v: number) => `${v.toFixed(1)}${timeUnit}`,
          tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
          labelStyle: { fontSize: 15, fill: t.ink, fontFamily: FONT },
        },
      ]}
      yAxis={[
        {
          scaleType: "linear",
          min: 0,
          max: pitchOrder.length,
          tickInterval: pitchOrder.map((_, i) => i + 0.5),
          valueFormatter: (v: number) => pitchOrder[Math.floor(v)],
          disableTicks: true,
          width: 82,
          label: PITCH_CLASS,
          tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
          labelStyle: { fontSize: 15, fill: t.ink, fontFamily: FONT },
        },
      ]}
      margin={{ left: 20, right: 24, top: 90, bottom: 24 }}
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
          <Box sx={{ position: "relative", flex: 1, width: "100%" }}>
            <ContinuousColorLegend
              direction="vertical"
              thickness={20}
              labelPosition="end"
              minLabel=""
              maxLabel=""
              sx={{ height: "100%", color: t.inkSoft, fontSize: 14, fontFamily: FONT }}
            />
            {legendTicks.map((v) => (
              <Typography
                key={v}
                sx={{
                  position: "absolute",
                  left: "58%",
                  top: `${(1 - (v - energyMin) / (energyMax - energyMin)) * 100}%`,
                  transform: "translateY(-50%)",
                  color: t.inkSoft,
                  fontSize: 14,
                  fontFamily: FONT,
                  lineHeight: 1,
                }}
              >
                {v.toFixed(1)}
              </Typography>
            ))}
          </Box>
        </Box>
        <ChartsSurface>
          <text x={width / 2} y={38} textAnchor="middle" fontSize={22} fontWeight={600} fill={t.ink} fontFamily={FONT}>
            {TITLE}
          </text>
          <text x={width / 2} y={64} textAnchor="middle" fontSize={15} fill={t.inkSoft} fontFamily={FONT}>
            {subtitle}
          </text>
          <BarPlot />
          <ChartsXAxis />
          <ChartsYAxis />
        </ChartsSurface>
      </ChartsWrapper>
    </ChartsDataProvider>
  );
}
