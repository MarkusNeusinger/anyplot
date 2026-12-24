// anyplot.ai
// line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot, MarkPlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { ChartsClipPath } from "@mui/x-charts/ChartsClipPath";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
const TITLE = "Cold Front at 18:00 · line-function-cartesian · javascript · muix · anyplot.ai";
const TITLE_FONT = Math.round(22 * Math.min(1, 67 / TITLE.length));
const HEADER_H = 64;
// The formula of the example is a constant of the script, printed once near the curve
// a part with sup set is printed raised, as a real superscript
type Part = { text: string; sup?: boolean };
const FORMULA: Part[][] = [
  [{ text: "ΔT = 4 sin(π(t − 9)/12)   for t < 18" }],
  [{ text: "ΔT = −6 + 3e" }, { text: "(18 − t)/2", sup: true }, { text: "   for t ≥ 18" }],
];
const ASYMPTOTE = -6; // the level the curve after the front approaches
const X_NAME = "t (hours after midnight)";
const Y_NAME = "ΔT from the daily mean before the front (°C)";
const Y_RANGE = [-7.4, 5.4]; // keeps both turning points and the asymptote in view
const OPEN_END = "open end";
const FILLED_END = "filled end";
const TICK_FONT = 15;
const LABEL_FONT = 16;
const AXIS_NAME_FONT = 18;
const FORMULA_FONT = 18;
const CHAR_W = 0.56; // approximate glyph width as a share of the font size
const MARGIN = { top: 48, right: 96, bottom: 28, left: 40 };

// Short helpers: a nice tick step, number formatting with real minus signs, and box tests
const niceStep = (span: number, target: number) => {
  const raw = span / target;
  const mag = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? 10 * mag;
};
const fmt = (v: number) => {
  const r = Math.round(v);
  const text =
    Math.abs(v - r) < 1e-6
      ? String(r)
      : Math.abs(v) < 0.01
        ? String(Number(v.toPrecision(2)))
        : String(Number(v.toFixed(2)));
  return text === "-0" ? "0" : text.replace("-", "−");
};
type Box = { x0: number; y0: number; x1: number; y1: number };
const overlaps = (a: Box, b: Box) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const hitsPoints = (b: Box, pts: [number, number][], pad: number) =>
  pts.some(([x, y]) => x > b.x0 - pad && x < b.x1 + pad && y > b.y0 - pad && y < b.y1 + pad);

// Columns: set these to your data's column names
const SEGMENT = "segment"; // role: segment
const TIME = "t (h)"; // role: x
const ANOMALY = "ΔT (°C)"; // role: y
const POINT = "point"; // role: point

// Data: replace this block with your own records, one object per row
// Air-temperature departure from the daily mean at an invented harbour station:
// a diurnal swing of ±4 °C until a cold front passes at 18 h; afterwards the departure
// decays exponentially towards a steady level 6 °C below the daily mean.
// Key points are found numerically on the formula, never typed in.
const data = (() => {
  const AMP = 4;
  const PEAK_LAG = 9;
  const PERIOD = 24;
  const FRONT_AT = 18;
  const FRONT_GAP = 3; // distance above the asymptote at the front
  const DECAY = 2; // hours
  const pieces = [
    { segment: 1, a: -2, b: FRONT_AT, f: (x: number) => AMP * Math.sin((2 * Math.PI * (x - PEAK_LAG)) / PERIOD) },
    {
      segment: 2,
      a: FRONT_AT,
      b: 24,
      f: (x: number) => ASYMPTOTE + FRONT_GAP * Math.exp((FRONT_AT - x) / DECAY),
    },
  ];
  const N = 480;
  const bisect = (g: (x: number) => number, lo: number, hi: number) => {
    let [a, b] = [lo, hi];
    for (let i = 0; i < 80; i++) {
      const m = (a + b) / 2;
      if (Math.sign(g(m)) === Math.sign(g(a))) a = m;
      else b = m;
    }
    return (a + b) / 2;
  };
  const rows: { segment: number; x: number; y: number; names: string[] }[] = [];
  pieces.forEach(({ segment, a, b, f }) => {
    const xs = Array.from({ length: N + 1 }, (_, i) => a + ((b - a) * i) / N);
    const keys: { x: number; name: string }[] = [];
    const df = (x: number) => (f(x + 1e-6) - f(x - 1e-6)) / 2e-6;
    for (let i = 1; i < xs.length; i++) {
      const [x0, x1] = [xs[i - 1], xs[i]];
      if (f(x0) === 0) keys.push({ x: x0, name: "root" });
      else if (f(x0) * f(x1) < 0) keys.push({ x: bisect(f, x0, x1), name: "root" });
      if (df(x0) > 0 && df(x1) <= 0) keys.push({ x: bisect(df, x0, x1), name: "maximum" });
      if (df(x0) < 0 && df(x1) >= 0) keys.push({ x: bisect(df, x0, x1), name: "minimum" });
    }
    if (a <= 0 && 0 < b) keys.push({ x: 0, name: "y-intercept" });
    if (segment === 1) keys.push({ x: b, name: OPEN_END });
    if (segment === 2) keys.push({ x: a, name: FILLED_END });
    const all = [...xs.map((x) => ({ x, name: "" })), ...keys];
    const merged = new Map<string, { x: number; names: string[] }>();
    all.forEach(({ x, name }) => {
      const id = x.toFixed(6);
      const row = merged.get(id) ?? { x, names: [] };
      if (name) row.names.push(name);
      merged.set(id, row);
    });
    [...merged.values()]
      .sort((p, q) => p.x - q.x)
      .forEach(({ x, names }) => rows.push({ segment, x, y: f(x), names }));
  });
  return rows.map((r) => ({
    [SEGMENT]: r.segment,
    [TIME]: r.x,
    [ANOMALY]: r.y,
    [POINT]: r.names.length > 1 ? `${r.names.slice(0, -1).join(", ")} and ${r.names.at(-1)}` : (r.names[0] ?? null),
  }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[TIME]) && Number.isFinite(d[ANOMALY]));
const segments = [...new Set(rows.map((d) => d[SEGMENT]))];
const xs = [...new Set(rows.map((d) => d[TIME]))].sort((a, b) => a - b);
const pointNames = (d: (typeof rows)[number]) =>
  String(d[POINT] ?? "")
    .split(/,\s*|\s+and\s+/)
    .map((s) => s.trim())
    .filter(Boolean);
const keyRows = rows.filter((d) => pointNames(d).length > 0);
const openRows = keyRows.filter((d) => pointNames(d).includes(OPEN_END));
const filledRows = keyRows.filter((d) => !pointNames(d).includes(OPEN_END));
const labelOf = (d: (typeof rows)[number]) => {
  const names = pointNames(d).filter((n) => n !== OPEN_END && n !== FILLED_END);
  const named = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)} ` : names.length ? `${names[0]} ` : "";
  return `${named}(${fmt(d[TIME])}, ${fmt(d[ANOMALY])})`;
};

// x range: the data and the origin; y range: fixed in Y_RANGE
const xMin = Math.min(0, ...xs);
const xMax = Math.max(0, ...xs);
const [yMin, yMax] = Y_RANGE;
const xStep = niceStep(xMax - xMin, 14);
const yStep = niceStep(yMax - yMin, 9);
const ticksOf = (lo: number, hi: number, step: number) =>
  Array.from({ length: Math.floor(hi / step) - Math.ceil(lo / step) + 1 }, (_, i) => (Math.ceil(lo / step) + i) * step);
const xTicks = ticksOf(xMin, xMax, xStep);
const yTicks = ticksOf(yMin, yMax, yStep);

const curveSeries = segments.map((s) => {
  const bySegment = new Map(rows.filter((d) => d[SEGMENT] === s).map((d) => [d[TIME], d[ANOMALY]]));
  return {
    type: "line" as const,
    id: `segment-${s}`,
    data: xs.map((x) => bySegment.get(x) ?? null),
    color: t.palette[0],
    showMark: true,
    curve: "linear" as const,
    valueFormatter: (v: number | null, ctx: { dataIndex: number }) =>
      v == null ? null : `t = ${fmt(xs[ctx.dataIndex])} h, ΔT = ${fmt(v)} °C`,
  };
});
const markerSeries = [
  { id: "filled", rowsOf: filledRows },
  { id: "open", rowsOf: openRows },
].map(({ id, rowsOf }) => ({
  type: "scatter" as const,
  id,
  color: t.palette[0],
  markerSize: 8,
  data: rowsOf.map((d, i) => ({ id: `${id}-${i}`, x: d[TIME], y: d[ANOMALY] })),
  valueFormatter: (v: { x: number; y: number }) => {
    const row = rowsOf.find((d) => d[TIME] === v.x && d[ANOMALY] === v.y);
    return row ? labelOf(row) : `(${fmt(v.x)}, ${fmt(v.y)})`;
  },
}));

// Axis lines through the origin with arrowheads, tick labels beside them,
// point labels and the formula placed clear of the curve and of each other
function CartesianLayer() {
  const xScale = useXScale();
  const yScale = useYScale();
  const { left, top, width, height } = useDrawingArea();
  const px = (x: number) => xScale(x) as number;
  const py = (y: number) => yScale(y) as number;
  const ox = px(0);
  const oy = py(0);
  const right = left + width;
  const bottom = top + height;
  const asyY = py(ASYMPTOTE);
  const curvePts: [number, number][] = [
    ...rows.map((d) => [px(d[TIME]), py(d[ANOMALY])] as [number, number]),
    ...Array.from({ length: Math.floor(width / 8) + 1 }, (_, i) => [left + i * 8, asyY] as [number, number]),
  ];
  const textBox = (x: number, y: number, text: string, font: number, anchor: "start" | "middle" | "end"): Box => {
    const w = text.length * font * CHAR_W;
    const x0 = anchor === "start" ? x : anchor === "end" ? x - w : x - w / 2;
    return { x0, y0: y - font * 0.8, x1: x0 + w, y1: y + font * 0.25 };
  };

  // Tick labels: below the x axis and left of the y axis, or on the other side where the curve passes
  const placed: Box[] = [];
  // the ticks next to an arrowhead are left out, so the arrow and the axis name stay clear
  const xTickLabels = xTicks
    .filter((v) => Math.abs(v) > 1e-9 && px(v) < right - 24)
    .map((v) => {
      const text = fmt(v);
      const below = { x: px(v), y: oy + 24, anchor: "middle" as const };
      const above = { x: px(v), y: oy - 10, anchor: "middle" as const };
      const pick = [below, above].find((c) => !hitsPoints(textBox(c.x, c.y, text, TICK_FONT, c.anchor), curvePts, 4)) ?? below;
      placed.push(textBox(pick.x, pick.y, text, TICK_FONT, pick.anchor));
      return { v, text, ...pick };
    });
  const yTickLabels = yTicks
    .filter((v) => Math.abs(v) > 1e-9 && Math.abs(v - ASYMPTOTE) > 1e-9 && py(v) > top + 24)
    .map((v) => {
      const text = fmt(v);
      const leftSide = { x: ox - 10, y: py(v) + 5, anchor: "end" as const };
      const rightSide = { x: ox + 10, y: py(v) + 5, anchor: "start" as const };
      const pick =
        [leftSide, rightSide].find((c) => !hitsPoints(textBox(c.x, c.y, text, TICK_FONT, c.anchor), curvePts, 4)) ??
        leftSide;
      placed.push(textBox(pick.x, pick.y, text, TICK_FONT, pick.anchor));
      return { v, text, ...pick };
    });
  const origin = { x: ox - 8, y: oy + 22 };
  placed.push(textBox(origin.x, origin.y, "0", TICK_FONT, "end"));

  // Axis names beside the arrowheads
  const xName = { x: right - 8, y: oy - 16 };
  const yName = { x: ox + 14, y: top - 12 };
  placed.push(textBox(xName.x, xName.y, X_NAME, AXIS_NAME_FONT, "end"));
  placed.push(textBox(yName.x, yName.y, Y_NAME, AXIS_NAME_FONT, "start"));
  // the asymptote's equation sits just below its own line, in the clear stretch left of the decay
  const asyText = `ΔT = ${fmt(ASYMPTOTE)}`;
  const asyLabel = { x: px(11), y: asyY + 26 };
  placed.push(textBox(asyLabel.x, asyLabel.y, asyText, LABEL_FONT, "middle"));
  const markerPts: [number, number][] = keyRows.map((d) => [px(d[TIME]), py(d[ANOMALY])]);
  const axisHit = (b: Box) =>
    (b.y0 - 3 < oy && oy < b.y1 + 3) || (b.x0 - 3 < ox && ox < b.x1 + 3) || b.x0 < left || b.x1 > right || b.y0 < top || b.y1 > bottom;

  // Point labels: the nearest free spot around the marker, with a leader once it moves away
  const directions = [
    [0, -1], [1, -1], [-1, -1], [1, 0], [-1, 0], [0, 1], [1, 1], [-1, 1],
  ];
  const pointLabels = keyRows.map((d) => {
    const text = labelOf(d);
    const [mx, my] = [px(d[TIME]), py(d[ANOMALY])];
    let best: { x: number; y: number; anchor: "start" | "middle" | "end"; far: boolean } | null = null;
    for (const dist of [22, 36, 54, 76, 100, 130]) {
      for (const [dx, dy] of directions) {
        const anchor = dx > 0 ? "start" : dx < 0 ? "end" : "middle";
        const x = mx + dx * dist;
        const y = my + dy * dist + (dy === 0 ? LABEL_FONT * 0.3 : dy > 0 ? LABEL_FONT * 0.6 : 0);
        const b = textBox(x, y, text, LABEL_FONT, anchor);
        const others = markerPts.filter(([qx, qy]) => qx !== mx || qy !== my);
        if (!hitsPoints(b, curvePts, 6) && !hitsPoints(b, others, 10) && !axisHit(b) && !placed.some((p) => overlaps(b, p))) {
          best = { x, y, anchor, far: dist > 40 };
          break;
        }
      }
      if (best) break;
    }
    const pick = best ?? { x: mx + 14, y: my - 14, anchor: "start" as const, far: false };
    const b = textBox(pick.x, pick.y, text, LABEL_FONT, pick.anchor);
    placed.push(b);
    const lx = Math.min(Math.max(mx, b.x0), b.x1);
    const ly = Math.min(Math.max(my, b.y0 - 2), b.y1 + 2);
    return { text, mx, my, lx, ly, ...pick };
  });

  // Formula: the free spot closest to the curve, at least a little clear of it
  const lineH = FORMULA_FONT * 1.45;
  const formulaW = Math.max(...FORMULA.map((parts) => parts.reduce((n, p) => n + p.text.length * (p.sup ? 0.7 : 1), 0))) * FORMULA_FONT * CHAR_W;
  const formulaH = lineH * FORMULA.length;
  let formula = { x: left + 20, y: bottom - formulaH - 10 };
  let bestDist = Infinity;
  for (let gx = left + 16; gx + formulaW < right - 16; gx += 24) {
    for (let gy = top + 16; gy + formulaH < bottom - 8; gy += 18) {
      const b = { x0: gx, y0: gy, x1: gx + formulaW, y1: gy + formulaH };
      if (hitsPoints(b, curvePts, 34) || axisHit({ ...b, x0: b.x0 - 20, x1: b.x1 + 20, y0: b.y0 - 20, y1: b.y1 + 20 })) continue;
      if (placed.some((p) => overlaps({ x0: b.x0 - 24, y0: b.y0 - 24, x1: b.x1 + 24, y1: b.y1 + 24 }, p))) continue;
      const cx = gx + formulaW / 2;
      const cy = gy + formulaH / 2;
      const dist = Math.min(...curvePts.map(([x, y]) => Math.hypot(x - cx, y - cy)));
      if (dist < bestDist) {
        bestDist = dist;
        formula = { x: gx, y: gy };
      }
    }
  }

  const arrow = 14;
  return (
    <g>
      <path d={`M ${right + 2} ${oy} l ${-arrow} ${-arrow / 2.2} l 0 ${(2 * arrow) / 2.2} Z`} fill={t.ink} />
      <path d={`M ${ox} ${top - 2} l ${-arrow / 2.2} ${arrow} l ${(2 * arrow) / 2.2} 0 Z`} fill={t.ink} />
      <text x={xName.x} y={xName.y} textAnchor="end" fontSize={AXIS_NAME_FONT} fontStyle="italic" fill={t.ink}>
        {X_NAME}
      </text>
      <text x={yName.x} y={yName.y} fontSize={AXIS_NAME_FONT} fontStyle="italic" fill={t.ink}>
        {Y_NAME}
      </text>
      <text x={asyLabel.x} y={asyLabel.y} textAnchor="middle" fontSize={LABEL_FONT} fontWeight={500} fill={t.inkSoft}>
        {asyText}
      </text>
      {xTickLabels.map((l) => (
        <g key={`x${l.v}`}>
          <line x1={px(l.v)} x2={px(l.v)} y1={oy - 5} y2={oy + 5} stroke={t.ink} strokeWidth={1.5} />
          <text x={l.x} y={l.y} textAnchor={l.anchor} fontSize={TICK_FONT} fill={t.inkSoft}>
            {l.text}
          </text>
        </g>
      ))}
      {yTickLabels.map((l) => (
        <g key={`y${l.v}`}>
          <line x1={ox - 5} x2={ox + 5} y1={py(l.v)} y2={py(l.v)} stroke={t.ink} strokeWidth={1.5} />
          <text x={l.x} y={l.y} textAnchor={l.anchor} fontSize={TICK_FONT} fill={t.inkSoft}>
            {l.text}
          </text>
        </g>
      ))}
      <text x={origin.x} y={origin.y} textAnchor="end" fontSize={TICK_FONT} fill={t.inkSoft}>
        0
      </text>
      {pointLabels.map((l) => (
        <g key={`${l.text}-${l.mx}`}>
          {l.far && <line x1={l.mx} y1={l.my} x2={l.lx} y2={l.ly} stroke={t.inkSoft} strokeWidth={1} />}
          <text x={l.x} y={l.y} textAnchor={l.anchor} fontSize={LABEL_FONT} fontWeight={500} fill={t.ink}>
            {l.text}
          </text>
        </g>
      ))}
      {FORMULA.map((parts, i) => (
        <text
          key={i}
          x={formula.x}
          y={formula.y + FORMULA_FONT + i * lineH}
          fontSize={FORMULA_FONT}
          fontStyle="italic"
          fill={t.ink}
          style={{ whiteSpace: "pre" }}
        >
          {parts.map((p, j) =>
            p.sup ? (
              <tspan key={j} dy={-FORMULA_FONT * 0.4} fontSize={FORMULA_FONT * 0.7}>
                {p.text}
              </tspan>
            ) : (
              <tspan key={j} dy={j > 0 && parts[j - 1].sup ? FORMULA_FONT * 0.4 : 0}>
                {p.text}
              </tspan>
            ),
          )}
        </text>
      ))}
    </g>
  );
}

export default function Chart() {
  const clipId = "function-plot-area";
  return (
    <div style={{ width: size.width, height: size.height, background: t.pageBg, display: "flex", flexDirection: "column" }}>
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: TITLE_FONT,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsContainer
        width={size.width}
        height={size.height - HEADER_H}
        series={[...curveSeries, ...markerSeries]}
        xAxis={[
          {
            id: "x",
            data: xs,
            scaleType: "linear",
            min: xMin,
            max: xMax,
            // the grid follows this list; the two range ends are left out so no grid line runs along the plot-area edges
            tickInterval: xTicks.filter((v) => v > xMin + 1e-9 && v < xMax - 1e-9),
            position: "none",
          },
        ]}
        yAxis={[{ id: "y", scaleType: "linear", min: yMin, max: yMax, tickInterval: yTicks, position: "none" }]}
        margin={MARGIN}
        skipAnimation
        disableHitArea
        sx={{
          "& [data-index][data-series-id^=\"segment\"]": { fill: "transparent", stroke: "transparent", strokeWidth: 16 },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
          "& .MuiLineChart-line": { strokeWidth: 3.5 },
          '& [data-series="open"] .MuiScatterChart-marker, & .MuiScatterChart-marker[data-series="open"]': {
            fill: t.pageBg,
            stroke: t.palette[0],
            strokeWidth: 3,
          },
        }}
      >
        <ChartsClipPath id={clipId} />
        <ChartsGrid horizontal vertical />
        <ChartsReferenceLine x={0} lineStyle={{ stroke: t.ink, strokeWidth: 1.5, strokeDasharray: "none" }} />
        <ChartsReferenceLine y={ASYMPTOTE} lineStyle={{ stroke: t.inkSoft, strokeWidth: 2, strokeDasharray: "12 8", opacity: 0.8 }} />
        <ChartsReferenceLine y={0} lineStyle={{ stroke: t.ink, strokeWidth: 1.5, strokeDasharray: "none" }} />
        <g clipPath={`url(#${clipId})`}>
          <LinePlot />
        </g>
        <MarkPlot />
        <CartesianLayer />
        <ScatterPlot />
        <ChartsTooltip trigger="item" />
      </ChartsContainer>
    </div>
  );
}
