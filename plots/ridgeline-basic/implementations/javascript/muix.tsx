// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { AreaPlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const KDE_POINTS = 400; // evaluation points of each density curve
const PEAK_ROWS = 2.6; // height of the tallest ridge in row spacings; the others scale with their density
const BASE_PAD_ROWS = 0.25; // room below the lowest baseline, in row spacings
const TOP_PAD_ROWS = 0.15; // room above the highest peak, in row spacings
const PAD_SHARE = 0.03; // value-axis padding beyond the widest ridge, share of the span
const TICK_STEP = 5; // temperature axis label spacing, °C
const TITLE_H = 56;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: group
const HIGH = "Daily high temperature (°C)"; // role: value

// Data: replace this block with your own records, one object per row
// Daily high temperatures in a temperate continental climate, 200 days sampled per month,
// wider spread in winter than in summer; fixed-seed LCG with Box-Muller normals
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const means = [-2, 1, 7, 14, 20, 26, 29, 28, 23, 15, 7, -1];
  const sds = [4.5, 4.5, 4.0, 3.5, 3.0, 2.5, 2.3, 2.3, 2.8, 3.3, 4.0, 4.5];
  return months.flatMap((month, i) =>
    Array.from({ length: 200 }, () => {
      const z = Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
      return { [MONTH]: month, [HIGH]: Math.round((means[i] + sds[i] * z) * 10) / 10 };
    }),
  );
})();

// Plot: reads only data and the constants above
// Groups in order of first appearance, the first at the top; colour runs along the sequential
// ramp in that order, since the groups are ordered
const rows = data.filter((d) => Number.isFinite(d[HIGH]));
const groupNames = [...new Set(rows.map((d) => d[MONTH]))];
const n = groupNames.length;
// Colour at a share (0..1) of the marks ramp, interpolated between its [position, hex] stops
const rampAt = (stops, x) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Per group: a Gaussian KDE with Silverman's bandwidth on one grid shared by all ridges. The
// density is true (integrates to 1), so every ridge stands on the same scale and a group whose
// values lie close together is taller. A group with one value, or equal values only, has no
// bandwidth: it is a dot on its baseline and sets no scale
const groups = groupNames.map((name, i) => {
  const values = rows.filter((d) => d[MONTH] === name).map((d) => d[HIGH]);
  const mean = values.reduce((s, v) => s + v, 0) / values.length;
  const sd = Math.sqrt(values.reduce((s, v) => s + (v - mean) ** 2, 0) / Math.max(values.length - 1, 1));
  const bandwidth = 0.9 * sd * Math.pow(values.length, -0.2);
  return { name, values, bandwidth, baseline: n - 1 - i, color: rampAt(t.seqMarks, n > 1 ? i / (n - 1) : 0) };
});
const drawn = groups.filter((g) => g.bandwidth > 0);
const lo = Math.min(...groups.map((g) => Math.min(...g.values) - 3 * g.bandwidth));
const hi = Math.max(...groups.map((g) => Math.max(...g.values) + 3 * g.bandwidth));
const grid = Array.from({ length: KDE_POINTS }, (_, k) => lo + (k * (hi - lo)) / (KDE_POINTS - 1));
for (const g of drawn) {
  g.density = grid.map(
    (x) => g.values.reduce((s, v) => s + Math.exp(-0.5 * ((x - v) / g.bandwidth) ** 2), 0) / (g.values.length * g.bandwidth * Math.sqrt(2 * Math.PI)),
  );
}
const tallest = Math.max(1e-9, ...drawn.flatMap((g) => g.density));
const lineSeries = drawn.map((g) => ({
  type: "line",
  id: g.name,
  data: g.density.map((d) => g.baseline + (d / tallest) * PEAK_ROWS),
  baseline: g.baseline,
  area: true,
  showMark: false,
  color: g.color,
}));
const dotSeries = groups
  .filter((g) => !(g.bandwidth > 0))
  .map((g) => ({
    type: "scatter",
    id: g.name,
    data: [{ id: g.name, x: g.values[0], y: g.baseline }],
    markerSize: 6,
    color: g.color,
  }));
const peakRows = drawn.length ? PEAK_ROWS : 1;
const span = hi - lo;
const xMin = lo - span * PAD_SHARE;
const xMax = hi + span * PAD_SHARE;
const tickValues = Array.from(
  { length: Math.floor(xMax / TICK_STEP) - Math.ceil(xMin / TICK_STEP) + 1 },
  (_, k) => (Math.ceil(xMin / TICK_STEP) + k) * TICK_STEP,
);
const baselines =groups.map((g) => g.baseline);

// Solid fill in the ramp color, thin page-colored outline; MUI X's default area fill is translucent
// and its lines are drawn above every area, so the lines are hidden and the outline sits on the area
const ridgeStyle = Object.fromEntries(
  drawn.map((g) => [
    `& .MuiLineChart-area[data-series="${g.name}"]`,
    { fill: g.color, fillOpacity: 1, filter: "none", stroke: t.pageBg, strokeWidth: 1.5, strokeLinejoin: "round" },
  ]),
);

const TITLE = "ridgeline-basic · javascript · muix · anyplot.ai";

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
        series={[...lineSeries, ...dotSeries]}
        margin={{ top: 16, right: 48, bottom: 16, left: 16 }}
        xAxis={[
          {
            scaleType: "linear",
            data: grid,
            min: xMin,
            max: xMax,
            label: HIGH,
            tickInterval: tickValues,
            height: 64,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: -BASE_PAD_ROWS,
            max: n - 1 + peakRows + TOP_PAD_ROWS,
            tickInterval: baselines,
            valueFormatter: (v) => groups.find((r) => r.baseline === Math.round(v))?.name ?? "",
            label: MONTH,
            width: 84,
            disableLine: true,
            disableTicks: true,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.ink },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          ...ridgeStyle,
        }}
      >
        <AreaPlot />
        <ScatterPlot />
        <ChartsXAxis />
        <ChartsYAxis />
      </ChartsContainer>
    </div>
  );
}
