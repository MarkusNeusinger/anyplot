// anyplot.ai
// contour-basic: Basic Contour Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { PiecewiseColorLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { useXScale, useYScale, useZColorScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const LEVEL_COUNT = 9; // filled bands between the field's minimum and maximum, evenly stepped
const INK_DARK = "#1A1A17"; // isoline ink on light bands
const INK_LIGHT = "#FAF8F1"; // isoline ink on dark bands
const LABEL_EVERY = 2; // every second isoline carries its value once per summit

// Columns: set these to your data's column names
const EASTING = "Easting (km)"; // role: x
const NORTHING = "Northing (km)"; // role: y
const ELEVATION = "Elevation (km)"; // role: z

// Data: replace this block with your own records, one object per grid point
// Terrain of a 6 × 6 km survey square: two summits joined by a low diagonal ridge, sampled on a 100 × 100 grid
const data = (() => {
  const gridSize = 100;
  const halfSpan = 3;
  const rows: Record<string, number>[] = [];
  for (let j = 0; j < gridSize; j += 1) {
    const y = -halfSpan + (2 * halfSpan * j) / (gridSize - 1);
    for (let i = 0; i < gridSize; i += 1) {
      const x = -halfSpan + (2 * halfSpan * i) / (gridSize - 1);
      const northSummit = Math.exp(-((x - 1) ** 2 + (y - 0.5) ** 2) * 1.5);
      const southSummit = 0.92 * Math.exp(-((x + 1) ** 2 + (y + 1) ** 2) * 2.0);
      const ridge = 0.175 * Math.exp(-((x - y) ** 2) * 0.8);
      rows.push({ [EASTING]: x, [NORTHING]: y, [ELEVATION]: northSummit + southSummit + ridge });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Regular grid rebuilt from the records: sorted coordinates, z indexed as zGrid[row][column]
const xs = [...new Set(data.map((d) => d[EASTING]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[NORTHING]))].sort((a, b) => a - b);
const xIndex = new Map(xs.map((v, i) => [v, i]));
const yIndex = new Map(ys.map((v, j) => [v, j]));
const zGrid = ys.map(() => xs.map(() => NaN));
data.forEach((d) => {
  zGrid[yIndex.get(d[NORTHING])!][xIndex.get(d[EASTING])!] = d[ELEVATION];
});
const zValues = data.map((d) => d[ELEVATION]).filter((v) => Number.isFinite(v));
const zMin = Math.min(...zValues);
const zMax = Math.max(...zValues);
const levelStep = (zMax - zMin) / LEVEL_COUNT;
const levels = Array.from({ length: LEVEL_COUNT }, (_, k) => zMin + k * levelStep);
const thresholds = levels.slice(1);

// Imprint sequential ramp for fields (the theme's stops), sampled in one even step per band
const rampAt = (stops: [number, string][], v: number) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const bandColors = levels.map((_, k) => rampAt(t.seqFields, k / (LEVEL_COUNT - 1)));

// Isoline ink per level: dark or light, whichever contrasts more with the weaker of the two bands it separates
const luminance = (hex: string) =>
  [0, 1, 2]
    .map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((s, c, k) => s + c * [0.2126, 0.7152, 0.0722][k], 0);
const contrast = (a: string, b: string) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);
const isolineInks = thresholds.map((_, j) => {
  const weakest = (ink: string) => Math.min(contrast(ink, bandColors[j]), contrast(ink, bandColors[j + 1]));
  return weakest(INK_DARK) >= weakest(INK_LIGHT) ? INK_DARK : INK_LIGHT;
});

// Marching triangles: each grid cell splits into four triangles around its centre, which resolves
// saddles; per level, the part of every triangle at or above the level and the cut along the level
type Pt = { x: number; y: number; z: number };
const triangles: Pt[][] = [];
// Grids finer than 100 points per axis are walked with a stride, which keeps the SVG light
const stride = Math.max(1, Math.ceil(Math.max(xs.length, ys.length) / 100));
for (let j = 0; j < ys.length - 1; j += stride) {
  for (let i = 0; i < xs.length - 1; i += stride) {
    const i2 = Math.min(i + stride, xs.length - 1);
    const j2 = Math.min(j + stride, ys.length - 1);
    const sw = { x: xs[i], y: ys[j], z: zGrid[j][i] };
    const se = { x: xs[i2], y: ys[j], z: zGrid[j][i2] };
    const ne = { x: xs[i2], y: ys[j2], z: zGrid[j2][i2] };
    const nw = { x: xs[i], y: ys[j2], z: zGrid[j2][i] };
    const centre = { x: (sw.x + se.x) / 2, y: (sw.y + nw.y) / 2, z: (sw.z + se.z + ne.z + nw.z) / 4 };
    [[sw, se], [se, ne], [ne, nw], [nw, sw]].forEach(([a, b]) => {
      if ([a.z, b.z, centre.z].every((z) => Number.isFinite(z))) triangles.push([a, b, centre]);
    });
  }
}
const bandPolygons: { x: number; y: number }[][][] = [];
const isolines: { x: number; y: number }[][][] = [];
levels.forEach((level) => {
  const polys: { x: number; y: number }[][] = [];
  const cuts: { x: number; y: number }[][] = [];
  triangles.forEach((tri) => {
    const inside = tri.map((p) => p.z >= level);
    const count = inside.filter(Boolean).length;
    if (count === 0) return;
    if (count === 3) {
      polys.push(tri);
      return;
    }
    // Walk the three edges; keep inside vertices and the level crossing on every edge that changes side
    const ring: { x: number; y: number }[] = [];
    const cut: { x: number; y: number }[] = [];
    tri.forEach((p, k) => {
      const q = tri[(k + 1) % 3];
      if (inside[k]) ring.push(p);
      if (inside[k] !== inside[(k + 1) % 3]) {
        const r = (level - p.z) / (q.z - p.z);
        const crossing = { x: p.x + r * (q.x - p.x), y: p.y + r * (q.y - p.y) };
        ring.push(crossing);
        cut.push(crossing);
      }
    });
    polys.push(ring);
    cuts.push(cut);
  });
  bandPolygons.push(polys);
  isolines.push(cuts);
});

// Summits: grid points at least as high as all eight neighbours and in the upper half of the range
const summits: Pt[] = [];
zGrid.forEach((row, j) =>
  row.forEach((z, i) => {
    const near = [-1, 0, 1].flatMap((dj) => [-1, 0, 1].map((di) => zGrid[j + dj]?.[i + di] ?? -Infinity));
    if (z >= Math.max(...near) && z > zMin + (zMax - zMin) / 2) summits.push({ x: xs[i], y: ys[j], z });
  }),
);

// Labels: each labelled isoline gets one label per summit it rings, on the cut whose direction from
// the summit is closest to a target angle; the angle steps with the level so labels do not stack
const labels: { x: number; y: number; text: string; k: number }[] = [];
levels.forEach((level, k) => {
  if (k === 0 || k % LABEL_EVERY !== 0) return;
  summits.forEach((s, si) => {
    if (s.z < level) return;
    const target = ((si * 150 + (k / LABEL_EVERY) * 70 + 20) * Math.PI) / 180;
    let best: { x: number; y: number } | null = null;
    let bestGap = Infinity;
    isolines[k].forEach(([a, b]) => {
      const m = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      const owner = summits.reduce((o, c) => (Math.hypot(c.x - m.x, c.y - m.y) < Math.hypot(o.x - m.x, o.y - m.y) ? c : o));
      if (owner !== s) return;
      const gap = Math.abs(Math.atan2(Math.sin(Math.atan2(m.y - s.y, m.x - s.x) - target), Math.cos(Math.atan2(m.y - s.y, m.x - s.x) - target)));
      if (gap < bestGap) [best, bestGap] = [m, gap];
    });
    if (best) labels.push({ ...best, text: level.toFixed(2), k });
  });
});

// Layout: equal px per km on both axes, the map centred with its colour bar beside it
const { width: W, height: H } = window.ANYPLOT_SIZE;
const HEADER_H = 84;
const X_AXIS_H = 60;
const Y_AXIS_W = 72;
const MARGIN = { top: 16, bottom: 20, left: 24, right: 28 };
const LEGEND_W = 140;
const xSpan = xs[xs.length - 1] - xs[0];
const ySpan = ys[ys.length - 1] - ys[0];
const plotH = Math.min(H - HEADER_H - X_AXIS_H - MARGIN.top - MARGIN.bottom, ((W - LEGEND_W - Y_AXIS_W - MARGIN.left - MARGIN.right) * ySpan) / xSpan);
const plotW = (plotH * xSpan) / ySpan;
const surfaceW = MARGIN.left + Y_AXIS_W + plotW + MARGIN.right;
const surfaceH = MARGIN.top + plotH + X_AXIS_H + MARGIN.bottom;

const TITLE = "Survey Terrain · contour-basic · javascript · muix · anyplot.ai";
const subtitle = `${xs.length} × ${ys.length} grid points · ${thresholds.length} isolines evenly stepped by ${levelStep.toFixed(2)}`;

function ContourLayer() {
  const xScale = useXScale();
  const yScale = useYScale();
  // Band fills come from the zAxis piecewise colorMap, the same scale the colour bar reads
  const colorScale = useZColorScale()!;
  const toPath = (shapes: { x: number; y: number }[][], close: boolean) =>
    shapes
      .map((shape) => shape.map((p, k) => `${k === 0 ? "M" : "L"}${xScale(p.x)!.toFixed(1)},${yScale(p.y)!.toFixed(1)}`).join("") + (close ? "Z" : ""))
      .join("");
  return (
    <g>
      {bandPolygons.map((polys, k) => {
        const fill = String(colorScale(levels[k] + levelStep / 2));
        const upper = k < LEVEL_COUNT - 1 ? levels[k] + levelStep : zMax;
        return (
          <path key={`band-${k}`} d={toPath(polys, true)} fill={fill} stroke={fill} strokeWidth={0.75}>
            <title>{`${ELEVATION}: ${levels[k].toFixed(2)} – ${upper.toFixed(2)}`}</title>
          </path>
        );
      })}
      {isolines.slice(1).map((cuts, j) => (
        <path key={`iso-${j}`} d={toPath(cuts, false)} fill="none" stroke={isolineInks[j]} strokeWidth={1.6} strokeLinecap="round" />
      ))}
      {labels.map((l) => (
        <g key={`label-${l.k}-${l.x}-${l.y}`} transform={`translate(${xScale(l.x)!.toFixed(1)},${yScale(l.y)!.toFixed(1)})`}>
          <rect x={-21} y={-10} width={42} height={20} rx={10} fill={t.pageBg} stroke={t.inkSoft} strokeWidth={0.75} />
          <text textAnchor="middle" dominantBaseline="central" fontSize={13} fontWeight={600} fill={t.ink}>
            {l.text}
          </text>
        </g>
      ))}
    </g>
  );
}

export default function Chart() {
  return (
    <Box sx={{ width: W, height: H, bgcolor: t.pageBg, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <Box sx={{ height: HEADER_H, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: "6px", pt: "8px" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, lineHeight: 1.2 }}>{subtitle}</Typography>
      </Box>
      {/* The spare height below the header is split evenly above and below the map */}
      <Box sx={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <ChartsDataProvider
          width={surfaceW}
          height={surfaceH}
          series={[]}
          skipAnimation
          margin={MARGIN}
          xAxis={[
            {
              id: "x",
              scaleType: "linear",
              min: xs[0],
              max: xs[xs.length - 1],
              label: EASTING,
              height: X_AXIS_H,
              labelStyle: { fontSize: 16, fill: t.ink },
              tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            },
          ]}
          yAxis={[
            {
              id: "y",
              scaleType: "linear",
              min: ys[0],
              max: ys[ys.length - 1],
              label: NORTHING,
              width: Y_AXIS_W,
              labelStyle: { fontSize: 16, fill: t.ink },
              tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            },
          ]}
          zAxis={[{ id: "z", colorMap: { type: "piecewise", thresholds, colors: bandColors } }]}
        >
          <ChartsWrapper
            legendPosition={{ vertical: "middle", horizontal: "end" }}
            legendDirection="vertical"
            sx={{ width: surfaceW + LEGEND_W, height: surfaceH }}
          >
            <Box sx={{ gridArea: "legend", width: LEGEND_W, display: "flex", flexDirection: "column", alignItems: "flex-start", gap: "10px" }}>
              <Typography sx={{ fontSize: 16, fontWeight: 500, color: t.ink }}>{ELEVATION}</Typography>
              <PiecewiseColorLegend
                axisDirection="z"
                axisId="z"
                direction="vertical"
                labelPosition="inline-end"
                markType="square"
                labelFormatter={({ min, max }) => `${Number(min ?? zMin).toFixed(2)} – ${Number(max ?? zMax).toFixed(2)}`}
                sx={{ fontSize: 14, color: t.inkSoft, gap: "6px" }}
              />
            </Box>
            <ChartsSurface
              sx={{
                "& .MuiChartsAxis-line": { stroke: t.inkSoft },
                "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
              }}
            >
              <ContourLayer />
              <ChartsXAxis axisId="x" />
              <ChartsYAxis axisId="y" />
            </ChartsSurface>
          </ChartsWrapper>
        </ChartsDataProvider>
      </Box>
    </Box>
  );
}
