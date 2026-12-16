// anyplot.ai
// violin-box: Violin Plot with Embedded Box Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";

const t = window.ANYPLOT_TOKENS;

// Constants
const GRID_N = 140; // KDE evaluation points per violin
const TAIL_BANDWIDTHS = 1.5; // the density falls below ~4 % of its peak this far past the data
const WHISKER_IQR = 1.5; // Tukey whiskers: the last points within 1.5 × IQR of the box
const Y_PAD = 0.04; // share of the value range added above and below
const TITLE = "violin-box · javascript · muix · anyplot.ai";
const TITLE_H = 80;
const VIOLIN_HALF = 0.42; // violin half width in axis units (one unit between neighbouring groups)
const BOX_HALF = 0.04; // median bar and cap half width in axis units
const BOX_PX = 28; // box width in CSS px, drawn as a thick vertical line

// Columns: set these to your data's column names
const DOSE = "Caffeine dose"; // role: group
const REACTION = "Reaction time (ms)"; // role: value

// Data: replace this block with your own records, one object per row
// Simple reaction times of 240 trials per caffeine dose. Placebo carries a
// slow "attention lapse" tail, 200 mg is the tight optimum and 300 mg turns
// bimodal (impulsive-fast vs. normal latency), the overstimulation pattern
// of the Yerkes-Dodson law.
const data = (() => {
  let state = 7;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const normal = (mean, sd) => mean + sd * Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  const doses = [
    { dose: "0 mg (placebo)", mean: 515, sd: 52, lapse: 0.06 },
    { dose: "100 mg", mean: 468, sd: 40, lapse: 0.03 },
    { dose: "200 mg", mean: 408, sd: 26, lapse: 0.01 },
    { dose: "300 mg", mean: 465, sd: 34, lapse: 0, fastShare: 0.35, fastMean: 350, fastSd: 22 },
  ];
  return doses.flatMap((g) =>
    Array.from({ length: 240 }, () => {
      let v = g.fastShare && rand() < g.fastShare ? normal(g.fastMean, g.fastSd) : normal(g.mean, g.sd);
      if (g.lapse > 0 && rand() < g.lapse) v += 130 + rand() * 110;
      return { [DOSE]: g.dose, [REACTION]: Math.round(Math.max(220, v)) };
    }),
  );
})();

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[DOSE]))];

// Per group: Tukey box statistics with the outliers beyond the whiskers, and a
// Gaussian KDE (Silverman bandwidth) normalized to its own peak. The grid ends
// a short way past the data, so each violin tapers just beyond its values.
const violins = categories.map((cat) => {
  const values = data
    .filter((d) => d[DOSE] === cat && d[REACTION] != null)
    .map((d) => d[REACTION])
    .sort((a, b) => a - b);
  const n = values.length;
  const [q1, median, q3] = [0.25, 0.5, 0.75].map((q) => {
    const pos = (n - 1) * q;
    const base = Math.floor(pos);
    return values[base] + (pos - base) * ((values[base + 1] ?? values[base]) - values[base]);
  });
  const fenceLow = q1 - WHISKER_IQR * (q3 - q1);
  const fenceHigh = q3 + WHISKER_IQR * (q3 - q1);
  const inliers = values.filter((v) => v >= fenceLow && v <= fenceHigh);

  const mean = values.reduce((a, b) => a + b, 0) / n;
  const sd = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / Math.max(1, n - 1));
  const bandwidth = 0.9 * sd * Math.pow(n, -0.2);
  const lo = values[0] - TAIL_BANDWIDTHS * bandwidth;
  const hi = values[n - 1] + TAIL_BANDWIDTHS * bandwidth;
  const grid = Array.from({ length: GRID_N }, (_, k) => lo + (k * (hi - lo)) / (GRID_N - 1));
  const raw = grid.map((gy) => values.reduce((sum, v) => sum + Math.exp(-0.5 * ((gy - v) / bandwidth) ** 2), 0));
  const peak = Math.max(...raw);

  return {
    cat,
    n,
    q1,
    median,
    q3,
    whiskerLow: inliers[0],
    whiskerHigh: inliers[inliers.length - 1],
    outliers: values.filter((v) => v < fenceLow || v > fenceHigh),
    grid,
    density: raw.map((v) => v / peak),
  };
});

// The doses are ordered, so the violins take steps of the theme's marks ramp in their order
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const groupColor = categories.map((_, i) => rampAt(t.seqMarks, categories.length > 1 ? i / (categories.length - 1) : 0));

const gridMin = Math.min(...violins.map((v) => v.grid[0]));
const gridMax = Math.max(...violins.map((v) => v.grid[GRID_N - 1]));
const yPad = (gridMax - gridMin) * Y_PAD;
const SUBTITLE = `${data.length} measurements in ${categories.length} groups · box Q1–Q3 with median, whiskers to ${WHISKER_IQR} × IQR, open circles beyond`;

// Every mark is a native series on one linear x axis (group i sits at x = i).
// A line series only takes y values, so all layers share one x array and each
// layer fills its own run of it; the other entries stay null and break nothing.
const layers = [
  ...violins.map(({ grid, density }, i) => {
    const left = grid.map((gy, k) => [i - density[k] * VIOLIN_HALF, gy]);
    const right = grid.map((gy, k) => [i + density[k] * VIOLIN_HALF, gy]).reverse();
    return { id: `violin-${i}`, color: groupColor[i], pts: [[i, grid[0]], ...left, [i, grid[GRID_N - 1]], ...right, [i, grid[0]]] };
  }),
  {
    id: "whisker",
    color: t.ink,
    pts: violins.flatMap((v, i) => [[i - BOX_HALF * 0.6, v.whiskerLow], [i + BOX_HALF * 0.6, v.whiskerLow], [i, v.whiskerLow], [i, v.whiskerHigh], [i - BOX_HALF * 0.6, v.whiskerHigh], [i + BOX_HALF * 0.6, v.whiskerHigh], [i, null]]),
  },
  { id: "box", color: t.ink, pts: violins.flatMap((v, i) => [[i, v.q1], [i, v.q3], [i, null]]) },
  { id: "median", color: t.pageBg, pts: violins.flatMap((v, i) => [[i - BOX_HALF, v.median], [i + BOX_HALF, v.median], [i, null]]) },
];
const axisX = layers.flatMap((l) => l.pts.map((p) => p[0]));
const offsets = layers.map((_, k) => layers.slice(0, k).reduce((sum, l) => sum + l.pts.length, 0));
const lineSeries = layers.map((l, k) => {
  const y = Array(axisX.length).fill(null);
  l.pts.forEach((p, j) => {
    y[offsets[k] + j] = p[1];
  });
  return { type: "line", id: l.id, data: y, color: l.color, showMark: false, curve: "linear" };
});
const outlierSeries = {
  type: "scatter",
  id: "outliers",
  color: t.ink,
  markerSize: 5,
  data: violins.flatMap((v, i) => v.outliers.map((y, j) => ({ x: i, y, id: `${i}-${j}` }))),
};

// A violin is a closed line, so CSS can fill it; the box is a thick vertical line.
const violinStyle = Object.fromEntries(
  violins.map((_, i) => [`& .MuiLineChart-line[data-series="violin-${i}"]`, { fill: groupColor[i], fillOpacity: 0.45, strokeWidth: 2 }]),
);

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <div style={{ width, height, background: t.pageBg }}>
      <div style={{ height: TITLE_H, padding: "18px 36px 0", boxSizing: "border-box" }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft, lineHeight: 1.2, marginTop: 8 }}>{SUBTITLE}</div>
      </div>
      <ChartsContainer
        width={width}
        height={height - TITLE_H}
        series={[...lineSeries, outlierSeries]}
        skipAnimation
        margin={{ top: 16, right: 48, bottom: 12, left: 24 }}
        xAxis={[
          {
            id: "groups",
            scaleType: "linear",
            data: axisX,
            min: -0.5,
            max: categories.length - 0.5,
            tickInterval: categories.map((_, i) => i),
            valueFormatter: (v) => categories[Math.round(v)],
            height: 72,
            label: DOSE,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            id: "values",
            min: gridMin - yPad,
            max: gridMax + yPad,
            width: 84,
            label: REACTION,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
          ...violinStyle,
          '& .MuiLineChart-line[data-series="whisker"]': { strokeWidth: 1.75 },
          '& .MuiLineChart-line[data-series="box"]': { strokeWidth: BOX_PX, strokeLinecap: "butt" },
          '& .MuiLineChart-line[data-series="median"]': { strokeWidth: 2.5 },
          "& .MuiScatterChart-marker": { fill: "none", stroke: t.ink, strokeWidth: 1.5 },
        }}
      >
        <ChartsGrid horizontal />
        <LinePlot />
        <ScatterPlot />
        <ChartsXAxis axisId="groups" disableTicks />
        <ChartsYAxis axisId="values" />
      </ChartsContainer>
    </div>
  );
}
