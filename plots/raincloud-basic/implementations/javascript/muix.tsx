// anyplot.ai
// raincloud-basic: Basic Raincloud Plot
// Library: muix 9.17.0 | JavaScript 22.23.4
// Quality: pending | Updated: 2026-11-08

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const PAD_SHARE = 0.06; // x padding around the observed range, share of the span
const KDE_POINTS = 160; // evaluation points of each density curve
const WHISKER_IQR = 1.5; // Tukey whiskers reach the furthest value within 1.5 IQR of the box
const GOLDEN = 0.6180339887; // low-discrepancy step for the rain's vertical spread
const CLOUD_SHARE = 0.84; // cloud peak height as a share of the half band above the baseline
const RAIN_FAR = 0.9; // the rain ends at this share of the half band below the baseline
const RAIN_GAP_PX = 12; // clear space between the box edge and the nearest raindrop edge
const DROP_R = 4;
const BOX_HALF_PX = 11;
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
  return `rgb(${[0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * ((v - p0) / (p1 - p0)))).join(", ")})`;
};
// Per arm: linear-interpolated quartiles, Tukey whiskers, and a Gaussian KDE with Silverman's
// bandwidth, evaluated from the lowest to the highest value so the cloud ends upright exactly where
// its rain does, and scaled to its own peak so each cloud shows shape rather than group size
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
  const density = raw.map((v) => v / peak);
  const cloud = grid.map((x, k) => [x, density[k]]);
  const share = arms.length > 1 ? i / (arms.length - 1) : 0;
  return { arm, values, q1, median, q3, whiskerLow, whiskerHigh, cloud, color: rampAt(t.seqMarks, share) };
});

// The value axis covers every cloud and every raindrop
const extent = groups.flatMap((g) => g.values);
const span = Math.max(...extent) - Math.min(...extent);
const xMin = Math.min(...extent) - span * PAD_SHARE;
const xMax = Math.max(...extent) + span * PAD_SHARE;

const TITLE = "raincloud-basic · javascript · muix · anyplot.ai";

function RaincloudLayer() {
  const xScale = useXScale();
  const yScale = useYScale();
  const halfBand = yScale.bandwidth() / 2;
  const rainTop = BOX_HALF_PX + RAIN_GAP_PX + DROP_R;
  const rainSpan = Math.max(halfBand * RAIN_FAR - rainTop, 0);

  return (
    <g>
      {groups.map((g) => {
        const color = g.color;
        const base = yScale(g.arm) + halfBand;
        const cloud = g.cloud.map(([x, density]) => `${xScale(x)},${base - density * halfBand * CLOUD_SHARE}`);
        return (
          <g key={g.arm}>
            <path
              d={`M${xScale(g.cloud[0][0])},${base} L${cloud.join(" L")} L${xScale(g.cloud[g.cloud.length - 1][0])},${base} Z`}
              fill={color}
              fillOpacity={0.5}
              stroke={color}
              strokeWidth={1.5}
            />
            {g.values.map((v, j) => (
              <circle
                key={j}
                cx={xScale(v)}
                cy={base + rainTop + ((j * GOLDEN) % 1) * rainSpan}
                r={DROP_R}
                fill={color}
                fillOpacity={0.75}
              />
            ))}
            <line x1={xScale(g.whiskerLow)} x2={xScale(g.whiskerHigh)} y1={base} y2={base} stroke={t.ink} strokeWidth={1.5} />
            {[g.whiskerLow, g.whiskerHigh].map((w, k) => (
              <line key={k} x1={xScale(w)} x2={xScale(w)} y1={base - BOX_HALF_PX * 0.7} y2={base + BOX_HALF_PX * 0.7} stroke={t.ink} strokeWidth={1.5} />
            ))}
            <rect
              x={xScale(g.q1)}
              y={base - BOX_HALF_PX}
              width={xScale(g.q3) - xScale(g.q1)}
              height={2 * BOX_HALF_PX}
              rx={2}
              fill={t.elevatedBg}
              stroke={t.ink}
              strokeWidth={1.5}
            />
            <line x1={xScale(g.median)} x2={xScale(g.median)} y1={base - BOX_HALF_PX} y2={base + BOX_HALF_PX} stroke={t.ink} strokeWidth={2.5} />
          </g>
        );
      })}
    </g>
  );
}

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
        series={[]}
        margin={{ top: 24, right: 56, bottom: 16, left: 24 }}
        xAxis={[
          {
            scaleType: "linear",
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
            scaleType: "band",
            data: arms,
            categoryGapRatio: 0.3,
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
        }}
      >
        <ChartsGrid vertical />
        <RaincloudLayer />
        <ChartsXAxis />
        <ChartsYAxis />
      </ChartsContainer>
    </div>
  );
}
