// anyplot.ai
// bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { BarChart } from "@mui/x-charts/BarChart";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const FACILITY = "Leisure facility"; // role: category
const VISITORS = "Visitors on the day"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [FACILITY]: "Climbing hall", [VISITORS]: 185 },
  { [FACILITY]: "Bowling alley", [VISITORS]: 240 },
  { [FACILITY]: "Mini golf course", [VISITORS]: 95 },
  { [FACILITY]: "Skate park", [VISITORS]: 60 },
  { [FACILITY]: "Ice rink", [VISITORS]: 0 },
  { [FACILITY]: "Tennis courts", [VISITORS]: 130 },
  { [FACILITY]: "Lakeside lido", [VISITORS]: 3120 },
  { [FACILITY]: "Disc golf park", [VISITORS]: 40 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => String(d[FACILITY]));
const values = data.map((d) => (d[VISITORS] == null ? null : Number(d[VISITORS])));
const known = values.filter((v) => v != null).sort((a, b) => a - b);

// The skipped range: the widest gap between the sorted values
let gapAt = 0;
for (let i = 1; i < known.length; i++) {
  if (known[i] - known[i - 1] > known[gapAt + 1] - known[gapAt]) gapAt = i - 1;
}
const belowMax = known[gapAt] ?? 0;
const aboveMin = known[gapAt + 1] ?? belowMax;
const peak = known[known.length - 1] ?? 0;

// One tick step for both parts: a 1-2-5 step that splits the lower part into about five
const raw = Math.max(belowMax, 1) / 5;
const mag = 10 ** Math.floor(Math.log10(raw));
const f = raw / mag;
const step = (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * mag;

// Limits on whole ticks, clearly inside the gap (at least a quarter step from each value)
let lowerTop = (Math.floor(belowMax / step) + 1) * step;
if (lowerTop - belowMax < step / 4) lowerTop += step;
let upperBottom = Math.floor(aboveMin / step) * step;
if (aboveMin - upperBottom < step / 4) upperBottom -= step;
const upperTop = upperBottom + Math.max(Math.ceil((peak - upperBottom) / step) + 1, 2) * step;
const isCut = (v) => v != null && v > lowerTop;

const ticks = (from, to) => Array.from({ length: Math.round((to - from) / step) + 1 }, (_, i) => from + i * step);
const fmt = (v) => (v == null ? "" : v.toLocaleString("en-US"));

// Equal length per unit on both sides of the gap
const HEADER = 92;
const GAP = 36;
const Y_BAND = 96;
const X_BAND = 64;
const upperMargin = { top: 10, bottom: GAP / 2, left: 24, right: 40 };
const lowerMargin = { top: GAP / 2, bottom: 10, left: 24, right: 40 };
const plotSpace = SIZE.height - HEADER - upperMargin.top - upperMargin.bottom - lowerMargin.top - lowerMargin.bottom - X_BAND;
const pxPerUnit = plotSpace / (lowerTop + (upperTop - upperBottom));
const upperHeight = Math.round((upperTop - upperBottom) * pxPerUnit) + upperMargin.top + upperMargin.bottom;
const lowerHeight = SIZE.height - HEADER - upperHeight;

const tickStyle = { fontSize: 16, fill: t.inkSoft };
const labelStyle = { fontSize: 18, fill: t.ink };

// Break marks: one gently sloped slash on the axis and on every cut bar, at this part's cut end
function BreakMarks({ edge }) {
  const xScale = useXScale();
  const yScale = useYScale();
  const area = useDrawingArea();
  const y = edge === "top" ? yScale(lowerTop) : yScale(upperBottom);
  const slash = (x0, x1) => <line x1={x0} y1={y + 5} x2={x1} y2={y - 5} stroke={t.inkSoft} strokeWidth={3} strokeLinecap="round" />;
  return (
    <g>
      {slash(area.left - 11, area.left + 11)}
      {categories.map((c, i) =>
        isCut(values[i]) ? <g key={c}>{slash(xScale(c) - 6, xScale(c) + xScale.bandwidth() + 6)}</g> : null,
      )}
    </g>
  );
}

const shared = {
  width: SIZE.width,
  colors: t.palette,
  skipAnimation: true,
  hideLegend: true,
  grid: { horizontal: true },
  sx: { "& .MuiChartsGrid-line": { stroke: t.grid }, "& .MuiBarChart-label": { fontSize: 17, fontWeight: 600, fill: t.ink, dominantBaseline: "auto", transform: "translateY(-8px)" } },
};

export default function Chart() {
  return (
    <Box sx={{ width: SIZE.width, height: SIZE.height, bgcolor: t.pageBg }}>
      <Box sx={{ height: HEADER, pl: `${Y_BAND + 24}px`, pt: "14px" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.3 }}>
          bar-broken-axis · javascript · muix · anyplot.ai
        </Typography>
        <Typography sx={{ fontSize: 16, color: t.inkSoft, lineHeight: 1.6 }}>
          {`Visitors at municipal leisure facilities on one summer Saturday · Axis skips ${fmt(lowerTop)} to ${fmt(upperBottom)}`}
        </Typography>
      </Box>
      <BarChart
        {...shared}
        height={upperHeight}
        margin={upperMargin}
        xAxis={[{ scaleType: "band", data: categories, position: "none", categoryGapRatio: 0.35 }]}
        yAxis={[
          { min: upperBottom, max: upperTop, tickInterval: ticks(upperBottom, upperTop), valueFormatter: fmt, width: Y_BAND, tickLabelStyle: tickStyle },
        ]}
        series={[
          {
            id: "upper",
            label: VISITORS,
            data: values.map((v) => (isCut(v) ? v : null)),
            valueFormatter: fmt,
            barLabel: (item) => (isCut(item.value) ? fmt(item.value) : null),
            barLabelPlacement: "outside",
          },
        ]}
      >
        <BreakMarks edge="bottom" />
      </BarChart>
      <BarChart
        {...shared}
        height={lowerHeight}
        margin={lowerMargin}
        xAxis={[
          { scaleType: "band", data: categories, label: FACILITY, height: X_BAND, categoryGapRatio: 0.35, tickLabelStyle: tickStyle, labelStyle },
        ]}
        yAxis={[
          {
            min: 0,
            max: lowerTop,
            tickInterval: ticks(0, lowerTop),
            valueFormatter: fmt,
            label: VISITORS,
            width: Y_BAND,
            tickLabelStyle: tickStyle,
            labelStyle,
          },
        ]}
        series={[
          {
            id: "lower",
            label: VISITORS,
            data: values,
            valueFormatter: fmt,
            barLabel: (item) => (item.value == null || isCut(item.value) ? null : fmt(item.value)),
            barLabelPlacement: "outside",
          },
        ]}
      >
        <BreakMarks edge="top" />
      </BarChart>
    </Box>
  );
}
