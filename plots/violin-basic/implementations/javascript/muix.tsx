// anyplot.ai
// violin-basic: Basic Violin Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { AreaPlot, LinePlot, MarkPlot } from "@mui/x-charts/LineChart";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";

const t = window.ANYPLOT_TOKENS;
const TITLE = "violin-basic · javascript · muix · anyplot.ai";
const TITLE_HEIGHT = 56;

// Constants
const GRID_N = 140; // KDE evaluation points per violin
const TAIL_BANDWIDTHS = 1.5; // the density falls below ~4 % of its peak this far past the data

// Columns: set these to your data's column names
const CLASS_GROUP = "Class group"; // role: category
const SCORE = "Exam score (%)"; // role: value

// Data: replace this block with your own records, one object per row
// Exam scores for four class groups, each shaped differently so the density
// carries what a box plot would hide: unimodal, narrow, bimodal, skewed.
let seed = 42;
const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const normal = (mean, sd) => mean + sd * Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
const groupShapes = [
  ["Class 10A", () => normal(74, 8)],
  ["Honors section", () => normal(88, 3.5)],
  ["Evening course", () => (rand() < 0.45 ? normal(62, 5) : normal(82, 4))],
  ["Remedial track", () => 90 - 28 * Math.pow(rand(), 2.4) + normal(0, 2)],
];
const data = groupShapes.flatMap(([group, draw]) =>
  Array.from({ length: 220 }, () => {
    let score = draw();
    while (score < 50 || score > 99) score = draw(); // redraw out-of-range scores
    return { [CLASS_GROUP]: group, [SCORE]: Math.round(score * 10) / 10 };
  }),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CLASS_GROUP]))];

// Per group: Tukey box stats and a Gaussian KDE (Silverman bandwidth) normalized
// to its own peak. The density ends 1.5 bandwidths past the data, where it is
// nearly zero, so each violin tapers just beyond its data instead of being cut flat.
const HALF_WIDTH = 0.44; // violin half-width in group units (groups sit 1 apart)
const stats = categories.map((cat) => {
  const values = data
    .filter((d) => d[CLASS_GROUP] === cat && d[SCORE] != null)
    .map((d) => d[SCORE])
    .sort((a, b) => a - b);
  const n = values.length;
  const quantile = (q) => {
    const pos = (n - 1) * q;
    const base = Math.floor(pos);
    return values[base] + (pos - base) * ((values[base + 1] ?? values[base]) - values[base]);
  };
  const [q1, median, q3] = [0.25, 0.5, 0.75].map(quantile);
  const inliers = values.filter((v) => v >= q1 - 1.5 * (q3 - q1) && v <= q3 + 1.5 * (q3 - q1));
  const mean = values.reduce((a, b) => a + b, 0) / n;
  const sd = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1));
  const bandwidth = 0.9 * sd * Math.pow(n, -0.2);
  return {
    values,
    bandwidth,
    q1,
    median,
    q3,
    whiskerLow: inliers[0],
    whiskerHigh: inliers[inliers.length - 1],
    lo: values[0] - TAIL_BANDWIDTHS * bandwidth,
    hi: values[n - 1] + TAIL_BANDWIDTHS * bandwidth,
  };
});

const gridMin = Math.min(...stats.map((s) => s.lo));
const gridMax = Math.max(...stats.map((s) => s.hi));
const scorePad = (gridMax - gridMin) * 0.03;

// One shared score grid: an even sweep plus every summary value, so each box,
// whisker and median line starts and ends exactly on its statistic.
const scores = [
  ...new Set([
    ...Array.from({ length: GRID_N }, (_, k) => gridMin + (k * (gridMax - gridMin)) / (GRID_N - 1)),
    ...stats.flatMap((s) => [s.q1, s.median, s.q3, s.whiskerLow, s.whiskerHigh, s.lo, s.hi]),
  ]),
].sort((a, b) => a - b);

// Each violin is a stacked area pair: an invisible offset up to the lower edge
// plus a band twice the density wide, so the filled band is the mirrored density.
// Whisker, quartile box and median are line series that exist only inside their range.
const series = stats.flatMap((s, i) => {
  const center = i + 1;
  const raw = scores.map((x) =>
    x < s.lo || x > s.hi ? 0 : s.values.reduce((sum, v) => sum + Math.exp(-0.5 * ((x - v) / s.bandwidth) ** 2), 0),
  );
  const peak = Math.max(...raw);
  const inside = scores.map((x) => x >= s.lo && x <= s.hi);
  const half = raw.map((r) => (r / peak) * HALF_WIDTH);
  const within = (from, to) => scores.map((x) => (x >= from && x <= to ? center : null));
  const color = t.palette[i];
  return [
    { id: `edge${i}`, data: half.map((h, k) => (inside[k] ? center - h : null)), stack: `violin${i}`, color, showMark: false },
    { id: `body${i}`, data: half.map((h, k) => (inside[k] ? 2 * h : null)), stack: `violin${i}`, area: true, color, showMark: false },
    { id: `whisker${i}`, data: within(s.whiskerLow, s.whiskerHigh), color: t.ink, showMark: false },
    { id: `box${i}`, data: within(s.q1, s.q3), color: t.ink, showMark: false },
    { id: `median${i}`, data: scores.map((x) => (x === s.median ? center : null)), color: t.pageBg, showMark: true },
  ];
});

// The median is drawn by the mark slot: a short page-colored bar across the box.
function MedianMark({ x, y }) {
  return <line x1={x} x2={x} y1={y - 11} y2={y + 11} stroke={t.pageBg} strokeWidth={3} />;
}

export default function Chart() {
  const chartHeight = window.ANYPLOT_SIZE.height - TITLE_HEIGHT;

  return (
    <div style={{ width: window.ANYPLOT_SIZE.width, height: window.ANYPLOT_SIZE.height }}>
      <div
        style={{
          height: TITLE_HEIGHT,
          lineHeight: `${TITLE_HEIGHT}px`,
          paddingLeft: 24,
          fontSize: 22,
          fontWeight: 500,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsContainer
        width={window.ANYPLOT_SIZE.width}
        height={chartHeight}
        series={series.map((s) => ({ ...s, type: "line", curve: "linear" }))}
        skipAnimation
        margin={{ top: 16, right: 50, bottom: 16, left: 24 }}
        xAxis={[
          {
            id: "scores",
            scaleType: "linear",
            data: scores,
            min: gridMin - scorePad,
            max: gridMax + scorePad,
            height: 64,
            label: SCORE,
            labelStyle: { fontSize: 16 },
            tickLabelStyle: { fontSize: 16 },
          },
        ]}
        yAxis={[
          {
            id: "groups",
            scaleType: "linear",
            min: 0.45,
            max: categories.length + 0.55,
            reverse: true,
            tickInterval: categories.map((_, i) => i + 1),
            valueFormatter: (v) => categories[v - 1] ?? "",
            width: 160,
            label: CLASS_GROUP,
            labelStyle: { fontSize: 16 },
            tickLabelStyle: { fontSize: 16 },
          },
        ]}
        sx={{
          // line series order per violin: edge, body, whisker, box, median
          "& .MuiLineChart-area": { fillOpacity: 0.6 },
          "& g:nth-of-type(5n+1) > .MuiLineChart-line, & g:nth-of-type(5n+2) > .MuiLineChart-line": { strokeWidth: 1.75 },
          "& g:nth-of-type(5n+3) > .MuiLineChart-line": { strokeWidth: 1.5 },
          "& g:nth-of-type(5n+4) > .MuiLineChart-line": { strokeWidth: 22, strokeLinecap: "butt" },
        }}
      >
        <ChartsGrid vertical sx={{ "& .MuiChartsGrid-line": { stroke: t.grid, opacity: 0.2 } }} />
        <AreaPlot />
        <LinePlot />
        <MarkPlot slots={{ mark: MedianMark }} />
        <ChartsXAxis axisId="scores" />
        <ChartsYAxis axisId="groups" disableTicks />
      </ChartsContainer>
    </div>
  );
}
