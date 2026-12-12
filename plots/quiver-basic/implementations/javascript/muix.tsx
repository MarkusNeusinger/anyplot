// anyplot.ai
// quiver-basic: Basic Quiver Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { LinePlot, MarkPlot } from "@mui/x-charts/LineChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const ARROW_SHARE = 0.85; // the longest arrow as a share of the grid spacing
const PAD_SHARE = 0.03; // padding around the arrow extent, share of the span
const HEAD_PX = 10; // arrow head length, px
const HEAD_ANGLE = 0.4; // half-opening of the arrow head, rad
const HEAD_SHARE = 0.6; // a short arrow's head as a share of its own length
const TITLE_H = 48;
const SUBTITLE_H = 28;
const LEGEND_W = 150;
const X_AXIS_H = 64;
const Y_AXIS_W = 72;
const GAP = 24; // free space around the square drawing area, px

// Columns: set these to your data's column names
const X = "East of storm center (km)"; // role: x
const Y = "North of storm center (km)"; // role: y
const U = "Eastward wind (m/s)"; // role: u
const V = "Northward wind (m/s)"; // role: v

// Data: replace this block with your own records, one object per row
// Cyclonic wind around a low-pressure center (Rankine vortex) on a 15 x 15 grid 1 km apart:
// solid-body rotation inside the 3.2 km core, tangential wind decaying as 1/r outside it,
// 22 m/s at the core radius
const data = Array.from({ length: 15 * 15 }, (_, k) => {
  const x = Math.floor(k / 15) - 7;
  const y = (k % 15) - 7;
  const r = Math.hypot(x, y);
  const speed = r <= 3.2 ? (22 * r) / 3.2 : (22 * 3.2) / r;
  return {
    [X]: x,
    [Y]: y,
    [U]: r === 0 ? 0 : Math.round((-y / r) * speed * 100) / 100,
    [V]: r === 0 ? 0 : Math.round((x / r) * speed * 100) / 100,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => [d[X], d[Y], d[U], d[V]].every(Number.isFinite));
const speeds = rows.map((d) => Math.hypot(d[U], d[V]));
const maxSpeed = Math.max(...speeds);
const xUnit = X.match(/\(([^)]+)\)/)?.[1] ?? "";
const speedUnit = U.match(/\(([^)]+)\)/)?.[1] ?? "";

// Grid spacing: the smallest gap between neighbouring grid coordinates on either axis
const gaps = [X, Y].flatMap((col) => {
  const values = [...new Set(rows.map((d) => d[col]))].sort((a, b) => a - b);
  return values.slice(1).map((v, i) => v - values[i]);
});
const spacing = Math.min(...gaps);

// One length scale for the whole field: the strongest vector spans ARROW_SHARE of a grid cell
const lengthPerSpeed = maxSpeed > 0 ? (ARROW_SHARE * spacing) / maxSpeed : 0;
const arrows = rows.map((d, i) => ({
  x0: d[X],
  y0: d[Y],
  x1: d[X] + d[U] * lengthPerSpeed,
  y1: d[Y] + d[V] * lengthPerSpeed,
  speed: speeds[i],
}));

// Square window over tails and heads, one span on both axes so directions read true
const xs = arrows.flatMap((a) => [a.x0, a.x1]);
const ys = arrows.flatMap((a) => [a.y0, a.y1]);
const span = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) * (1 + 2 * PAD_SHARE);
const xMid = (Math.max(...xs) + Math.min(...xs)) / 2;
const yMid = (Math.max(...ys) + Math.min(...ys)) / 2;

// Imprint sequential ramp (marks stops of the theme) at a value's share 0..1 of its range
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Each arrow is one line series through five points: tail, tip, left wing, tip, right wing.
// The x axis lists every point of every arrow, and a series holds values only at its own five.
// The head length is HEAD_PX on screen at the plot's scale, at most HEAD_SHARE of the arrow.
const sidePx = Math.min(window.ANYPLOT_SIZE.width - LEGEND_W - Y_AXIS_W, window.ANYPLOT_SIZE.height - TITLE_H - SUBTITLE_H - X_AXIS_H) - 2 * GAP;
const unitsPerPx = span / sidePx;
const outlines = arrows.map((a) => {
  const len = Math.hypot(a.x1 - a.x0, a.y1 - a.y0);
  if (len < 1e-9) return [[a.x0, a.y0]];
  const angle = Math.atan2(a.y1 - a.y0, a.x1 - a.x0);
  const head = Math.min(HEAD_PX * unitsPerPx, HEAD_SHARE * len);
  const wing = (w) => [a.x1 - head * Math.cos(angle + w), a.y1 - head * Math.sin(angle + w)];
  return [[a.x0, a.y0], [a.x1, a.y1], wing(-HEAD_ANGLE), [a.x1, a.y1], wing(HEAD_ANGLE)];
});
const pointsPerArrow = Math.max(...outlines.map((o) => o.length));
const axisX = outlines.flatMap((o) => Array.from({ length: pointsPerArrow }, (_, j) => (o[j] ?? o[0])[0]));
const lineSeries = outlines.map((o, i) => ({
  type: "line",
  curve: "linear",
  id: `arrow-${i}`,
  color: rampAt(t.seqMarks, arrows[i].speed / maxSpeed),
  showMark: o.length === 1,
  data: axisX.map((_, k) => (Math.floor(k / pointsPerArrow) === i ? (o[k % pointsPerArrow] ?? o[0])[1] : null)),
}));

const TITLE = "Cyclonic Wind Field · quiver-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `${rows.length} grid points ${spacing} ${xUnit} apart · arrow length proportional to magnitude, longest ${maxSpeed.toFixed(1)} ${speedUnit}`;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const plotW = width - LEGEND_W;
  const plotH = height - TITLE_H - SUBTITLE_H;
  const side = Math.min(plotW - Y_AXIS_W, plotH - X_AXIS_H) - 2 * GAP;
  const sideX = (plotW - Y_AXIS_W - side) / 2;
  const sideY = (plotH - X_AXIS_H - side) / 2;

  return (
    <div style={{ width, height, display: "flex", flexDirection: "column" }}>
      <div style={{ height: TITLE_H, display: "flex", alignItems: "flex-end", justifyContent: "center", fontSize: 22, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </div>
      <div style={{ height: SUBTITLE_H, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 15, color: t.inkSoft }}>
        {SUBTITLE}
      </div>
      <ChartsDataProvider
        width={plotW}
        height={plotH}
        skipAnimation
        series={lineSeries}
        margin={{ top: sideY, bottom: sideY, left: sideX, right: sideX }}
        zAxis={[
          {
            id: "speed",
            colorMap: { type: "continuous", min: 0, max: maxSpeed, color: (v) => rampAt(t.seqMarks, v) },
          },
        ]}
        xAxis={[
          {
            scaleType: "linear",
            data: axisX,
            min: xMid - span / 2,
            max: xMid + span / 2,
            label: X,
            height: X_AXIS_H,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: yMid - span / 2,
            max: yMid + span / 2,
            label: Y,
            width: Y_AXIS_W,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
      >
        <ChartsWrapper legendPosition={{ vertical: "middle", horizontal: "end" }} legendDirection="vertical" sx={{ width, height: plotH }}>
          <div style={{ gridArea: "legend", width: LEGEND_W, height: side * 0.7, display: "flex", flexDirection: "column", alignItems: "center" }}>
            <div style={{ fontSize: 15, color: t.ink, marginBottom: 10, textAlign: "center" }}>Magnitude ({speedUnit})</div>
            <ContinuousColorLegend
              axisDirection="z"
              axisId="speed"
              direction="vertical"
              thickness={18}
              labelPosition="end"
              minLabel={({ value }) => Number(value).toFixed(0)}
              maxLabel={({ value }) => Number(value).toFixed(1)}
              sx={{ flex: 1, color: t.inkSoft, fontSize: 14 }}
            />
          </div>
          <ChartsSurface
            sx={{
              "& .MuiLineChart-line": { strokeWidth: 2.2, strokeLinecap: "round", strokeLinejoin: "round" },
              "& .MuiChartsAxis-line": { stroke: t.inkSoft },
              "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
            }}
          >
            <LinePlot />
            <MarkPlot />
            <ChartsXAxis />
            <ChartsYAxis />
          </ChartsSurface>
        </ChartsWrapper>
      </ChartsDataProvider>
    </div>
  );
}
