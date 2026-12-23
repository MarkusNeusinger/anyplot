// anyplot.ai
// density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import { LineChart } from "@mui/x-charts/LineChart";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants: egg grading thresholds (small below, large from), and the normal distribution's formulas
const LOWER_CUT = 53; // g — eggs below are graded "small"
const UPPER_CUT = 63; // g — eggs from here up are graded "large"
const normalPdf = (x: number, mu: number, sd: number) =>
  Math.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * Math.sqrt(2 * Math.PI));
// Standard normal CDF via the Abramowitz–Stegun 7.1.26 erf approximation (error below 1.5e-7)
const normalCdf = (z: number) => {
  const u = Math.abs(z) / Math.SQRT2;
  const k = 1 / (1 + 0.3275911 * u);
  const poly = k * (0.254829592 + k * (-0.284496736 + k * (1.421413741 + k * (-1.453152027 + k * 1.061405429))));
  const erf = 1 - poly * Math.exp(-u * u);
  return z >= 0 ? 0.5 * (1 + erf) : 0.5 * (1 - erf);
};

// Columns: set these to your data's column names
const WEIGHT = "Egg weight (g)"; // role: x
const DENSITY = "Probability density (per g)"; // role: density

// Data: replace this block with your own records, one object per row
const data = (() => {
  const mean = 58; // g, a laying flock's average egg weight
  const sd = 5; // g
  const rows = 400;
  const xs = Array.from({ length: rows + 1 }, (_, i) => mean - 4 * sd + (8 * sd * i) / rows);
  [LOWER_CUT, UPPER_CUT].forEach((c) => {
    if (!xs.some((x) => Math.abs(x - c) < 1e-9)) xs.push(c);
  });
  return xs
    .sort((a, b) => a - b)
    .map((x) => ({ [WEIGHT]: Math.round(x * 1000) / 1000, [DENSITY]: normalPdf(x, mean, sd) }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[WEIGHT] != null && d[DENSITY] != null).sort((a, b) => a[WEIGHT] - b[WEIGHT]);
const xs = rows.map((d) => d[WEIGHT]);
const ys = rows.map((d) => d[DENSITY]);

// Mean and standard deviation recovered from the curve itself (trapezoid moments)
let area = 0;
let m1 = 0;
let m2 = 0;
for (let i = 1; i < xs.length; i++) {
  const dx = xs[i] - xs[i - 1];
  const xm = (xs[i] + xs[i - 1]) / 2;
  const ym = (ys[i] + ys[i - 1]) / 2;
  area += ym * dx;
  m1 += xm * ym * dx;
  m2 += xm * xm * ym * dx;
}
const mu = m1 / area;
const sigma = Math.sqrt(Math.max(m2 / area - mu * mu, 0));
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const peak = Math.max(...ys);
const densityAt = (x: number) => ys[xs.reduce((best, v, i) => (Math.abs(v - x) < Math.abs(xs[best] - x) ? i : best), 0)];

// Probabilities from the CDF, so each tail includes the part beyond the end of the axis
const pLower = normalCdf((LOWER_CUT - mu) / sigma);
const pUpper = 1 - normalCdf((UPPER_CUT - mu) / sigma);
const pMiddle = 1 - pLower - pUpper;
const pct = (p: number) => `${(100 * p).toFixed(1)}%`;
const fmt = (v: number) => (Number.isInteger(Math.round(v * 10) / 10) ? v.toFixed(0) : v.toFixed(1));

const tails = [
  { id: "lower", cut: LOWER_CUT, side: -1, color: t.palette[0], name: `Small · under ${fmt(LOWER_CUT)} g`, p: pLower },
  { id: "upper", cut: UPPER_CUT, side: 1, color: t.palette[1], name: `Large · ${fmt(UPPER_CUT)} g and over`, p: pUpper },
].filter((tail) => tail.cut > xMin && tail.cut < xMax);

// Ticks at every standard deviation step, plus the cut-offs
const sdTicks = Array.from({ length: 9 }, (_, k) => mu + (k - 4) * sigma).filter((v) => v >= xMin - 1e-9 && v <= xMax + 1e-9);
const ticks = [...sdTicks, ...tails.map((tail) => tail.cut)]
  .sort((a, b) => a - b)
  .filter((v, i, arr) => i === 0 || Math.abs(v - arr[i - 1]) > sigma * 0.2);

const TITLE = "density-normal-shaded · javascript · muix · anyplot.ai";
const TITLE_H = 58;

function ProbabilityLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  const sx = (v: number) => xScale(v) as number;
  const sy = (v: number) => yScale(v) as number;
  const middle = `Medium · ${fmt(LOWER_CUT)} to ${fmt(UPPER_CUT)} g: ${pct(pMiddle)} of eggs`;
  return (
    <g>
      {tails.map((tail) => {
        const x = sx(tail.cut) + tail.side * 18;
        const y = sy(densityAt(tail.cut) + peak * 0.16);
        const anchor = tail.side < 0 ? "end" : "start";
        return (
          <g key={tail.id}>
            <text x={x} y={y} textAnchor={anchor} fill={t.ink} fontSize={18} fontWeight={700}>
              {pct(tail.p)} of eggs in this tail
            </text>
            <text x={x} y={y + 24} textAnchor={anchor} fill={t.inkSoft} fontSize={16}>
              {tail.name}
            </text>
          </g>
        );
      })}
      <text x={sx(mu)} y={sy(peak * 0.42)} textAnchor="middle" fill={t.ink} fontSize={17} fontWeight={600}>
        {middle}
      </text>
      {tails.length === 2 && (
        <text x={sx(mu)} y={sy(peak * 0.42) + 26} textAnchor="middle" fill={t.inkSoft} fontSize={16}>
          {`Both shaded tails together: ${pct(pLower + pUpper)}`}
        </text>
      )}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, display: "flex", alignItems: "center", px: "40px", pt: "10px" }}>
        <Typography sx={{ color: t.ink, fontSize: "22px", fontWeight: 600, lineHeight: 1 }}>{TITLE}</Typography>
      </Box>
      <LineChart
        width={width}
        height={height - TITLE_H}
        skipAnimation
        hideLegend
        grid={{ horizontal: true }}
        margin={{ top: 24, bottom: 16, left: 24, right: 48 }}
        xAxis={[
          {
            data: xs,
            scaleType: "linear",
            min: xMin,
            max: xMax,
            tickInterval: ticks,
            valueFormatter: (v: number) => fmt(v),
            label: WEIGHT,
            height: 72,
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            labelStyle: { fontSize: 17, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            min: 0,
            width: 96,
            label: DENSITY,
            valueFormatter: (v: number) => v.toFixed(3),
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            labelStyle: { fontSize: 17, fill: t.ink },
          },
        ]}
        series={[
          ...tails.map((tail) => ({
            id: tail.id,
            label: tail.name,
            data: xs.map((x, i) => (tail.side < 0 ? x <= tail.cut : x >= tail.cut) ? ys[i] : null),
            color: tail.color,
            area: true,
            baseline: 0,
            showMark: false,
            connectNulls: false,
          })),
          { id: "curve", label: DENSITY, data: ys, color: t.ink, showMark: false },
        ]}
        sx={{
          "& .MuiLineChart-area": { fillOpacity: 0.55 },
          '& .MuiLineChart-line[data-series="curve"]': { strokeWidth: 3 },
          '& .MuiLineChart-line[data-series="lower"], & .MuiLineChart-line[data-series="upper"]': { strokeWidth: 0 },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
        }}
      >
        {tails.map((tail) => (
          <ChartsReferenceLine
            key={tail.id}
            x={tail.cut}
            label={`cut-off ${fmt(tail.cut)} g`}
            labelAlign="start"
            lineStyle={{ stroke: t.inkSoft, strokeWidth: 2, strokeDasharray: "8 6" }}
            labelStyle={{ fontSize: 15, fill: t.inkSoft }}
          />
        ))}
        <ProbabilityLabels />
      </LineChart>
    </Box>
  );
}
