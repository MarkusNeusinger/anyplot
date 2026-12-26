// anyplot.ai
// raincloud-basic: Basic Raincloud Plot
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { AreaPlot, LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const PAD_SHARE = 0.06; // x padding around the observed range, share of the span
const KDE_POINTS = 160; // evaluation points of each density curve
const WHISKER_IQR = 1.5; // Tukey whiskers reach the furthest value within 1.5 IQR of the box
const GOLDEN = 0.6180339887; // low-discrepancy step for the rain's vertical spread
const CLOUD_SHARE = 0.42; // cloud peak height above the baseline, in band units (one arm is one unit tall)
const RAIN_NEAR = 0.16; // the rain starts this far below the baseline, clear of the box
const RAIN_FAR = 0.44; // the rain ends this far below the baseline
const BOX_HALF = 0.06; // half height of the box
const CAP_HALF = 0.04; // half height of a whisker cap
const DROP_R = 4;
const TITLE_H = 56;

// Columns: set these to your data's column names
const ARM = "Treatment arm"; // role: category
const REACTION_TIME = "Reaction time (ms)"; // role: value

// Data: replace this block with your own records, one object per row
// Simple reaction times in a four-arm drug trial, 70 participants per arm; the 50 mg arm
// splits into fast responders (55 %, around 340 ms) and non-responders (around 490 ms).
// Fixed-seed LCG with Box-Muller normals.
const data = (() => {
  let seed = 42;
  const uniform = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const normal = () => Math.sqrt(-2 * Math.log(Math.max(uniform(), 1e-9))) * Math.cos(2 * Math.PI * uniform());
  return [
    ...Array.from({ length: 70 }, () => ({ [ARM]: "Placebo", [REACTION_TIME]: 540 + 55 * normal() })),
    ...Array.from({ length: 70 }, () => ({ [ARM]: "10 mg dose", [REACTION_TIME]: 495 + 50 * normal() })),
    ...Array.from({ length: 70 }, () => ({ [ARM]: "25 mg dose", [REACTION_TIME]: 445 + 48 * normal() })),
    ...Array.from({ length: 70 }, () => ({
      [ARM]: "50 mg dose",
      [REACTION_TIME]: uniform() < 0.55 ? 340 + 28 * normal() : 490 + 32 * normal(),
    })),
  ].map((d) => ({ ...d, [REACTION_TIME]: Math.round(d[REACTION_TIME]) }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[REACTION_TIME]));
const arms = [...new Set(rows.map((d) => d[ARM]))];
// The arms are ordered dose levels, so their colour runs along the sequential Imprint ramp for marks
// (this theme's own stops) in even steps, in order of first appearance
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * ((v - p0) / (p1 - p0))));
};
// Per arm: linear-interpolated quartiles, Tukey whiskers, and a Gaussian KDE with Silverman's
// bandwidth, evaluated from the lowest to the highest value so the cloud ends upright exactly where
// its rain does, and scaled to its own peak so each cloud shows shape rather than group size.
// Arm i sits in the band [arms.length - i - 1, arms.length - i] of the numeric y axis; its baseline is the band's middle.
const groups = arms.map((arm, i) => {
  const values = rows.filter((d) => d[ARM] === arm).map((d) => d[REACTION_TIME]);
  const sorted = [...values].sort((a, b) => a - b);
  const [q1, median, q3] = [0.25, 0.5, 0.75].map((q) => {
    const pos = (sorted.length - 1) * q;
    const lo = Math.floor(pos);
    return sorted[lo] + (pos - lo) * ((sorted[lo + 1] ?? sorted[lo]) - sorted[lo]);
  });
  const iqr = q3 - q1;
  const whiskerLow = sorted.find((v) => v >= q1 - WHISKER_IQR * iqr);
  const whiskerHigh = [...sorted].reverse().find((v) => v <= q3 + WHISKER_IQR * iqr);
  const mean = values.reduce((s, v) => s + v, 0) / values.length;
  const sd = Math.sqrt(values.reduce((s, v) => s + (v - mean) ** 2, 0) / Math.max(values.length - 1, 1));
  const bandwidth = 0.9 * Math.min(sd, iqr / 1.34 || sd) * Math.pow(values.length, -0.2);
  const lo = sorted[0];
  const hi = sorted[sorted.length - 1];
  const grid = Array.from({ length: KDE_POINTS }, (_, k) => lo + (k * (hi - lo)) / (KDE_POINTS - 1));
  const raw = grid.map((g) => values.reduce((s, v) => s + Math.exp(-0.5 * ((g - v) / bandwidth) ** 2), 0));
  const peak = Math.max(...raw);
  const base = arms.length - i - 0.5;
  const cloud = grid.map((x, k) => [x, base + (raw[k] / peak) * CLOUD_SHARE]);
  const share = arms.length > 1 ? i / (arms.length - 1) : 0;
  const rain = values.map((v, j) => ({ x: v, y: base - RAIN_NEAR - ((j * GOLDEN) % 1) * (RAIN_FAR - RAIN_NEAR), id: j }));
  return { arm, base, q1, median, q3, whiskerLow, whiskerHigh, cloud, rain, rgb: rampAt(t.seqMarks, share) };
});

// The value axis covers every cloud and every raindrop
const extent = rows.map((d) => d[REACTION_TIME]);
const span = Math.max(...extent) - Math.min(...extent);
const xMin = Math.min(...extent) - span * PAD_SHARE;
const xMax = Math.max(...extent) + span * PAD_SHARE;

// MUI X line series share one x axis, so every polyline (cloud, box, median, whiskers) puts its
// points on one sorted list of x values and leaves the other entries empty.
const lines = groups.flatMap((g, i) => {
  const { base: b, q1, q3, median, whiskerLow: wl, whiskerHigh: wh } = g;
  const color = `rgb(${g.rgb.join(", ")})`;
  return [
    { id: `cloud-${i}`, color, area: true, baseline: b, points: g.cloud },
    { id: `boxfill-${i}`, color: t.elevatedBg, area: true, baseline: b - BOX_HALF, points: [[q1, b + BOX_HALF], [q3, b + BOX_HALF]] },
    { id: `box-${i}`, color: t.ink, points: [[q1, b - BOX_HALF], [q1, b + BOX_HALF], [q3, b + BOX_HALF], [q3, b - BOX_HALF]] },
    { id: `boxbase-${i}`, color: t.ink, points: [[q1, b - BOX_HALF], [q3, b - BOX_HALF]] },
    { id: `median-${i}`, color: t.ink, points: [[median, b - BOX_HALF], [median, b + BOX_HALF]] },
    { id: `whiskerlow-${i}`, color: t.ink, points: [[wl, b - CAP_HALF], [wl, b + CAP_HALF], [wl, b], [q1, b]] },
    { id: `whiskerhigh-${i}`, color: t.ink, points: [[q3, b], [wh, b], [wh, b + CAP_HALF], [wh, b - CAP_HALF]] },
  ];
});
const entries = lines
  .flatMap((l, s) => l.points.map(([x, y]) => ({ s, x, y })))
  .sort((a, b) => a.x - b.x);
const xs = entries.map((e) => e.x);
const lineSeries = lines.map((l, s) => ({
  type: "line",
  id: l.id,
  data: entries.map((e) => (e.s === s ? e.y : null)),
  color: l.color,
  area: l.area,
  baseline: l.baseline,
  connectNulls: true,
  showMark: false,
  curve: "linear",
}));
const rainSeries = groups.map((g, i) => ({
  type: "scatter",
  id: `rain-${i}`,
  data: g.rain,
  color: `rgba(${g.rgb.join(", ")}, 0.75)`,
  markerSize: DROP_R,
}));
const baselines = groups.map((g) => g.base);

const TITLE = "raincloud-basic · javascript · muix · anyplot.ai";

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <div style={{ width, height, display: "flex", flexDirection: "column" }}>
      <div style={{ height: TITLE_H, display: "flex", alignItems: "flex-end", justifyContent: "center", fontSize: 22, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </div>
      <ChartsContainer
        width={width}
        height={height - TITLE_H}
        skipAnimation
        series={[...lineSeries, ...rainSeries]}
        margin={{ top: 24, right: 56, bottom: 16, left: 24 }}
        xAxis={[
          {
            id: "x",
            scaleType: "linear",
            data: xs,
            min: xMin,
            max: xMax,
            label: REACTION_TIME,
            height: 64,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            id: "y",
            scaleType: "linear",
            min: 0,
            max: arms.length,
            tickInterval: baselines,
            valueFormatter: (v) => arms[Math.round(arms.length - 0.5 - v)] ?? "",
            label: ARM,
            width: 118,
            disableTicks: true,
            disableLine: true,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.ink },
          },
        ]}
        sx={{
          "& .MuiChartsGrid-line": { stroke: t.grid },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiLineChart-line": { strokeWidth: 1.5 },
          '& .MuiLineChart-line[data-series^="median"]': { strokeWidth: 3 },
          '& .MuiLineChart-area[data-series^="cloud"]': { fillOpacity: 0.5 },
          '& .MuiLineChart-area[data-series^="boxfill"]': { fillOpacity: 1 },
        }}
      >
        <ChartsGrid vertical />
        <AreaPlot />
        <LinePlot />
        <ScatterPlot />
        <ChartsXAxis />
        <ChartsYAxis />
      </ChartsContainer>
    </div>
  );
}
