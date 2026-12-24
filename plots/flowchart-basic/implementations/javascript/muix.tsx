// anyplot.ai
// flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { AreaPlot, LinePlot } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants: the step types in their usual order, each with its own Imprint colour
const START = "start";
const PROCESS = "process";
const DECISION = "decision";
const END = "end";
const STEP_TYPES = [START, PROCESS, DECISION, END];
const TYPE_COLORS = { [START]: t.palette[0], [PROCESS]: t.palette[2], [DECISION]: t.palette[3], [END]: t.palette[1] };

// Columns: set these to your data's column names
const STEP_ID = "Step";  // role: step_id
const LABEL = "Label";  // role: label
const STEP_TYPE = "Step type";  // role: step_type
const NEXT_STEP = "Next step";  // role: next_step
const EXIT_LABEL = "Exit";  // role: exit_label
const ROW = "Row";  // role: row
const COLUMN = "Column";  // role: column

// Data: replace this block with your own records, one object per arrow and one per end
const data = [
  { [STEP_ID]: "S1", [LABEL]: "Truck arrives at the dock", [STEP_TYPE]: "start", [NEXT_STEP]: "S2", [EXIT_LABEL]: null, [ROW]: 1, [COLUMN]: 2 },
  { [STEP_ID]: "S2", [LABEL]: "Scan the delivery note", [STEP_TYPE]: "process", [NEXT_STEP]: "S3", [EXIT_LABEL]: null, [ROW]: 2, [COLUMN]: 2 },
  { [STEP_ID]: "S3", [LABEL]: "Booking found?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S4", [EXIT_LABEL]: "yes", [ROW]: 3, [COLUMN]: 2 },
  { [STEP_ID]: "S3", [LABEL]: "Booking found?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S9", [EXIT_LABEL]: "no", [ROW]: 3, [COLUMN]: 2 },
  { [STEP_ID]: "S4", [LABEL]: "Unload the pallets", [STEP_TYPE]: "process", [NEXT_STEP]: "S5", [EXIT_LABEL]: null, [ROW]: 4, [COLUMN]: 2 },
  { [STEP_ID]: "S5", [LABEL]: "Pallets intact?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S6", [EXIT_LABEL]: "yes", [ROW]: 5, [COLUMN]: 2 },
  { [STEP_ID]: "S5", [LABEL]: "Pallets intact?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S10", [EXIT_LABEL]: "no", [ROW]: 5, [COLUMN]: 2 },
  { [STEP_ID]: "S6", [LABEL]: "Count the cartons", [STEP_TYPE]: "process", [NEXT_STEP]: "S7", [EXIT_LABEL]: null, [ROW]: 6, [COLUMN]: 2 },
  { [STEP_ID]: "S7", [LABEL]: "Count matches the note?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S8", [EXIT_LABEL]: "yes", [ROW]: 7, [COLUMN]: 2 },
  { [STEP_ID]: "S7", [LABEL]: "Count matches the note?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S6", [EXIT_LABEL]: "no", [ROW]: 7, [COLUMN]: 2 },
  { [STEP_ID]: "S8", [LABEL]: "Goods received into stock", [STEP_TYPE]: "end", [NEXT_STEP]: null, [EXIT_LABEL]: null, [ROW]: 8, [COLUMN]: 2 },
  { [STEP_ID]: "S9", [LABEL]: "Call the carrier dispatcher", [STEP_TYPE]: "process", [NEXT_STEP]: "S4", [EXIT_LABEL]: null, [ROW]: 3, [COLUMN]: 3 },
  { [STEP_ID]: "S10", [LABEL]: "Photograph the damage", [STEP_TYPE]: "process", [NEXT_STEP]: "S11", [EXIT_LABEL]: null, [ROW]: 5, [COLUMN]: 1 },
  { [STEP_ID]: "S11", [LABEL]: "Shipment refused", [STEP_TYPE]: "end", [NEXT_STEP]: null, [EXIT_LABEL]: null, [ROW]: 6, [COLUMN]: 1 },
];

// Plot: reads only data and the constants above
const W = window.ANYPLOT_SIZE.width;
const TITLE = "Inbound Freight Receiving · flowchart-basic · javascript · muix · anyplot.ai";
const TITLE_SIZE = Math.max(15, Math.round((22 * 67) / Math.max(67, TITLE.length)));
const TITLE_H = 64;
const H = window.ANYPLOT_SIZE.height - TITLE_H;
const FONT = 16;
const LINE_H = 20;
const CHAR_W = 0.56 * FONT;
const HEAD_L = 15;
const HEAD_A = 7.5;

// One record per step, in order of first appearance; a missing place falls back to the order
const steps = [];
data.forEach((d) => {
  if (d[STEP_ID] == null || steps.some((s) => s.id === d[STEP_ID])) return;
  steps.push({ id: d[STEP_ID], label: String(d[LABEL] ?? ""), type: String(d[STEP_TYPE] ?? PROCESS), row: d[ROW], col: d[COLUMN] });
});
steps.forEach((s, i) => {
  if (s.row == null) s.row = i;
  if (s.col == null) s.col = steps[0].col ?? 0;
});
const byId = Object.fromEntries(steps.map((s) => [s.id, s]));
const edges = data.filter((d) => d[STEP_ID] != null && d[NEXT_STEP] != null && byId[d[NEXT_STEP]]);
const types = [...STEP_TYPES, ...new Set(steps.map((s) => s.type).filter((k) => !STEP_TYPES.includes(k)))];
const colorOf = (type) => TYPE_COLORS[type] ?? t.palette[types.indexOf(type) % t.palette.length];

// Text: longer labels break into two balanced lines at the space nearest the middle
steps.forEach((s) => {
  const spaces = [...s.label.matchAll(/ /g)].map((m) => m.index);
  if (s.label.length <= 14 || spaces.length === 0) {
    s.lines = [s.label];
    return;
  }
  const cut = spaces.reduce((a, b) => (Math.abs(b - s.label.length / 2) < Math.abs(a - s.label.length / 2) ? b : a));
  s.lines = [s.label.slice(0, cut), s.label.slice(cut + 1)];
});

// One size per step type, large enough for its longest text
const sizeOf = {};
types.forEach((type) => {
  const ofType = steps.filter((s) => s.type === type);
  const textW = Math.max(60, ...ofType.map((s) => Math.max(...s.lines.map((l) => l.length)) * CHAR_W));
  const textH = Math.max(1, ...ofType.map((s) => s.lines.length)) * LINE_H;
  sizeOf[type] =
    type === DECISION
      ? { hw: textW + 26, hh: textH + 10 }
      : { hw: textW / 2 + (type === START || type === END ? 40 : 22), hh: textH / 2 + 16 };
});

// Grid: rows run top to bottom, columns are placed around the start's column
const rowValues = [...new Set(steps.map((s) => s.row))].sort((a, b) => a - b);
const colValues = [...new Set(steps.map((s) => s.col))].sort((a, b) => a - b);
const maxHw = Math.max(...Object.values(sizeOf).map((z) => z.hw));
const maxHh = Math.max(...Object.values(sizeOf).map((z) => z.hh));
const colGap = Math.min(370, (W - 2 * maxHw - 60) / Math.max(1, colValues.length - 1));
const left = (W - colGap * (colValues.length - 1)) / 2;
const rowGap = (H - 2 * maxHh - 40) / Math.max(1, rowValues.length - 1);
steps.forEach((s) => {
  s.x = left + colValues.indexOf(s.col) * colGap;
  s.y = maxHh + 20 + rowValues.indexOf(s.row) * rowGap;
  s.hw = sizeOf[s.type].hw;
  s.hh = sizeOf[s.type].hh;
});

// The border point of a step on one side: a corner for a diamond, the middle of a side otherwise
const port = (s, side) =>
  ({ top: [s.x, s.y - s.hh], bottom: [s.x, s.y + s.hh], left: [s.x - s.hw, s.y], right: [s.x + s.hw, s.y] })[side];

// Routes in horizontal and vertical pieces; a loop back runs on a track halfway between two columns
const usedSides = {};
const routes = edges.map((d, k) => {
  const a = byId[d[STEP_ID]];
  const b = byId[d[NEXT_STEP]];
  const used = (usedSides[a.id] = usedSides[a.id] ?? new Set());
  const take = (side) => (used.add(side), side);
  const toward = b.x > a.x ? "right" : "left";
  const away = { right: "left", left: "right" };
  let pts;
  let exitSide;
  if (b.y > a.y && b.x === a.x) {
    exitSide = take("bottom");
    pts = [port(a, "bottom"), port(b, "top")];
  } else if (b.y === a.y && b.x !== a.x) {
    exitSide = take(toward);
    pts = [port(a, toward), port(b, away[toward])];
  } else if (b.y > a.y && a.type === DECISION) {
    exitSide = take(toward);
    const [x0, y0] = port(a, toward);
    pts = [[x0, y0], [b.x, y0], port(b, "top")];
  } else if (b.y > a.y) {
    exitSide = take("bottom");
    const [x1, y1] = port(b, away[toward]);
    pts = [port(a, "bottom"), [a.x, y1], [x1, y1]];
  } else {
    const side = used.has("right") ? "left" : "right";
    exitSide = take(side);
    const dir = side === "right" ? 1 : -1;
    const trackX = (dir > 0 ? Math.max(a.x, b.x) : Math.min(a.x, b.x)) + (dir * colGap) / 2;
    const [x0, y0] = port(a, side);
    const [x1, y1] = port(b, side);
    pts = [[x0, y0], [trackX, y0], [trackX, y1], [x1, y1]];
  }
  return { id: `${k}`, pts, exitSide, from: a, label: d[EXIT_LABEL] };
});

// Series: each shape and arrowhead is a band between a lower and an upper outline on its own x axis
const xAxis = [];
const series = [];
const addBand = (id, xs, lower, upper, color) => {
  xAxis.push({ id, data: xs, min: 0, max: W, position: "none" });
  series.push({ id: `${id}-lo`, xAxisId: id, data: lower, stack: id, color, curve: "linear", disableHighlight: true });
  series.push({ id: `${id}-up`, xAxisId: id, data: upper.map((u, i) => u - lower[i]), stack: id, area: true, color, curve: "linear", disableHighlight: true });
};
steps.forEach((s) => {
  const color = colorOf(s.type);
  if (s.type === DECISION) {
    addBand(`shape-${s.id}`, [s.x - s.hw, s.x, s.x + s.hw], [s.y, s.y - s.hh, s.y], [s.y, s.y + s.hh, s.y], color);
  } else if (s.type === START || s.type === END) {
    const r = s.hh;
    const phis = Array.from({ length: 13 }, (_, i) => (i * Math.PI) / 24);
    const half = [...phis.map((p) => [s.x - s.hw + r - r * Math.cos(p), r * Math.sin(p)]),
      ...phis.slice().reverse().map((p) => [s.x + s.hw - r + r * Math.cos(p), r * Math.sin(p)])];
    addBand(`shape-${s.id}`, half.map(([x]) => x), half.map(([, h]) => s.y - h), half.map(([, h]) => s.y + h), color);
  } else {
    addBand(`shape-${s.id}`, [s.x - s.hw, s.x - s.hw, s.x + s.hw, s.x + s.hw],
      [s.y, s.y - s.hh, s.y - s.hh, s.y], [s.y, s.y + s.hh, s.y + s.hh, s.y], color);
  }
});
routes.forEach((r) => {
  const [px, py] = r.pts[r.pts.length - 2];
  const [tx, ty] = r.pts[r.pts.length - 1];
  const ux = Math.sign(tx - px);
  const uy = Math.sign(ty - py);
  const line = [...r.pts.slice(0, -1), [tx - ux * HEAD_L, ty - uy * HEAD_L]];
  xAxis.push({ id: `arrow-${r.id}`, data: line.map(([x]) => x), min: 0, max: W, position: "none" });
  series.push({ id: `arrow-${r.id}`, xAxisId: `arrow-${r.id}`, data: line.map(([, y]) => y), color: t.inkSoft, curve: "linear", disableHighlight: true });
  const bx = tx - ux * HEAD_L;
  const by = ty - uy * HEAD_L;
  if (uy !== 0) {
    addBand(`head-${r.id}`, [tx - HEAD_A, tx, tx + HEAD_A], [by, by, by], [by, ty, by], t.inkSoft);
  } else {
    addBand(`head-${r.id}`, [bx, bx, tx], [ty, ty - HEAD_A, ty], [ty, ty + HEAD_A, ty], t.inkSoft);
  }
});

// Exit answers stand right beside the corner they leave
const exitText = routes
  .filter((r) => r.label != null && r.label !== "")
  .map((r) => {
    const [x, y] = r.pts[0];
    if (r.exitSide === "bottom") return { key: r.id, x: x + 10, y: y + 18, anchor: "start", text: r.label };
    const dir = r.exitSide === "right" ? 1 : -1;
    return { key: r.id, x: x + dir * 8, y: y - 9, anchor: dir > 0 ? "start" : "end", text: r.label };
  });

function StepText() {
  const xs = useXScale();
  const ys = useYScale();
  return (
    <g>
      {steps.map((s) => (
        <text key={s.id} textAnchor="middle" fill={t.ink} fontSize={FONT} fontWeight={500}>
          {s.lines.map((l, i) => (
            <tspan key={i} x={xs(s.x)} y={ys(s.y + (i - (s.lines.length - 1) / 2) * LINE_H) + FONT * 0.35}>
              {l}
            </tspan>
          ))}
        </text>
      ))}
      {exitText.map((e) => (
        <text key={e.key} x={xs(e.x)} y={ys(e.y)} textAnchor={e.anchor} fill={t.ink} fontSize={15} fontWeight={700}>
          {e.text}
        </text>
      ))}
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width: W, height: window.ANYPLOT_SIZE.height }}>
      <div style={{ height: TITLE_H, lineHeight: `${TITLE_H}px`, textAlign: "center", fontSize: TITLE_SIZE, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </div>
      <ChartsContainer
        width={W}
        height={H}
        margin={0}
        series={series.map((s) => ({ type: "line", showMark: false, ...s }))}
        xAxis={xAxis.map((a) => ({ scaleType: "linear", ...a }))}
        yAxis={[{ id: "y", scaleType: "linear", min: 0, max: H, reverse: true, position: "none" }]}
        skipAnimation
        sx={{
          "& .MuiLineChart-line": { strokeWidth: 2.5, strokeLinejoin: "round", strokeLinecap: "round" },
          "& .MuiLineChart-area": { fillOpacity: 0.2 },
          '& .MuiLineChart-area[data-series^="head-"]': { fillOpacity: 1 },
        }}
      >
        <AreaPlot />
        <LinePlot />
        <StepText />
      </ChartsContainer>
    </div>
  );
}
