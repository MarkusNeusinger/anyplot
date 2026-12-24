// anyplot.ai
// sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the UML message kinds and how the key names them
const CALL = "call";
const ASYNC = "async";
const REPLY = "reply";
const KIND_NAMES = [[CALL, "call (sender waits)"], [ASYNC, "asynchronous message"], [REPLY, "reply"]];

// Columns: set these to your data's column names
const STEP = "Step";  // role: step
const SENDER = "Sender";  // role: sender
const RECEIVER = "Receiver";  // role: receiver
const MESSAGE = "Message";  // role: message
const KIND = "Kind";  // role: kind
const REPLY_TO = "Reply to step";  // role: reply_to

// Data: replace this block with your own records, one object per row
const data = [
  { [STEP]: 1, [SENDER]: "Member app", [RECEIVER]: "Booking service", [MESSAGE]: "book court for 18:00", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 2, [SENDER]: "Booking service", [RECEIVER]: "Booking service", [MESSAGE]: "check membership", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 3, [SENDER]: "Booking service", [RECEIVER]: "Court calendar", [MESSAGE]: "hold free court", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 4, [SENDER]: "Court calendar", [RECEIVER]: "Court calendar", [MESSAGE]: "lock slot", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 5, [SENDER]: "Court calendar", [RECEIVER]: "Booking service", [MESSAGE]: "court 4 held", [KIND]: "reply", [REPLY_TO]: 3 },
  { [STEP]: 6, [SENDER]: "Booking service", [RECEIVER]: "Payment gateway", [MESSAGE]: "charge court fee", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 7, [SENDER]: "Payment gateway", [RECEIVER]: "Card issuer", [MESSAGE]: "authorize 24 EUR", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 8, [SENDER]: "Card issuer", [RECEIVER]: "Payment gateway", [MESSAGE]: "approved", [KIND]: "reply", [REPLY_TO]: 7 },
  { [STEP]: 9, [SENDER]: "Payment gateway", [RECEIVER]: "Booking service", [MESSAGE]: "fee paid", [KIND]: "reply", [REPLY_TO]: 6 },
  { [STEP]: 10, [SENDER]: "Booking service", [RECEIVER]: "Court calendar", [MESSAGE]: "confirm booking", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 11, [SENDER]: "Court calendar", [RECEIVER]: "Booking service", [MESSAGE]: "booked", [KIND]: "reply", [REPLY_TO]: 10 },
  { [STEP]: 12, [SENDER]: "Booking service", [RECEIVER]: "Coach notifier", [MESSAGE]: "notify coach", [KIND]: "async", [REPLY_TO]: null },
  { [STEP]: 13, [SENDER]: "Booking service", [RECEIVER]: "Member app", [MESSAGE]: "booking confirmed", [KIND]: "reply", [REPLY_TO]: 1 },
];

// Plot: reads only data and the constants above
const rows = data
  .map((d, i) => ({ ...d, order: i }))
  .sort((a, b) => (a[STEP] ?? a.order) - (b[STEP] ?? b.order) || a.order - b.order)
  .map((d, i) => ({ ...d, y: i + 1, self: d[SENDER] === d[RECEIVER] }));
const participants = [...new Set(rows.flatMap((d) => [d[SENDER], d[RECEIVER]]))].filter((p) => p != null);
const col = new Map(participants.map((p, i) => [p, i]));
const lastY = rows.length;

// Activation bars from the call stack: a reply closes the call it names, else the latest open one
const bars = [];
const openCalls = [];
const runningAt = (p, y) => bars.filter((b) => b.p === p && b.start <= y && (b.end ?? Infinity) >= y);
rows.forEach((d) => {
  const kind = d[KIND];
  if (kind === REPLY) {
    const idx = d[REPLY_TO] != null ? openCalls.findIndex((c) => c.step === d[REPLY_TO]) : openCalls.length - 1;
    const call = openCalls.splice(idx >= 0 ? idx : openCalls.length - 1, 1)[0];
    if (call) call.bar.end = d.y;
  } else if (d.self) {
    bars.push({ p: d[SENDER], start: d.y + 0.3, end: d.y + 0.8, level: runningAt(d[SENDER], d.y + 0.3).length });
  } else {
    const bar = { p: d[RECEIVER], start: d.y, end: kind === ASYNC ? d.y + 0.55 : null, level: runningAt(d[RECEIVER], d.y).length };
    bars.push(bar);
    if (kind !== ASYNC) openCalls.push({ step: d[STEP], bar });
  }
});
bars.forEach((b) => { if (b.end == null) b.end = lastY; });

// Geometry in CSS px of the 1600×900 mount
const BAR_W = 16;
const LOOP_W = 34;
const ink = t.ink;
const colorOf = (p) => t.palette[col.get(p) % t.palette.length];
const innermost = (p, y) => runningAt(p, y).reduce((m, b) => (m && m.level >= b.level ? m : b), null);
const edgeX = (api, p, y, side) => {
  const x = api.coord([col.get(p), y])[0];
  const b = innermost(p, y);
  return b ? x + b.level * (BAR_W / 2) + side * (BAR_W / 2) : x;
};
const arrowHead = (tipX, tipY, dir, kind) => {
  const back = tipX - dir * 15;
  if (kind === CALL) {
    return { type: "polygon", shape: { points: [[tipX, tipY], [back, tipY - 6], [back, tipY + 6]] }, style: { fill: ink }, z2: 5 };
  }
  return { type: "polyline", shape: { points: [[back, tipY - 7], [tipX, tipY], [back, tipY + 7]] }, style: { stroke: ink, lineWidth: 2, fill: null }, z2: 5 };
};
const textStyle = (text, x, y, align, vAlign) => ({
  type: "text",
  z2: 8,
  style: {
    text, x, y, align, verticalAlign: vAlign, fill: ink, fontSize: 16,
    backgroundColor: t.pageBg, padding: [1, 4],
  },
});

const titleText = "Tennis Court Booking · sequence-diagram-uml · javascript · echarts · anyplot.ai";
const titleSize = Math.max(15, Math.round(22 * Math.min(1, 67 / titleText.length)));

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: { text: titleText, left: "center", top: 18, textStyle: { color: ink, fontSize: titleSize, fontWeight: 500 } },
  grid: { left: 90, right: 90, top: 140, bottom: 92 },
  xAxis: { type: "value", min: -0.5, max: participants.length - 0.5, show: false },
  yAxis: { type: "value", min: 0.2, max: lastY + 0.9, inverse: true, show: false },
  series: [
    {
      // Lifelines and name boxes
      type: "custom",
      name: "Participants",
      clip: false,
      silent: true,
      z: 1,
      data: participants.map((p, i) => [i, 0]),
      renderItem: (params, api) => {
        const p = participants[params.dataIndex];
        const [x, yTop] = api.coord([params.dataIndex, 0.2]);
        const yBottom = api.coord([params.dataIndex, lastY + 0.9])[1];
        const boxW = Math.min(200, (api.coord([1, 0])[0] - api.coord([0, 0])[0]) * 0.82);
        return {
          type: "group",
          children: [
            { type: "line", shape: { x1: x, y1: yTop, x2: x, y2: yBottom }, style: { stroke: t.inkSoft, lineWidth: 1.6, lineDash: [7, 6] } },
            {
              type: "rect",
              shape: { x: x - boxW / 2, y: yTop - 50, width: boxW, height: 46, r: 4 },
              style: { fill: t.elevatedBg, stroke: colorOf(p), lineWidth: 3 },
            },
            { type: "text", style: { text: p, x, y: yTop - 27, align: "center", verticalAlign: "middle", fill: ink, fontSize: 17, fontWeight: 600 } },
          ],
        };
      },
    },
    {
      // Activation bars, nested ones offset to the right and drawn on top
      type: "custom",
      name: "Activation",
      clip: false,
      z: 2,
      data: bars.map((b) => [col.get(b.p), b.start, b.end]),
      renderItem: (params, api) => {
        const b = bars[params.dataIndex];
        const [x, y0] = api.coord([col.get(b.p), b.start]);
        const y1 = api.coord([col.get(b.p), b.end])[1];
        return {
          type: "rect",
          z2: b.level,
          shape: { x: x - BAR_W / 2 + b.level * (BAR_W / 2), y: y0, width: BAR_W, height: y1 - y0 },
          style: { fill: colorOf(b.p), stroke: b.level > 0 ? t.pageBg : null, lineWidth: b.level > 0 ? 2 : 0 },
        };
      },
    },
    {
      // Messages: arrows between bars and self-call loops
      type: "custom",
      name: "Messages",
      clip: false,
      silent: true,
      z: 3,
      data: rows.map((d) => [col.get(d[SENDER]), d.y]),
      renderItem: (params, api) => {
        const d = rows[params.dataIndex];
        const label = d[MESSAGE] == null ? "" : String(d[MESSAGE]);
        const kind = d.self ? CALL : d[KIND];
        if (d.self) {
          const xOut = edgeX(api, d[SENDER], d.y, 1);
          const yA = api.coord([0, d.y])[1];
          const yB = api.coord([0, d.y + 0.5])[1];
          const xIn = edgeX(api, d[SENDER], d.y + 0.5, 1);
          const xFar = Math.max(xOut, xIn) + LOOP_W;
          return {
            type: "group",
            children: [
              { type: "polyline", shape: { points: [[xOut, yA], [xFar, yA], [xFar, yB], [xIn + 14, yB]] }, style: { stroke: ink, lineWidth: 2, fill: null } },
              arrowHead(xIn, yB, -1, CALL),
              textStyle(label, xFar + 8, (yA + yB) / 2, "left", "middle"),
            ],
          };
        }
        const dir = col.get(d[RECEIVER]) > col.get(d[SENDER]) ? 1 : -1;
        const x1 = edgeX(api, d[SENDER], d.y, dir);
        const x2 = edgeX(api, d[RECEIVER], d.y, -dir);
        const y = api.coord([0, d.y])[1];
        const lineEnd = kind === CALL ? x2 - dir * 14 : x2;
        return {
          type: "group",
          children: [
            { type: "line", shape: { x1, y1: y, x2: lineEnd, y2: y }, style: { stroke: ink, lineWidth: 2, lineDash: kind === REPLY ? [8, 6] : null } },
            arrowHead(x2, y, dir, kind),
            textStyle(label, (x1 + x2) / 2, y - 5, "center", "bottom"),
          ],
        };
      },
    },
    {
      // Key of the three message kinds, below the lifelines
      type: "custom",
      name: "Key",
      clip: false,
      silent: true,
      z: 4,
      data: [[0, 0]],
      renderItem: (params, api) => {
        const yKey = api.coord([0, lastY + 0.9])[1] + 42;
        const xCenter = (api.coord([-0.5, 0])[0] + api.coord([participants.length - 0.5, 0])[0]) / 2;
        const itemW = 290;
        const x0 = xCenter - (itemW * KIND_NAMES.length) / 2;
        return {
          type: "group",
          children: KIND_NAMES.flatMap(([kind, text], k) => {
            const xs = x0 + k * itemW;
            const xe = xs + 60;
            return [
              { type: "line", shape: { x1: xs, y1: yKey, x2: kind === CALL ? xe - 14 : xe, y2: yKey }, style: { stroke: ink, lineWidth: 2, lineDash: kind === REPLY ? [8, 6] : null } },
              arrowHead(xe, yKey, 1, kind),
              { type: "text", style: { text, x: xe + 12, y: yKey, align: "left", verticalAlign: "middle", fill: t.inkSoft, fontSize: 16 } },
            ];
          }),
        };
      },
    },
  ],
});
