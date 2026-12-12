// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { AreaPlot, LinePlot } from "@mui/x-charts/LineChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const KDE_POINTS = 160; // evaluation points of each density curve
const TAIL_CUTOFF = 0.01; // a ridge ends where its density falls below this share of its peak
const PEAK_ROWS = 1.6; // ridge peak height in row spacings, so neighbours overlap by about 60 %
const BASE_PAD_ROWS = 0.25; // room below the lowest baseline, in row spacings
const TOP_PAD_ROWS = 0.15; // room above the highest peak, in row spacings
const PAD_SHARE = 0.03; // value-axis padding beyond the widest ridge, share of the span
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

// Per group: a Gaussian KDE with Silverman's bandwidth over the values widened by three
// bandwidths, scaled to its own peak so ridge height compares shape rather than group size
const ridges = groupNames.map((name, i) => {
  const values = rows.filter((d) => d[MONTH] === name).map((d) => d[HIGH]);
  const sorted = [...values].sort((a, b) => a - b);
  const mean = values.reduce((s, v) => s + v, 0) / values.length;
  const sd = Math.sqrt(values.reduce((s, v) => s + (v - mean) ** 2, 0) / Math.max(values.length - 1, 1));
  const bandwidth = 0.9 * sd * Math.pow(values.length, -0.2);
  const lo = sorted[0] - 3 * bandwidth;
  const hi = sorted[sorted.length - 1] + 3 * bandwidth;
  const share = n > 1 ? i / (n - 1) : 0;
  return {
    name,
    values,
    bandwidth,
    lo: sorted[0] - 3 * bandwidth,
    hi: sorted[sorted.length - 1] + 3 * bandwidth,
    baseline: n - 1 - i,
    color: rampAt(t.seqMarks, share),
  };
});

const xMin = Math.min(...ridges.map((r) => r.lo));
const xMax = Math.max(...ridges.map((r) => r.hi));
const xPad = (xMax - xMin) * PAD_SHARE;
// One shared grid for all ridges; each density is null where it falls below the tail cutoff
const grid = Array.from({ length: KDE_POINTS }, (_, k) => xMin + (k * (xMax - xMin)) / (KDE_POINTS - 1));
const baselines = ridges.map((r) => r.baseline);
const lineSeries = ridges.map((r) => {
  const raw = grid.map((g) => r.values.reduce((s, v) => s + Math.exp(-0.5 * ((g - v) / r.bandwidth) ** 2), 0));
  const peak = Math.max(...raw);
  return {
    type: "line",
    id: r.name,
    label: r.name,
    data: raw.map((v) => (v / peak >= TAIL_CUTOFF ? r.baseline + (v / peak) * PEAK_ROWS : null)),
    area: true,
    baseline: r.baseline,
    color: r.color,
    showMark: false,
    curve: "monotoneX",
  };
});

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
        series={lineSeries}
        margin={{ top: 16, right: 48, bottom: 16, left: 16 }}
        xAxis={[
          {
            scaleType: "linear",
            data: grid,
            min: xMin - xPad,
            max: xMax + xPad,
            label: HIGH,
            height: 64,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: -BASE_PAD_ROWS,
            max: n - 1 + PEAK_ROWS + TOP_PAD_ROWS,
            tickInterval: baselines,
            valueFormatter: (v) => ridges.find((r) => r.baseline === Math.round(v))?.name ?? "",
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
          "& .MuiLineChart-area": { fillOpacity: 0.92, stroke: t.pageBg, strokeWidth: 2, strokeLinejoin: "round" },
          "& .MuiLineChart-line": { strokeWidth: 0 },
        }}
      >
        <AreaPlot />
        <LinePlot />
        <ChartsXAxis />
        <ChartsYAxis />
      </ChartsContainer>
    </div>
  );
}
