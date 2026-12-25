// anyplot.ai
// line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: square
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { LinePlot, AreaPlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const BETA = 0.6; // speed of the moving observer, v / c
const GAMMA = 1 / Math.sqrt(1 - BETA * BETA);
const boost = (x: number, ct: number) => [GAMMA * (x - BETA * ct), GAMMA * (ct - BETA * x)]; // (x, ct) → (x′, ct′)
const unboost = (xp: number, ctp: number) => [GAMMA * (xp + BETA * ctp), GAMMA * (ctp + BETA * xp)]; // (x′, ct′) → (x, ct)
const EPS = 1e-6;
const WORLDLINE = "worldline"; // kind of a point on a moving object's path
const EVENT = "event"; // kind of a single event

// Columns: set these to your data's column names
const OBJECT = "Object"; // role: object
const KIND = "Kind"; // role: kind
const STEP = "Step"; // role: step
const X = "Position x (light-years)"; // role: x
const CT = "Time ct (light-years)"; // role: ct

// Data: replace this block with your own records, one object per row
// A cargo freighter leaves Earth Port at 0.6 c for a relay station 5 light-years out;
// two loading beacons flash at the same moment in the freighter's frame.
const relayDistance = 5;
const data = [
  { [OBJECT]: "Earth Port", [KIND]: "worldline", [STEP]: 1, [X]: 0, [CT]: -3 },
  { [OBJECT]: "Earth Port", [KIND]: "worldline", [STEP]: 2, [X]: 0, [CT]: 9 },
  { [OBJECT]: "Relay Station", [KIND]: "worldline", [STEP]: 1, [X]: relayDistance, [CT]: -3 },
  { [OBJECT]: "Relay Station", [KIND]: "worldline", [STEP]: 2, [X]: relayDistance, [CT]: 9 },
  ...[0, 1, 2, 3, 4].map((i) => ({
    [OBJECT]: "Cargo freighter",
    [KIND]: "worldline",
    [STEP]: i + 1,
    [X]: (relayDistance * i) / 4,
    [CT]: (relayDistance * i) / 4 / BETA,
  })),
  { [OBJECT]: "Loading beacon A", [KIND]: "event", [STEP]: 1, [X]: -1, [CT]: 2.2 },
  { [OBJECT]: "Loading beacon B", [KIND]: "event", [STEP]: 1, [X]: relayDistance, [CT]: 5.8 },
];

// Plot: reads only data and the constants above
const { width: W, height: H } = window.ANYPLOT_SIZE;
const HEADER_H = 64;
const X_AXIS_H = 64;
const Y_AXIS_W = 80;
const chartH = H - HEADER_H;
const side = chartH - 16 - 8 - X_AXIS_H; // square drawing area: equal scales on both axes
const MARGIN = { top: 16, bottom: 8, left: 16, right: W - 16 - Y_AXIS_W - side };

const rows = data.filter((d) => Number.isFinite(d[X]) && Number.isFinite(d[CT]));
const fmt = (v: number) => (Math.round(v * 10) / 10).toString().replace("-", "−");

// Equal-span window around the data, with the origin inside it
const xsAll = [0, ...rows.map((d) => d[X])];
const ctsAll = [0, ...rows.map((d) => d[CT])];
const [xLo, xHi, cLo, cHi] = [Math.min(...xsAll), Math.max(...xsAll), Math.min(...ctsAll), Math.max(...ctsAll)];
const span = Math.max(xHi - xLo, cHi - cLo) * 1.2;
const xMin = (xLo + xHi) / 2 - span / 2;
const xMax = xMin + span;
const ctMin = (cLo + cHi) / 2 - span / 2;
const ctMax = ctMin + span;

// Clip the line through (px, py) with direction (dx, dy) to the window
const clipLine = (px: number, py: number, dx: number, dy: number) => {
  let lo = -Infinity;
  let hi = Infinity;
  for (const [p, d, a, b] of [[px, dx, xMin, xMax], [py, dy, ctMin, ctMax]]) {
    if (Math.abs(d) < EPS) continue;
    lo = Math.max(lo, Math.min((a - p) / d, (b - p) / d));
    hi = Math.min(hi, Math.max((a - p) / d, (b - p) / d));
  }
  return [[px + lo * dx, py + lo * dy], [px + hi * dx, py + hi * dy]];
};

// Worldlines in step order; the one along x = β·ct is the moving observer and takes the tilted-axes color
const objects = [...new Set(rows.filter((d) => d[KIND] === WORLDLINE).map((d) => d[OBJECT]))];
const otherColors = [1, 2, 5, 6, 7].map((i) => t.palette[i]);
const LIGHT_COLOR = t.palette[3];
const TILT_COLOR = t.palette[0];
let colorIndex = 0;
const worldlines = objects.map((name) => {
  const pts = rows
    .filter((d) => d[KIND] === WORLDLINE &&d[OBJECT] === name)
    .sort((a, b) => a[STEP] - b[STEP])
    .map((d) => [d[X], d[CT]]);
  const onTilt = pts.every(([x, ct]) => Math.abs(x - BETA * ct) < EPS);
  const atRest = pts.every(([x]) => Math.abs(x - pts[0][0]) < EPS);
  return { name, pts, onTilt, atRest, color: onTilt ? TILT_COLOR : otherColors[colorIndex++ % otherColors.length] };
});

const events = rows
  .filter((d) => d[KIND] === EVENT)
  .map((d) => {
    const [xp, ctp] = boost(d[X], d[CT]);
    return { name: d[OBJECT], x: d[X], ct: d[CT], xp, ctp };
  });
const offAxes = events.filter((e) => [e.x, e.ct, e.xp, e.ctp].every((v) => Math.abs(v) > EPS));

// Events with one ct′ share a line parallel to the x′ axis
const simultaneous = [...new Set(events.map((e) => e.ctp.toFixed(4)))]
  .map((key) => events.filter((e) => e.ctp.toFixed(4) === key))
  .filter((group) => group.length > 1);

// Every line goes in as a series on one shared x axis; each series holds values only at its own points
const futureTop = Math.min(-xMin, ctMax);
const futureRight = Math.min(xMax, ctMax);
const pastLeft = Math.min(-xMin, -ctMin);
const pastRight = Math.min(xMax, -ctMin);
const segments = [
  { id: "future", pts: [[-futureTop, futureTop], [0, 0], [futureRight, futureRight]], color: t.inkSoft, area: "max", width: 0 },
  { id: "past", pts: [[-pastLeft, -pastLeft], [0, 0], [pastRight, -pastRight]], color: t.inkSoft, area: "min", width: 0 },
  { id: "light-plus", pts: clipLine(0, 0, 1, 1), color: LIGHT_COLOR, width: 3 },
  { id: "light-minus", pts: clipLine(0, 0, 1, -1), color: LIGHT_COLOR, width: 3 },
  { id: "axis-ctp", pts: clipLine(0, 0, BETA, 1), color: TILT_COLOR, width: 2 },
  { id: "axis-xp", pts: clipLine(0, 0, 1, BETA), color: TILT_COLOR, width: 2 },
  ...simultaneous.map((group, i) => ({
    id: `simul-${i}`,
    pts: clipLine(group[0].x, group[0].ct, 1, BETA),
    color: TILT_COLOR,
    width: 2.5,
    opacity: 0.55,
  })),
  ...offAxes.flatMap((e, i) => [
    { id: `proj-ct-${i}`, pts: [[e.x, e.ct], unboost(0, e.ctp)], color: TILT_COLOR, width: 2, dash: "8 6" },
    { id: `proj-x-${i}`, pts: [[e.x, e.ct], unboost(e.xp, 0)], color: TILT_COLOR, width: 2, dash: "8 6" },
  ]),
  ...worldlines.map((w, i) => ({ id: `world-${i}`, pts: w.pts, color: w.color, width: 5.5 })),
];
const xs: number[] = segments.flatMap((s) => s.pts.map((p) => p[0]));
let offset = 0;
const lineSeries = segments.map((s) => {
  const values: (number | null)[] = xs.map(() => null);
  s.pts.forEach((p, k) => {
    values[offset + k] = p[1];
  });
  offset += s.pts.length;
  return {
    type: "line" as const,
    id: s.id,
    data: values,
    color: s.color,
    area: Boolean(s.area),
    baseline: (s.area ?? 0) as "min" | "max" | number,
    showMark: false,
    curve: "linear" as const,
    connectNulls: false,
  };
});
const eventSeries = {
  type: "scatter" as const,
  id: "events",
  label: "Events",
  color: t.ink,
  markerSize: 9,
  data: events.map((e, i) => ({ id: `e${i}`, x: e.x, y: e.ct })),
};
const lineStyles = Object.fromEntries(
  segments.map((s) => [
    `& .MuiLineChart-line[data-series="${s.id}"]`,
    {
      strokeWidth: s.width,
      strokeDasharray: s.dash ?? "none",
      strokeOpacity: s.width === 0 ? 0 : (s.opacity ?? 1),
      strokeLinecap: "round",
    },
  ]),
);

// Tick spacing: a niceish step from the window, the same unit on the tilted axes
const tickStep = span > 24 ? 5 : span > 10 ? 2 : 1;
const ticks = (lo: number, hi: number) => {
  const out: number[] = [];
  for (let v = Math.ceil(lo / tickStep) * tickStep; v <= hi + EPS; v += tickStep) out.push(v);
  return out;
};
const inside = ([x, ct]: number[]) => x > xMin && x < xMax && ct > ctMin && ct < ctMax;
const tiltTicks = ticks(-span * 2, span * 2).filter((k) => Math.abs(k) > EPS);

const TITLE = "line-spacetime-minkowski · javascript · muix · anyplot.ai";
const SUBTITLE = `Moving observer at v = ${BETA}c · γ = ${GAMMA.toFixed(3)} · one unit on x′ and ct′ is ${Math.sqrt((1 + BETA * BETA) / (1 - BETA * BETA)).toFixed(2)}× longer`;

// Box tests in page pixels for placing the event labels
type Box = { x0: number; y0: number; x1: number; y1: number };
const boxesOverlap = (a: Box, b: Box) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const segHitsBox = ([ax, ay]: number[], [bx, by]: number[], b: Box, pad = 4) => {
  let lo = 0;
  let hi = 1;
  for (const [p, d, mn, mx] of [[ax, bx - ax, b.x0 - pad, b.x1 + pad], [ay, by - ay, b.y0 - pad, b.y1 + pad]]) {
    if (Math.abs(d) < EPS) {
      if (p < mn || p > mx) return false;
      continue;
    }
    lo = Math.max(lo, Math.min((mn - p) / d, (mx - p) / d));
    hi = Math.min(hi, Math.max((mn - p) / d, (mx - p) / d));
  }
  return lo <= hi;
};

const cross2 = (o: number[], a: number[], b: number[]) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
const segmentsCross = (a: number[], b: number[], c: number[], d: number[]) =>
  cross2(a, b, c) * cross2(a, b, d) < 0 && cross2(c, d, a) * cross2(c, d, b) < 0;

function Labels() {
  const xs_ = useXScale() as (v: number) => number;
  const ys_ = useYScale() as (v: number) => number;
  const px = ([x, ct]: number[]) => [xs_(x), ys_(ct)];
  const ctpEnd = px(clipLine(0, 0, BETA, 1)[1]);
  const xpEnd = px(clipLine(0, 0, 1, BETA)[1]);
  const lightEnd = clipLine(0, 0, -1, 1)[1];
  const lightLabel = px([lightEnd[0] * 0.9, lightEnd[1] * 0.9]);
  const region = { fontSize: 17, fontWeight: 600, letterSpacing: 3, fill: t.inkSoft, textAnchor: "middle" as const };
  const tilt = { fill: TILT_COLOR, fontWeight: 700 };
  const futureAt = px([-0.4 * ctMax * 0.82, ctMax * 0.82]);
  const pastAt = px([-0.7 * ctMin * 0.5, ctMin * 0.5]);
  const rightAt = px([xMax * 0.78, -xMax * 0.78 * 0.3]);

  // Event labels: the nearest spot around the dot whose box no line crosses; far spots get a leader
  const lines = [
    ...segments.filter((s) => s.width > 0).flatMap((s) => s.pts.slice(1).map((p, k) => [px(s.pts[k]), px(p)])),
    [px([xMin, 0]), px([xMax, 0])],
    [px([0, ctMin]), px([0, ctMax])],
  ];
  const [plotL, plotT] = px([xMin, ctMax]);
  const [plotR, plotB] = px([xMax, ctMin]);
  const around = ([x, y]: number[], w: number, h: number) => ({ x0: x - w / 2, y0: y - h / 2, x1: x + w / 2, y1: y + h / 2 });
  // Simultaneity label: two lines above the left stretch of its line, between the x axis and the light line
  const simulLabels = simultaneous.map((group) => {
    const g = group[0];
    const ax0 = Math.max(g.x - g.ct / BETA + 0.4, xMin + 0.3);
    const [sx, sy] = px([ax0, g.ct + BETA * (ax0 - g.x)]);
    const th = Math.atan2(px([ax0 + 1, g.ct + BETA * (ax0 + 1 - g.x)])[1] - sy, px([ax0 + 1, g.ct + BETA * (ax0 + 1 - g.x)])[0] - sx);
    const corners = [[0, -42], [168, -42], [168, -4], [0, -4]].map(([lx, ly]) => [
      sx + lx * Math.cos(th) - ly * Math.sin(th),
      sy + lx * Math.sin(th) + ly * Math.cos(th),
    ]);
    const box = {
      x0: Math.min(...corners.map((c) => c[0])) - 6,
      y0: Math.min(...corners.map((c) => c[1])) - 6,
      x1: Math.max(...corners.map((c) => c[0])) + 6,
      y1: Math.max(...corners.map((c) => c[1])) + 6,
    };
    return { sx, sy, ang: (th * 180) / Math.PI, box, ctp: g.ctp };
  });
  const placed: Box[] = [
    ...simulLabels.map((s) => s.box),
    around([xpEnd[0] - 24, xpEnd[1] - 20], 48, 34),
    around([ctpEnd[0] + 50, ctpEnd[1] + 30], 110, 60),
    around([lightLabel[0] + 40, lightLabel[1] + 30], 80, 80),
    around(futureAt, 110, 30),
    around(pastAt, 90, 30),
    around(rightAt, 150, 30),
  ];
  const eventLabels = events.map((e) => {
    const [ex, ey] = px([e.x, e.ct]);
    const texts = [e.name, `(x, ct) = (${fmt(e.x)}, ${fmt(e.ct)})`, `(x′, ct′) = (${fmt(e.xp)}, ${fmt(e.ctp)})`];
    const w = Math.max(...texts.map((s) => s.length)) * 7 + 8;
    const h = 64;
    // Score each free spot by its gap to the dot; a leader that crosses a line costs extra
    let best = { box: { x0: ex + 16, y0: ey - 40, x1: ex + 16 + w, y1: ey + 24 }, leader: null as number[] | null };
    let bestScore = Infinity;
    for (let x0 = ex - w - 260; x0 <= ex + 260; x0 += 8) {
      for (let y0 = ey - h - 260; y0 <= ey + 260; y0 += 8) {
        const box = { x0, y0, x1: x0 + w, y1: y0 + h };
        const inPlot = box.x0 > plotL && box.x1 < plotR && box.y0 > plotT && box.y1 < plotB;
        if (!inPlot || lines.some(([a, b]) => segHitsBox(a, b, box)) || placed.some((o) => boxesOverlap(o, box))) continue;
        const end = [Math.min(Math.max(ex, x0), box.x1), Math.min(Math.max(ey, y0), box.y1)];
        const gap = Math.hypot(end[0] - ex, end[1] - ey);
        const start = [ex + ((end[0] - ex) * 10) / gap, ey + ((end[1] - ey) * 10) / gap];
        const crossings = gap > 24 ? lines.filter(([a, b]) => segmentsCross(a, b, start, end)).length : 0;
        const score = gap + crossings * 400;
        if (score < bestScore) {
          bestScore = score;
          best = { box, leader: gap > 24 ? end : null };
        }
      }
    }
    placed.push(best.box);
    return { e: { ...e, lines: texts }, ex, ey, ...best };
  });
  return (
    <g style={{ fontFamily: "inherit", paintOrder: "stroke", stroke: t.pageBg, strokeWidth: 4, strokeLinejoin: "round" }}>
      <text x={futureAt[0]} y={futureAt[1]} {...region}>FUTURE</text>
      <text x={pastAt[0]} y={pastAt[1]} {...region}>PAST</text>
      <text x={rightAt[0]} y={rightAt[1]} {...region}>ELSEWHERE</text>

      <text x={lightLabel[0] + 6} y={lightLabel[1] - 6} fill={LIGHT_COLOR} fontSize={16} fontWeight={700}
        transform={`rotate(45 ${lightLabel[0] + 6} ${lightLabel[1] - 6})`}>
        light: x = ±ct
      </text>

      <text x={ctpEnd[0] + 12} y={ctpEnd[1] + 24} fontSize={22} {...tilt}>ct′</text>
      <text x={ctpEnd[0] + 12} y={ctpEnd[1] + 48} fontSize={17} {...tilt}>{`v = ${BETA}c`}</text>
      <text x={xpEnd[0] - 10} y={xpEnd[1] - 14} fontSize={22} textAnchor="end" {...tilt}>x′</text>
      <text x={px([0, ctMax])[0] - 10} y={px([0, ctMax])[1] + 24} fontSize={20} fontWeight={700} fill={t.ink} textAnchor="end">ct</text>
      <text x={px([xMax, 0])[0] - 10} y={px([xMax, 0])[1] + 24} fontSize={20} fontWeight={700} fill={t.ink} textAnchor="end">x</text>

      {tiltTicks.map((k) => {
        const onCt = unboost(0, k);
        const onX = unboost(k, 0);
        const [cx, cy] = px(onCt);
        const [xx, xy] = px(onX);
        return (
          <g key={`tick-${k}`} fill={TILT_COLOR} fontSize={14} fontWeight={600}>
            {inside(onCt) && (
              <>
                <line x1={cx - 7} y1={cy} x2={cx + 7} y2={cy} stroke={TILT_COLOR} strokeWidth={2} />
                <text x={cx - 11} y={cy + 4} textAnchor="end">{fmt(k)}</text>
              </>
            )}
            {inside(onX) && (
              <>
                <line x1={xx} y1={xy - 7} x2={xx} y2={xy + 7} stroke={TILT_COLOR} strokeWidth={2} />
                <text x={xx + 9} y={xy + 22} textAnchor="start">{fmt(k)}</text>
              </>
            )}
          </g>
        );
      })}

      {simulLabels.map((s, i) => (
        <g key={`simul-label-${i}`} transform={`translate(${s.sx} ${s.sy}) rotate(${s.ang})`} fontSize={15} fontWeight={600} fill={TILT_COLOR}>
          <text x={0} y={-28}>simultaneous for the</text>
          <text x={0} y={-10}>{`freighter: ct′ = ${fmt(s.ctp)}`}</text>
        </g>
      ))}

      {worldlines.map((w) => {
        const anchor = w.atRest ? w.pts[0] : w.pts[w.pts.length - 1];
        const [lx, ly] = px(anchor);
        return (
          <text key={`wl-${w.name}`} x={w.atRest ? lx + 12 : lx - 14} y={w.atRest ? ly - 12 : ly + 6}
            textAnchor={w.atRest ? "start" : "end"} fontSize={17} fontWeight={700} fill={w.color}>
            {w.onTilt ? `${w.name} (moving observer)` : w.atRest ? `${w.name} (at rest)` : w.name}
          </text>
        );
      })}

      {eventLabels.map(({ e, ex, ey, box, leader }) => (
        <g key={`ev-${e.name}`}>
          {leader && <line x1={ex} y1={ey} x2={leader[0]} y2={leader[1]} stroke={t.inkSoft} strokeWidth={1.5} />}
          <text x={box.x0 + 4} y={box.y0 + 17} fontSize={16} fontWeight={700} fill={t.ink}>{e.name}</text>
          <text x={box.x0 + 4} y={box.y0 + 37} fontSize={15} fill={t.inkSoft}>{e.lines[1]}</text>
          <text x={box.x0 + 4} y={box.y0 + 57} fontSize={15} fill={TILT_COLOR} fontWeight={600}>{e.lines[2]}</text>
        </g>
      ))}
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width: W, height: H, background: t.pageBg, display: "flex", flexDirection: "column" }}>
      <div style={{ height: HEADER_H, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 4 }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
      </div>
      <ChartsContainer
        width={W}
        height={chartH}
        margin={MARGIN}
        skipAnimation
        series={[...lineSeries, eventSeries]}
        xAxis={[
          {
            id: "x",
            scaleType: "linear",
            data: xs,
            min: xMin,
            max: xMax,
            label: X,
            height: X_AXIS_H,
            tickInterval: ticks(xMin, xMax),
            valueFormatter: (v: number) => fmt(v),
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            id: "ct",
            scaleType: "linear",
            min: ctMin,
            max: ctMax,
            label: CT,
            width: Y_AXIS_W,
            tickInterval: ticks(ctMin, ctMax),
            valueFormatter: (v: number) => fmt(v),
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line, & .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid },
          "& .MuiLineChart-area": { fillOpacity: 0.12 },
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 2 },
          ...lineStyles,
        }}
      >
        <ChartsGrid vertical horizontal />
        <AreaPlot />
        <ChartsReferenceLine x={0} lineStyle={{ stroke: t.ink, strokeWidth: 2 }} />
        <ChartsReferenceLine y={0} lineStyle={{ stroke: t.ink, strokeWidth: 2 }} />
        <LinePlot />
        <ScatterPlot />
        <Labels />
        <ChartsXAxis axisId="x" />
        <ChartsYAxis axisId="ct" />
      </ChartsContainer>
    </div>
  );
}
