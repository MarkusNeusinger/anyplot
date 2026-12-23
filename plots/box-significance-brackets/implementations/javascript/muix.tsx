// anyplot.ai
// box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { AreaPlot, LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const IQR_FENCE = 1.5;
const BOX_HALF_WIDTH = 0.22; // in group units, centers sit at 0, 1, 2, ...
const CAP_HALF_WIDTH = 0.1;
const ALPHA = 0.05;
const HEADER_H = 64;
const FOOTER_H = 46;

// Log-gamma (Lanczos), for the t density's normalising constant
const LANCZOS = [
  676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905,
  -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7,
];
const logGamma = (z: number): number => {
  if (z < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * z)) - logGamma(1 - z);
  const x = z - 1;
  const s = LANCZOS.reduce((acc, c, i) => acc + c / (x + i + 1), 0.99999999999980993);
  const tt = x + LANCZOS.length - 0.5;
  return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(tt) - tt + Math.log(s);
};

// Two-sided p-value of Student's t: Simpson integration of the density from 0 to |t|
const tTwoSidedP = (tStat: number, dof: number): number => {
  const norm = Math.exp(logGamma((dof + 1) / 2) - logGamma(dof / 2)) / Math.sqrt(dof * Math.PI);
  const density = (u: number) => norm * Math.pow(1 + (u * u) / dof, -(dof + 1) / 2);
  const steps = 4000;
  const h = Math.abs(tStat) / steps;
  let area = density(0) + density(Math.abs(tStat));
  for (let k = 1; k < steps; k += 1) area += (k % 2 ? 4 : 2) * density(k * h);
  return Math.min(1, Math.max(0, 1 - (2 * area * h) / 3));
};

// Columns: set these to your data's column names
const MIX = "Concrete mix"; // role: group
const STRENGTH = "28-day compressive strength (MPa)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  let state = 20261223;
  const uniform = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return Math.max(state / 4294967296, 1e-9);
  };
  const mixes = [
    { name: "Reference (CEM I)", mean: 38.4, sd: 3.4, extra: [] as number[] },
    { name: "Fly ash 25 %", mean: 35.6, sd: 3.2, extra: [26.3] },
    { name: "GGBS slag 40 %", mean: 39.2, sd: 3.6, extra: [] as number[] },
    { name: "Silica fume 8 %", mean: 43.9, sd: 3.0, extra: [53.2] },
  ];
  const rows: { [key: string]: string | number }[] = [];
  for (const mix of mixes) {
    for (let i = 0; i < 15; i += 1) {
      const z = Math.sqrt(-2 * Math.log(uniform())) * Math.cos(2 * Math.PI * uniform());
      rows.push({ [MIX]: mix.name, [STRENGTH]: Number((mix.mean + z * mix.sd).toFixed(1)) });
    }
    for (const v of mix.extra) rows.push({ [MIX]: mix.name, [STRENGTH]: v });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[MIX] != null && Number.isFinite(Number(d[STRENGTH])) && d[STRENGTH] != null);
const groups = [...new Set(valid.map((d) => String(d[MIX])))];

const quantile = (sorted: number[], p: number) => {
  const pos = (sorted.length - 1) * p;
  const lo = Math.floor(pos);
  return lo + 1 < sorted.length ? sorted[lo] + (pos - lo) * (sorted[lo + 1] - sorted[lo]) : sorted[lo];
};

const stats = groups.map((name) => {
  const values = valid
    .filter((d) => String(d[MIX]) === name)
    .map((d) => Number(d[STRENGTH]))
    .sort((a, b) => a - b);
  const [q1, median, q3] = [0.25, 0.5, 0.75].map((p) => quantile(values, p));
  const iqr = q3 - q1;
  const inside = values.filter((v) => v >= q1 - IQR_FENCE * iqr && v <= q3 + IQR_FENCE * iqr);
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  return {
    name,
    values,
    n: values.length,
    mean,
    q1,
    median,
    q3,
    whiskerLow: inside[0],
    whiskerHigh: inside[inside.length - 1],
    outliers: values.filter((v) => v < q1 - IQR_FENCE * iqr || v > q3 + IQR_FENCE * iqr),
    top: values[values.length - 1],
  };
});

// Pairwise t tests with the standard deviation pooled over all groups, BH-adjusted over every pair
const nTotal = stats.reduce((a, s) => a + s.n, 0);
const dof = nTotal - stats.length;
const pooledVar = stats.reduce((a, s) => a + s.values.reduce((b, v) => b + (v - s.mean) ** 2, 0), 0) / dof;
const pairs: { i: number; j: number; p: number; adj: number; y: number }[] = [];
for (let i = 0; i < stats.length; i += 1) {
  for (let j = i + 1; j < stats.length; j += 1) {
    const se = Math.sqrt(pooledVar * (1 / stats[i].n + 1 / stats[j].n));
    pairs.push({ i, j, p: tTwoSidedP((stats[i].mean - stats[j].mean) / se, dof), adj: 1, y: 0 });
  }
}
const byP = [...pairs].sort((a, b) => b.p - a.p);
let running = 1;
byP.forEach((pair, r) => {
  running = Math.min(running, (pair.p * pairs.length) / (pairs.length - r));
  pair.adj = running;
});

// Bracket levels: narrow spans first, each above every mark it spans and every bracket it overlaps
const dataMin = Math.min(...stats.map((s) => s.values[0]));
const dataMax = Math.max(...stats.map((s) => s.top));
const span = dataMax - dataMin || 1;
const tick = span * 0.03;
const gap = span * 0.05;
const step = span * 0.1;
const placed: typeof pairs = [];
for (const pair of [...pairs].sort((a, b) => a.j - a.i - (b.j - b.i) || a.i - b.i)) {
  const marksTop = Math.max(...stats.slice(pair.i, pair.j + 1).map((s) => s.top)) + gap + tick;
  const below = placed.filter((q) => q.i <= pair.j && q.j >= pair.i).map((q) => q.y + step);
  pair.y = Math.max(marksTop, ...below);
  placed.push(pair);
}
const yMin = dataMin - span * 0.06;
const yMax = Math.max(dataMax, ...pairs.map((p) => p.y)) + span * 0.09;
const xMin = -0.6;
const xMax = groups.length - 0.4;

// Box, whisker and bracket outlines as line series: one x axis per series, null rows break the line
const xAxes: object[] = [];
const series: object[] = [];
const addLine = (id: string, pts: ([number, number] | null)[], extra: object) => {
  xAxes.push({ id, data: pts.map((p) => (p ? p[0] : xMin)), min: xMin, max: xMax, position: "none" });
  series.push({ type: "line", id, xAxisId: id, yAxisId: "value", data: pts.map((p) => (p ? p[1] : null)), ...extra });
};
stats.forEach((s, i) => {
  const [l, r, cl, cr] = [i - BOX_HALF_WIDTH, i + BOX_HALF_WIDTH, i - CAP_HALF_WIDTH, i + CAP_HALF_WIDTH];
  const color = t.palette[i % t.palette.length];
  addLine(`fill-${i}`, [[l, s.q3], [r, s.q3]], { area: true, baseline: s.q1, color, label: s.name });
  addLine(`median-${i}`, [[l, s.median], [r, s.median]], { color });
  addLine(
    `box-${i}`,
    [
      [l, s.q1], [l, s.q3], [r, s.q3], [r, s.q1], [l, s.q1], null,
      [i, s.q3], [i, s.whiskerHigh], null, [cl, s.whiskerHigh], [cr, s.whiskerHigh], null,
      [i, s.q1], [i, s.whiskerLow], null, [cl, s.whiskerLow], [cr, s.whiskerLow],
    ],
    { color },
  );
  series.push({
    type: "scatter",
    id: `outliers-${i}`,
    xAxisId: "groups",
    yAxisId: "value",
    color,
    markerSize: 6,
    label: `${s.name} outliers`,
    data: s.outliers.map((v, k) => ({ id: `${i}-${k}`, x: i, y: v })),
  });
});
addLine(
  "brackets",
  pairs.flatMap((p) => [[p.i, p.y - tick], [p.i, p.y], [p.j, p.y], [p.j, p.y - tick], null] as ([number, number] | null)[]),
  { color: t.ink },
);

const formatP = (p: number) => (p < 0.001 ? "P < 0.001" : `P = ${p.toFixed(3)}`);
const TITLE = "Concrete Mix Strength · box-significance-brackets · javascript · muix · anyplot.ai";
const TITLE_SIZE = Math.max(15, Math.round((22 * 67) / Math.max(67, TITLE.length)));
const CAPTION =
  `Two-sided t tests with the SD pooled over all ${stats.length} groups (df = ${dof}), ` +
  `Benjamini–Hochberg-adjusted over all ${pairs.length} pairs; bold: adjusted P ≤ ${ALPHA} · ` +
  `whiskers at ${IQR_FENCE} × IQR, dots: outliers`;

function BracketLabels() {
  const xScale = useXScale("groups");
  const yScale = useYScale("value");
  return (
    <g>
      {pairs.map((p) => (
        <text
          key={`${p.i}-${p.j}`}
          x={(xScale(p.i) + xScale(p.j)) / 2}
          y={yScale(p.y) - 7}
          textAnchor="middle"
          fontSize={15}
          fontWeight={p.adj <= ALPHA ? 700 : 400}
          fill={p.adj <= ALPHA ? t.ink : t.inkSoft}
        >
          {formatP(p.adj)}
        </text>
      ))}
    </g>
  );
}

export default function Chart() {
  return (
    <div
      style={{
        width: window.ANYPLOT_SIZE.width,
        height: window.ANYPLOT_SIZE.height,
        display: "flex",
        flexDirection: "column",
        fontFamily: "Inter, system-ui, sans-serif",
      }}
    >
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          alignItems: "flex-end",
          justifyContent: "center",
          fontSize: TITLE_SIZE,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsContainer
        width={window.ANYPLOT_SIZE.width}
        height={window.ANYPLOT_SIZE.height - HEADER_H - FOOTER_H}
        skipAnimation
        margin={{ top: 16, right: 48, bottom: 8, left: 24 }}
        series={series}
        xAxis={[
          {
            id: "groups",
            scaleType: "linear",
            min: xMin,
            max: xMax,
            tickInterval: groups.map((_, i) => i),
            valueFormatter: (v: number) => groups[Math.round(v)] ?? "",
            height: 58,
            label: MIX,
            labelStyle: { fontSize: 17, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
          },
          ...xAxes,
        ]}
        yAxis={[
          {
            id: "value",
            min: yMin,
            max: yMax,
            width: 86,
            tickNumber: 8,
            label: STRENGTH,
            labelStyle: { fontSize: 17, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line, & .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeDasharray: "3 5" },
          "& .MuiLineChart-line": { strokeWidth: 2.4, strokeLinejoin: "round" },
          "& .MuiLineChart-line[data-series^='median']": { strokeWidth: 4.5 },
          "& .MuiLineChart-line[data-series='brackets']": { strokeWidth: 2 },
          "& .MuiLineChart-area": { fillOpacity: 0.28 },
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 1.5 },
        }}
      >
        <ChartsGrid horizontal />
        <AreaPlot />
        <LinePlot />
        <ScatterPlot />
        <BracketLabels />
        <ChartsXAxis axisId="groups" />
        <ChartsYAxis axisId="value" />
      </ChartsContainer>
      <div
        style={{
          height: FOOTER_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: "0 40px",
          fontSize: 14,
          color: t.inkSoft,
          textAlign: "center",
        }}
      >
        {CAPTION}
      </div>
    </div>
  );
}
