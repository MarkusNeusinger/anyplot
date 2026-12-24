// anyplot.ai
// sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;
const { width: WIDTH, height: HEIGHT } = window.ANYPLOT_SIZE;

// Constants: the three message kinds of UML sequence diagrams
const CALL = "call";
const ASYNC = "async";
const REPLY = "reply";

// Columns: set these to your data's column names
const STEP = "step";  // role: step
const SENDER = "sender";  // role: sender
const RECEIVER = "receiver";  // role: receiver
const MESSAGE = "message";  // role: message
const KIND = "kind";  // role: kind
const REPLY_TO = "reply_to";  // role: reply_to

// Data: replace this block with your own records, one object per message
const data = [
  { [STEP]: 1, [SENDER]: "Alert broker", [RECEIVER]: "Scheduler", [MESSAGE]: "submit burst alert", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 2, [SENDER]: "Scheduler", [RECEIVER]: "Scheduler", [MESSAGE]: "rank targets", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 3, [SENDER]: "Scheduler", [RECEIVER]: "Telescope mount", [MESSAGE]: "slew to RA/Dec", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 4, [SENDER]: "Telescope mount", [RECEIVER]: "Dome", [MESSAGE]: "align dome slit", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 5, [SENDER]: "Dome", [RECEIVER]: "Telescope mount", [MESSAGE]: "slit aligned", [KIND]: "reply", [REPLY_TO]: 4 },
  { [STEP]: 6, [SENDER]: "Telescope mount", [RECEIVER]: "Scheduler", [MESSAGE]: "on target", [KIND]: "reply", [REPLY_TO]: 3 },
  { [STEP]: 7, [SENDER]: "Scheduler", [RECEIVER]: "Camera", [MESSAGE]: "expose 3 × 60 s", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 8, [SENDER]: "Camera", [RECEIVER]: "Camera", [MESSAGE]: "read out CCD", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 9, [SENDER]: "Camera", [RECEIVER]: "Scheduler", [MESSAGE]: "frames ready", [KIND]: "reply", [REPLY_TO]: 7 },
  { [STEP]: 10, [SENDER]: "Scheduler", [RECEIVER]: "Data archive", [MESSAGE]: "store frames", [KIND]: "async", [REPLY_TO]: null },
  { [STEP]: 11, [SENDER]: "Scheduler", [RECEIVER]: "Alert broker", [MESSAGE]: "follow-up scheduled", [KIND]: "reply", [REPLY_TO]: 1 },
];

// Plot: reads only data and the constants above
const TITLE = "sequence-diagram-uml · javascript · muix · anyplot.ai";
const SUBTITLE = "Robotic telescope follow-up of a gamma-ray burst alert";
const HEADER_H = 76;
const MARGIN = { top: 8, right: 24, bottom: 8, left: 24 };
const FONT = 17;
const BAR_W = 16;
const HEAD_L = 14;
const HEAD_HW = 6;
const LOOP_W = 40;
const textWidth = (s) => String(s ?? "").length * FONT * 0.56;

// Messages in step order, evenly spaced: the row position is the height
const rows = data
  .filter((d) => d[SENDER] != null && d[RECEIVER] != null)
  .map((d, i) => ({ ...d, order: i }))
  .sort((a, b) => (a[STEP] ?? Infinity) - (b[STEP] ?? Infinity) || a.order - b.order)
  .map((d, i) => ({ ...d, y: i + 1, kind: d[KIND] ?? CALL }));
const nSteps = rows.length;

// Participants left to right by first appearance, sender before receiver
const participants = [...new Set(rows.flatMap((d) => [d[SENDER], d[RECEIVER]]))];
const px = new Map(participants.map((p, i) => [p, i]));

// Axis domains in data units and the pixel size of one unit
const X_MIN = -0.55;
const X_MAX = participants.length - 1 + 0.6;
const Y_MIN = -0.55;
const Y_MAX = nSteps + 1.9;
const ppx = (WIDTH - MARGIN.left - MARGIN.right) / (X_MAX - X_MIN);
const ppy = (HEIGHT - HEADER_H - MARGIN.top - MARGIN.bottom) / (Y_MAX - Y_MIN);
const BOX_HALF_H = 22 / ppy;
const LIFELINE_END = nSteps + 0.75;
const KEY_Y = nSteps + 1.45;

// Activation bars from the call stack: a reply closes the call it answers
const bars = [];
const open = [];
for (const d of rows) {
  if (d.kind === REPLY) {
    const idx = open.findLastIndex((b) => d[REPLY_TO] == null || b.cause === d[REPLY_TO]);
    const hit = idx >= 0 ? idx : open.length - 1;
    if (hit >= 0) open.splice(hit, 1)[0].end = d.y;
  } else if (d[SENDER] === d[RECEIVER]) {
    bars.push({ who: d[RECEIVER], start: d.y + 0.24, end: d.y + 0.68 });
  } else if (d.kind === ASYNC) {
    bars.push({ who: d[RECEIVER], start: d.y, end: d.y + 0.5 });
  } else {
    const bar = { who: d[RECEIVER], start: d.y, end: nSteps, cause: d[STEP] };
    bars.push(bar);
    open.push(bar);
  }
}
bars.forEach((b, i) => {
  b.level = bars.filter((o, j) => j !== i && o.who === b.who && o.end > b.start &&
    (o.start < b.start || (o.start === b.start && j < i))).length;
  b.cx = px.get(b.who) + (b.level * BAR_W) / 2 / ppx;
});
const maxLevel = Math.max(0, ...bars.map((b) => b.level));

// The edge an arrow touches: the innermost running bar, else the lifeline
const edgeX = (who, y, side) => {
  const bar = bars
    .filter((b) => b.who === who && b.start <= y + 1e-9 && b.end >= y - 1e-9)
    .sort((a, b) => b.level - a.level)[0];
  return bar ? bar.cx + (side * BAR_W) / 2 / ppx : px.get(who);
};

// Every mark is a path of points in one long line-series table, broken by nulls
const pts = [];
const path = (series, coords) => {
  coords.forEach(([x, y]) => pts.push({ x, y, series }));
  pts.push({ x: coords[coords.length - 1][0], y: null, series: null });
};
const head = (tipX, y, dir, filled) => {
  const bx = tipX - (dir * HEAD_L) / ppx;
  const hw = HEAD_HW / ppy;
  path(filled ? "headFilled" : "headOpen",
    filled ? [[bx, y - hw], [tipX, y], [bx, y + hw], [bx, y - hw]] : [[bx, y - hw], [tipX, y], [bx, y + hw]]);
};

// Message lines, self-call loops and their labels (label boxes in data units)
const labels = [];
for (const d of rows) {
  const from = px.get(d[SENDER]);
  if (d[SENDER] === d[RECEIVER]) {
    const x0 = edgeX(d[SENDER], d.y, 1);
    const xr = x0 + LOOP_W / ppx;
    const yEnd = d.y + 0.34;
    const x1 = edgeX(d[SENDER], yEnd, 1);
    path("solid", [[x0, d.y], [xr, d.y], [xr, yEnd], [x1, yEnd]]);
    head(x1, yEnd, -1, true);
    labels.push({ text: d[MESSAGE], x: xr + 8 / ppx, y: d.y + 0.17, anchor: "start", baseline: "central" });
    continue;
  }
  const to = px.get(d[RECEIVER]);
  const dir = Math.sign(to - from);
  const x0 = edgeX(d[SENDER], d.y, dir);
  const x1 = edgeX(d[RECEIVER], d.y, -dir);
  path(d.kind === REPLY ? "dashed" : "solid", [[x0, d.y], [x1, d.y]]);
  head(x1, d.y, dir, d.kind === CALL);
  labels.push({ text: d[MESSAGE], x: (x0 + x1) / 2, y: d.y - 8 / ppy, anchor: "middle", baseline: "auto" });
}

// Lifelines, interrupted where a label crosses them
participants.forEach((p, i) => {
  const gaps = labels
    .map((l) => {
      const w = textWidth(l.text) / ppx;
      const left = l.anchor === "start" ? l.x : l.x - w / 2;
      const top = l.baseline === "central" ? l.y - (FONT * 0.7) / ppy : l.y - (FONT + 4) / ppy;
      const bottom = l.baseline === "central" ? l.y + (FONT * 0.7) / ppy : l.y + 4 / ppy;
      return left - 4 / ppx < i && i < left + w + 4 / ppx ? [top, bottom] : null;
    })
    .filter(Boolean)
    .sort((a, b) => a[0] - b[0]);
  let y = BOX_HALF_H;
  for (const [top, bottom] of gaps) {
    if (top > y) path("lifeline", [[i, y], [i, top]]);
    y = Math.max(y, bottom);
  }
  if (y < LIFELINE_END) path("lifeline", [[i, y], [i, LIFELINE_END]]);
});

// Name boxes, one width for all, sized to the longest name
const boxHalfW = Math.min(Math.max(...participants.map((p) => textWidth(p) * 1.07)) / 2 + 14, ppx * 0.44) / ppx;
participants.forEach((p, i) =>
  path("box", [[i - boxHalfW, -BOX_HALF_H], [i + boxHalfW, -BOX_HALF_H], [i + boxHalfW, BOX_HALF_H],
    [i - boxHalfW, BOX_HALF_H], [i - boxHalfW, -BOX_HALF_H]]));

// Activation bars as filled rectangles, one series per nesting level
bars.forEach((b) => {
  const l = b.cx - BAR_W / 2 / ppx;
  const r = b.cx + BAR_W / 2 / ppx;
  path(`bar${b.level}`, [[l, b.start], [r, b.start], [r, b.end], [l, b.end], [l, b.start]]);
});

// Key below the diagram: a short sample of each line and arrowhead
const KEY = [
  { label: "call (sender waits)", series: "solid", filled: true },
  { label: "asynchronous message", series: "solid", filled: false },
  { label: "reply (answer to a call)", series: "dashed", filled: false },
];
const SAMPLE_W = 64;
const keyWidths = KEY.map((k) => SAMPLE_W + 12 + textWidth(k.label) + 48);
let keyX = (participants.length - 1) / 2 - keyWidths.reduce((a, b) => a + b, 0) / 2 / ppx;
const keyLabels = KEY.map((k, i) => {
  const x0 = keyX;
  const x1 = x0 + SAMPLE_W / ppx;
  path(k.series, [[x0, KEY_Y], [x1, KEY_Y]]);
  head(x1, KEY_Y, 1, k.filled);
  keyX += keyWidths[i] / ppx;
  return { text: k.label, x: x1 + 12 / ppx, y: KEY_Y, anchor: "start", baseline: "central" };
});

const SERIES = ["lifeline", "box", ...Array.from({ length: maxLevel + 1 }, (_, l) => `bar${l}`), "solid", "dashed", "headFilled", "headOpen"];

function DiagramText() {
  const xScale = useXScale();
  const yScale = useYScale();
  const text = { fontFamily: "inherit", fill: t.ink };
  return (
    <g>
      {participants.map((p, i) => (
        <text key={p} x={xScale(i)} y={yScale(0)} textAnchor="middle" dominantBaseline="central"
          style={{ ...text, fontSize: FONT + 1, fontWeight: 600 }}>{p}</text>
      ))}
      {[...labels, ...keyLabels].map((l, i) => (
        <text key={i} x={xScale(l.x)} y={yScale(l.y)} textAnchor={l.anchor} dominantBaseline={l.baseline}
          style={{ ...text, fontSize: FONT }}>{l.text}</text>
      ))}
    </g>
  );
}

export default function Chart() {
  return (
    <Box sx={{ width: WIDTH, height: HEIGHT, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: HEADER_H, px: "32px", pt: "16px", boxSizing: "border-box" }}>
        <Typography sx={{ color: t.ink, fontSize: "22px", fontWeight: 600, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ color: t.inkSoft, fontSize: "16px", lineHeight: 1.2, mt: "6px" }}>{SUBTITLE}</Typography>
      </Box>
      <ChartsContainer
        width={WIDTH}
        height={HEIGHT - HEADER_H}
        skipAnimation
        margin={MARGIN}
        xAxis={[{ id: "x", scaleType: "linear", data: pts.map((p) => p.x), min: X_MIN, max: X_MAX, position: "none", height: 0 }]}
        yAxis={[{ id: "y", scaleType: "linear", min: Y_MIN, max: Y_MAX, reverse: true, position: "none", width: 0 }]}
        series={SERIES.map((id) => ({
          type: "line",
          id,
          curve: "linear",
          color: id.startsWith("bar") ? t.palette[0] : t.ink,
          data: pts.map((p) => (p.series === id ? p.y : null)),
        }))}
        sx={{
          "& .MuiLineChart-line": { strokeWidth: 2, strokeLinejoin: "miter" },
          '& .MuiLineChart-line[data-series="lifeline"]': { strokeWidth: 1.5, strokeDasharray: "6 6" },
          '& .MuiLineChart-line[data-series="dashed"]': { strokeDasharray: "9 6" },
          '& .MuiLineChart-line[data-series="box"]': { fill: t.elevatedBg, strokeWidth: 1.5 },
          '& .MuiLineChart-line[data-series="headFilled"]': { fill: t.ink, strokeWidth: 1 },
          '& .MuiLineChart-line[data-series^="bar"]': { fill: t.palette[0], stroke: t.pageBg, strokeWidth: 1.5 },
        }}
      >
        <LinePlot />
        <DiagramText />
      </ChartsContainer>
    </Box>
  );
}
