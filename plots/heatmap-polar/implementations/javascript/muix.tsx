// anyplot.ai
// heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import { PieChart } from "@mui/x-charts/PieChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const size = window.ANYPLOT_SIZE;
const TITLE = "heatmap-polar · javascript · muix · anyplot.ai";
const RING_HOLE = 120;
const RING_WIDTH = 42;
const LABEL_BAND = 44;
const COLORBAR_TICKS = [0, 0.25, 0.5, 0.75, 1];
const LABEL_HOUR_IDX = 12;

// Columns: set these to your data's column names
const HOUR = "Hour of day"; // role: angular
const DAY = "Day of week"; // role: radial
const VISITS = "Visits per hour"; // role: value

// Data: replace this block with your own records
const DAY_SEEDS = [
  { day: "Mon", base: 14, weekend: false, nightlife: false },
  { day: "Tue", base: 18, weekend: false, nightlife: false },
  { day: "Wed", base: 22, weekend: false, nightlife: false },
  { day: "Thu", base: 26, weekend: false, nightlife: false },
  { day: "Fri", base: 31, weekend: false, nightlife: true },
  { day: "Sat", base: 27, weekend: true, nightlife: true },
  { day: "Sun", base: 19, weekend: true, nightlife: false },
];

const HOUR_LABELS = [
  "12am", "1am", "2am", "3am", "4am", "5am",
  "6am", "7am", "8am", "9am", "10am", "11am",
  "12pm", "1pm", "2pm", "3pm", "4pm", "5pm",
  "6pm", "7pm", "8pm", "9pm", "10pm", "11pm",
];

const data = DAY_SEEDS.flatMap((ds) =>
  HOUR_LABELS.map((hour, h) => {
    const mMu = ds.weekend ? 10 : 8.5;
    const mSig = ds.weekend ? 3.2 : 2.1;
    const mAmp = ds.weekend ? 55 : 92;
    const morning = mAmp * Math.exp(-((h - mMu) * (h - mMu)) / (2 * mSig * mSig));

    const eMu = ds.weekend ? 15.5 : 19;
    const eSig = ds.weekend ? 4.2 : 2.6;
    const eAmp = ds.weekend ? 85 : 68;
    const evening = eAmp * Math.exp(-((h - eMu) * (h - eMu)) / (2 * eSig * eSig));

    const cycDist = Math.min(h, HOUR_LABELS.length - h);
    const nightlife = ds.nightlife ? 48 * Math.exp(-(cycDist * cycDist) / (2 * 2.4 * 2.4)) : 0;

    return {
      [HOUR]: hour,
      [DAY]: ds.day,
      [VISITS]: Number((ds.base + morning + evening + nightlife).toFixed(1)),
    };
  }),
);

// Plot: reads only data and the constants above
const radialBins: string[] = [...new Set(data.map((d) => d[DAY]))];
const angularBins: string[] = [...new Set(data.map((d) => d[HOUR]))];

const allVals = data.map((r) => r[VISITS]).filter((v) => v != null);
const minValue = Math.min(...allVals);
const maxValue = Math.max(...allVals);
const valSpan = maxValue - minValue;

// Imprint sequential ramp (fields stops: coloured cells fill the plot), low -> high
const rampAt = (v: number) => {
  const stops: [number, string][] = t.seqFields;
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
const toCss = ([r, g, b]: number[]) => `rgb(${r}, ${g}, ${b})`;
const luminance = ([r, g, b]: number[]) => (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;

let peakRow = data[0];
for (const row of data) {
  if (row[VISITS] != null && !(peakRow[VISITS] >= row[VISITS])) peakRow = row;
}
const SUBTITLE = `${VISITS} by ${HOUR} (${angularBins.length} sectors) & ${DAY} (${radialBins[0]} inner → ${radialBins[radialBins.length - 1]} outer) · Peak ${Math.round(peakRow[VISITS])} (${peakRow[DAY]} ${peakRow[HOUR]})`;

const chartSize = size.width - 210;
const outerR = chartSize / 2 - LABEL_BAND;
const ringWidth = (outerR - RING_HOLE) / radialBins.length;

// One pie series per day (ring), each with 24 equal slices coloured by its value
const ringSeries = radialBins.map((day, i) => ({
  id: day,
  innerRadius: RING_HOLE + i * ringWidth,
  outerRadius: RING_HOLE + (i + 1) * ringWidth,
  arcLabel: (item: { label?: string }) => (item.label === angularBins[LABEL_HOUR_IDX] ? day : ""),
  arcLabelRadius: RING_HOLE + (i + 0.5) * ringWidth,
  data: angularBins.map((hour) => {
    const row = data.find((d) => d[DAY] === day && d[HOUR] === hour);
    const visits = row?.[VISITS] ?? null;
    return { id: `${day}-${hour}`, label: hour, value: 1, visits, color: visits == null ? "transparent" : toCss(rampAt((visits - minValue) / valSpan)) };
  }),
  highlightScope: { fade: "none" as const, highlight: "none" as const },
  valueFormatter: (item: { value: number }) => `${item.value}`,
}));

// Outer band: transparent slices that carry the hour labels, every third hour
const hourSeries = {
  id: "hours",
  innerRadius: outerR + 4,
  outerRadius: outerR + LABEL_BAND,
  arcLabel: (item: { label?: string }) => (angularBins.indexOf(item.label) % 3 === 0 ? item.label : ""),
  arcLabelRadius: outerR + LABEL_BAND / 2 + 2,
  data: angularBins.map((hour) => ({ id: `hour-${hour}`, label: hour, value: 1, color: "transparent" })),
  highlightScope: { fade: "none" as const, highlight: "none" as const },
};

// Ring labels switch between dark and light ink with the cell under them
const ringLabelInk = Object.fromEntries(
  radialBins.map((day, i) => {
    const visits = ringSeries[i].data[LABEL_HOUR_IDX]?.visits;
    const dark = visits == null || luminance(rampAt((visits - minValue) / valSpan)) > 0.54;
    return [`& [data-series="${day}"] .MuiPieChart-arcLabel`, { fill: dark ? "#1A1A17" : "#FAF8F1" }];
  }),
);

export default function Chart() {
  const barW = 480;
  return (
    <div style={{ width: size.width, height: size.height, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{ paddingTop: 22, textAlign: "center" }}>
        <div style={{ color: t.ink, fontSize: 22, fontWeight: 600 }}>{TITLE}</div>
        <div style={{ color: t.inkSoft, fontSize: 15, marginTop: 6 }}>{SUBTITLE}</div>
      </div>
      <PieChart
        width={chartSize}
        height={chartSize}
        margin={0}
        hideLegend
        skipAnimation
        series={[...ringSeries, hourSeries]}
        slotProps={{ pieArc: { stroke: t.pageBg, strokeWidth: 2 } }}
        sx={{
          "& .MuiPieChart-arcLabel": { fontSize: 14, fontWeight: 700, pointerEvents: "none" },
          [`& [data-series="hours"] .MuiPieChart-arcLabel`]: { fill: t.inkSoft, fontSize: 15, fontWeight: 600 },
          [`& [data-series="hours"] .MuiPieChart-arc`]: { stroke: "none" },
          ...ringLabelInk,
        }}
      />
      <div style={{ marginTop: 4, width: barW }}>
        <div style={{ color: t.ink, fontSize: 14, fontWeight: 600, textAlign: "center", marginBottom: 8 }}>{VISITS}</div>
        <div
          style={{
            height: 18,
            borderRadius: 4,
            border: `1px solid ${t.grid}`,
            background: `linear-gradient(to right, ${t.seqFields.map(([p, c]: [number, string]) => `${c} ${p * 100}%`).join(", ")})`,
          }}
        />
        <div style={{ position: "relative", height: 30, color: t.inkSoft, fontSize: 14 }}>
          {COLORBAR_TICKS.map((frac) => (
            <span key={frac} style={{ position: "absolute", left: `${frac * 100}%`, top: 4, transform: "translateX(-50%)" }}>
              {Math.round(minValue + frac * valSpan)}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
