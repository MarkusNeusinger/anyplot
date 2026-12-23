// anyplot.ai
// stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const STEM_HALF = 1.2; // half the stem column's width, in leaf cells; the dividing lines sit here
const LEAD = 0.75; // gap between a dividing line and the first leaf, in leaf cells
const BLOCK_GAP = 1.2; // gap between two leaf blocks on the same side, in leaf cells
const MIN_SLOTS = 10; // each side has room for at least this many leaves, so short rows stay short
const MAX_CELL = 46; // widest leaf cell in CSS px, keeps the digits close like printed text
const HEADER_H = 64;
const LABEL_H = 48;
const KEY_H = 56;
const SIDE_PAD = 48;

// Columns: set these to your data's column names
const BUILD_DAYS = "Build time (days)"; // role: value
const SUBDIVISION = "Subdivision"; // role: group

// Data: replace this block with your own records, one object per row
// Days from foundation pour to final inspection for new single-family homes in two subdivisions
const willowCreek = [131, 118, 142, 127, 155, 138, 124, 146, 133, 149, 142, 161, 135, 147, 172, 139, 151, 158, 144, 167, 153, 193, 156, 164, 176];
const stonebridge = [162, 149, 171, 157, 134, 168, 145, 183, 159, 165, 152, 177, 141, 174, 188, 163, 153, 169, 197, 158, 175, 166, 186, 179];
const data = [
  ...willowCreek.map((days) => ({ [BUILD_DAYS]: days, [SUBDIVISION]: "Willow Creek" })),
  ...stonebridge.map((days) => ({ [BUILD_DAYS]: days, [SUBDIVISION]: "Stonebridge" })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[BUILD_DAYS] != null && Number.isFinite(Number(d[BUILD_DAYS])));
const hasGroup = rows.some((d) => d[SUBDIVISION] != null);
const groupOf = (d) => (hasGroup ? String(d[SUBDIVISION] ?? "Missing") : BUILD_DAYS);
const groups = [...new Set(rows.map(groupOf))];

// Leaf unit: a power of ten that splits the data's span into about ten stems; finer values round to it
const values = rows.map((d) => Number(d[BUILD_DAYS]));
const lo = Math.min(...values);
const hi = Math.max(...values);
const unit = 10 ** Math.floor(Math.log10((hi - lo || Math.abs(hi) || 1) / 10));
const decimals = Math.max(0, -Math.round(Math.log10(unit)));
const split = (v) => {
  const r = Math.round(v / unit);
  const stem = Math.floor(r / 10);
  return { stem, leaf: r - stem * 10, rounded: (r * unit).toFixed(decimals) };
};
const parts = rows.map((d) => ({ group: groupOf(d), ...split(Number(d[BUILD_DAYS])) }));
const minStem = Math.min(...parts.map((p) => p.stem));
const stems = Array.from({ length: Math.max(...parts.map((p) => p.stem)) - minStem + 1 }, (_, i) => minStem + i);

// Leaves per group and stem, sorted smallest first (outward from the stem)
const leavesOf = (group, stem) =>
  parts
    .filter((p) => p.group === group && p.stem === stem)
    .map((p) => p.leaf)
    .sort((a, b) => a - b);
const longest = (group) => Math.max(MIN_SLOTS, ...stems.map((s) => leavesOf(group, s).length));

// Back to back: the first group reads leftward from the stem, every other group gets a block to the right
const sides = [];
let rightEdge = STEM_HALF;
groups.forEach((group, i) => {
  if (groups.length > 1 && i === 0) {
    sides.push({ group, dir: -1, start: -STEM_HALF, slots: longest(group) });
  } else {
    sides.push({ group, dir: 1, start: rightEdge, slots: longest(group) });
    rightEdge += LEAD + longest(group) + BLOCK_GAP;
  }
});
const leftEdge = groups.length > 1 ? -(STEM_HALF + LEAD + sides[0].slots) : -STEM_HALF;
rightEdge -= BLOCK_GAP;

// Equal leaf cells: the chart is sized so that one data unit on x is one cell in pixels
const { width: W, height: H } = window.ANYPLOT_SIZE;
const cell = Math.min((W - 2 * SIDE_PAD) / (rightEdge - leftEdge), MAX_CELL);
const chartW = cell * (rightEdge - leftEdge);
const chartH = H - HEADER_H - LABEL_H - KEY_H;
const digitSize = Math.min(cell * 0.8, (chartH / stems.length) * 0.62);
const toPx = (x) => (x - leftEdge) * cell;

// One scatter series per group: each leaf is a point at (its slot, its stem row), drawn as its digit
const marks = {
  stems: stems.map((stem, row) => ({ x: 0, y: row, text: String(stem), value: "" })),
};
sides.forEach((side, i) => {
  marks[`group-${i}`] = stems.flatMap((stem, row) =>
    leavesOf(side.group, stem).map((leaf, k) => ({
      x: side.start + side.dir * (LEAD + 0.5 + k),
      y: row,
      text: String(leaf),
      value: `${side.group}: ${((stem * 10 + leaf) * unit).toFixed(decimals)}`,
    })),
  );
});
const series = [
  ...sides.map((side, i) => ({ id: `group-${i}`, label: side.group, color: t.palette[i] })),
  { id: "stems", label: "Stem", color: t.ink },
].map((s) => ({
  ...s,
  type: "scatter" as const,
  data: marks[s.id].map((m, j) => ({ id: j, x: m.x, y: m.y })),
  valueFormatter: (v) => (v ? marks[s.id][v.id].value || marks[s.id][v.id].text : ""),
}));
const dividers = [...new Set(sides.map((side) => side.start))];

// Marker slot: a scatter point drawn as one digit, centred in its cell
function DigitMarker({ seriesId, dataIndex, x, y, color }) {
  const isStem = seriesId === "stems";
  return (
    <text
      x={x}
      y={y}
      textAnchor="middle"
      dominantBaseline="central"
      fontSize={digitSize}
      fontWeight={isStem ? 700 : 500}
      fill={color}
      style={{ fontVariantNumeric: "tabular-nums", fontFamily: "'DejaVu Sans Mono', 'Courier New', monospace" }}
    >
      {marks[seriesId][dataIndex].text}
    </text>
  );
}

const sample = parts[0];
const keyText = `Key: ${sample.stem} | ${sample.leaf} = ${sample.rounded}  ·  ${BUILD_DAYS}`;
const TITLE = "stem-leaf-basic · javascript · muix · anyplot.ai";

export default function Chart() {
  return (
    <Box sx={{ width: W, height: H, bgcolor: t.pageBg, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <Box sx={{ height: HEADER_H, display: "flex", alignItems: "center" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</Typography>
      </Box>
      <Box sx={{ width: chartW, height: LABEL_H, position: "relative" }}>
        <Typography sx={{ position: "absolute", left: toPx(0), bottom: 6, transform: "translateX(-50%)", fontSize: 16, fontWeight: 600, color: t.inkSoft }}>
          Stem
        </Typography>
        {sides.map((side, i) => (
          <Typography
            key={side.group}
            sx={{
              position: "absolute",
              bottom: 6,
              ...(side.dir < 0 ? { right: chartW - toPx(side.start - LEAD) } : { left: toPx(side.start + LEAD) }),
              fontSize: 18,
              fontWeight: 700,
              color: t.palette[i],
              whiteSpace: "nowrap",
            }}
          >
            {side.group}
          </Typography>
        ))}
      </Box>
      <ChartsContainer
        width={chartW}
        height={chartH}
        skipAnimation
        margin={0}
        series={series}
        xAxis={[{ id: "slot", min: leftEdge, max: rightEdge, position: "none" }]}
        yAxis={[{ id: "stem", min: -0.5, max: stems.length - 0.5, reverse: true, position: "none" }]}
      >
        <ScatterPlot slots={{ marker: DigitMarker }} />
        {dividers.map((x) => (
          <ChartsReferenceLine key={x} x={x} lineStyle={{ stroke: t.inkSoft, strokeWidth: 2.5 }} />
        ))}
      </ChartsContainer>
      <Box sx={{ height: KEY_H, display: "flex", alignItems: "center" }}>
        <Typography sx={{ fontSize: 16, color: t.inkSoft, fontVariantNumeric: "tabular-nums" }}>{keyText}</Typography>
      </Box>
    </Box>
  );
}
