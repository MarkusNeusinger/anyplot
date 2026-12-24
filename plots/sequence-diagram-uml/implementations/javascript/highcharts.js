// anyplot.ai
// sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the three message kinds of UML sequence diagrams
const CALL = "call";
const ASYNC = "async";
const REPLY = "reply";

// Columns: set these to your data's column names
const STEP = "Step";  // role: step
const SENDER = "Sender";  // role: sender
const RECEIVER = "Receiver";  // role: receiver
const MESSAGE = "Message";  // role: message
const KIND = "Kind";  // role: kind
const REPLY_TO = "Reply to";  // role: reply_to

// Data: replace this block with your own records, one object per row
const data = [
  { [STEP]: 1, [SENDER]: "Contractor app", [RECEIVER]: "Permit portal", [MESSAGE]: "submit application", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 2, [SENDER]: "Permit portal", [RECEIVER]: "Permit portal", [MESSAGE]: "validate drawings", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 3, [SENDER]: "Permit portal", [RECEIVER]: "Zoning registry", [MESSAGE]: "check setbacks", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 4, [SENDER]: "Zoning registry", [RECEIVER]: "Permit portal", [MESSAGE]: "setbacks ok", [KIND]: "reply", [REPLY_TO]: 3 },
  { [STEP]: 5, [SENDER]: "Permit portal", [RECEIVER]: "Neighbor notices", [MESSAGE]: "notify neighbors", [KIND]: "async", [REPLY_TO]: null },
  { [STEP]: 6, [SENDER]: "Permit portal", [RECEIVER]: "Structural engineer", [MESSAGE]: "request load review", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 7, [SENDER]: "Structural engineer", [RECEIVER]: "Structural engineer", [MESSAGE]: "compute floor loads", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 8, [SENDER]: "Structural engineer", [RECEIVER]: "Fire marshal", [MESSAGE]: "check fire exits", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 9, [SENDER]: "Fire marshal", [RECEIVER]: "Structural engineer", [MESSAGE]: "exits approved", [KIND]: "reply", [REPLY_TO]: 8 },
  { [STEP]: 10, [SENDER]: "Structural engineer", [RECEIVER]: "Permit portal", [MESSAGE]: "review passed", [KIND]: "reply", [REPLY_TO]: 6 },
  { [STEP]: 11, [SENDER]: "Permit portal", [RECEIVER]: "Zoning registry", [MESSAGE]: "record permit", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 12, [SENDER]: "Zoning registry", [RECEIVER]: "Permit portal", [MESSAGE]: "permit recorded", [KIND]: "reply", [REPLY_TO]: 11 },
  { [STEP]: 13, [SENDER]: "Permit portal", [RECEIVER]: "Contractor app", [MESSAGE]: "permit issued", [KIND]: "reply", [REPLY_TO]: 1 },
];

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[STEP] != null && d[SENDER] != null && d[RECEIVER] != null)
  .sort((a, b) => a[STEP] - b[STEP]);
const participants = [];
rows.forEach((d) => [d[SENDER], d[RECEIVER]].forEach((p) => participants.includes(p) || participants.push(p)));
const col = Object.fromEntries(participants.map((p, i) => [p, i]));
const color = (p) => t.palette[col[p] % t.palette.length];
const level = rows.map((d, i) => i + 1); // evenly spaced heights, one per message, in step order
const lastY = rows.length;

// Geometry: fixed margins, so a pixel length converts into axis units
const MARGIN = { top: 70, right: 30, bottom: 20, left: 30 };
const X_MIN = -0.55;
const X_MAX = participants.length - 0.45;
const Y_MIN = -0.6;
const Y_MAX = lastY + 2.2;
const pxX = (X_MAX - X_MIN) / (window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right);
const pxY = (Y_MAX - Y_MIN) / (window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom);
const BAR_PX = 14;
const HALF = (BAR_PX / 2) * pxX;
const SELF_DROP = 0.3; // a self call ends this far below where it leaves

// Activation bars from the call stack: a reply closes the call it answers
const bars = [];
const openCalls = [];
const depthAt = (p, y) => bars.filter((b) => b.p === p && b.y0 <= y && y <= b.y1).length;
rows.forEach((d, i) => {
  const y = level[i];
  const kind = d[KIND];
  if (kind === REPLY) {
    const idx = d[REPLY_TO] != null ? openCalls.findIndex((c) => c.step === d[REPLY_TO]) : openCalls.length - 1;
    const call = openCalls.splice(idx >= 0 ? idx : openCalls.length - 1, 1)[0];
    if (call) call.bar.y1 = y;
  } else if (d[SENDER] === d[RECEIVER]) {
    bars.push({ p: d[RECEIVER], y0: y + SELF_DROP - 0.1, y1: y + 0.55, lvl: depthAt(d[RECEIVER], y + SELF_DROP) });
  } else {
    const bar = { p: d[RECEIVER], y0: y, y1: kind === ASYNC ? y + 0.6 : lastY, lvl: depthAt(d[RECEIVER], y) };
    bars.push(bar);
    if (kind !== ASYNC) openCalls.push({ step: d[STEP], bar });
  }
});

// The bar a message touches at height y: the innermost one running there
const innermost = (p, y) => bars.filter((b) => b.p === p && b.y0 <= y && y <= b.y1).sort((a, b) => b.lvl - a.lvl)[0];
const barX = (b) => col[b.p] + b.lvl * HALF;
const edge = (p, y, side) => {
  const b = innermost(p, y);
  return b ? barX(b) + side * HALF : col[p];
};

// Arrows, arrowheads and texts
const lines = { [CALL]: [], [ASYNC]: [], [REPLY]: [] };
const heads = [];
const labels = [];
rows.forEach((d, i) => {
  const y = level[i];
  const kind = d[KIND] in lines ? d[KIND] : CALL;
  const text = d[MESSAGE] ?? "";
  if (d[SENDER] === d[RECEIVER]) {
    const out = edge(d[SENDER], y - 0.01, 1);
    const loopX = out + 34 * pxX;
    const yEnd = y + SELF_DROP;
    const inX = edge(d[SENDER], yEnd, 1);
    lines[CALL].push([out, y], [loopX, y], [loopX, yEnd], [inX, yEnd], null);
    heads.push({ x: inX, y: yEnd, marker: { symbol: "arrowFilledLeft" } });
    labels.push({ x: loopX + 8 * pxX, y: y + SELF_DROP / 2, text, align: "left", self: true });
    return;
  }
  const dir = col[d[RECEIVER]] > col[d[SENDER]] ? 1 : -1;
  const x0 = edge(d[SENDER], y, dir);
  const x1 = edge(d[RECEIVER], y, -dir);
  lines[kind].push([x0, y], [x1, y], null);
  const symbol = (kind === CALL ? "arrowFilled" : "arrowOpen") + (dir > 0 ? "Right" : "Left");
  heads.push({ x: x1, y, marker: { symbol, fillColor: kind === CALL ? t.ink : "none" } });
  labels.push({ x: x0 + dir * 8 * pxX, y, text, align: dir > 0 ? "left" : "right", self: false });
});

// Arrowhead shapes: the tip sits on the point, the body trails behind it
Object.assign(Highcharts.SVGRenderer.prototype.symbols, {
  arrowFilledRight: (x, y, w, h) => ["M", x, y, "L", x + w / 2, y + h / 2, "L", x, y + h, "Z"],
  arrowFilledLeft: (x, y, w, h) => ["M", x + w, y, "L", x + w / 2, y + h / 2, "L", x + w, y + h, "Z"],
  arrowOpenRight: (x, y, w, h) => ["M", x, y, "L", x + w / 2, y + h / 2, "L", x, y + h],
  arrowOpenLeft: (x, y, w, h) => ["M", x + w, y, "L", x + w / 2, y + h / 2, "L", x + w, y + h],
});

// The key: a short sample of each message kind below the last lifeline
const keyY = lastY + 1.55;
const keyItems = [
  { kind: CALL, name: "call (sender waits)", symbol: "arrowFilledRight", fill: t.ink },
  { kind: ASYNC, name: "asynchronous message", symbol: "arrowOpenRight", fill: "none" },
  { kind: REPLY, name: "reply", symbol: "arrowOpenRight", fill: "none" },
];
// widths in px: sample line, gap, text (about 8 px per character at 15 px), space to the next entry
const keyWidths = keyItems.map((k) => 60 + 10 + k.name.length * 8 + 40);
let keyX = participants.length - 1 - keyWidths.reduce((a, b) => a + b, 0) * pxX;
keyItems.forEach((k, i) => {
  const xe = keyX + 60 * pxX;
  lines[k.kind].push([keyX, keyY], [xe, keyY], null);
  heads.push({ x: xe, y: keyY, marker: { symbol: k.symbol, fillColor: k.fill } });
  labels.push({ x: xe + 10 * pxX, y: keyY, text: k.name, align: "left", self: true });
  keyX += keyWidths[i] * pxX;
});

const arrowLine = (kind, dash) => ({
  type: "line",
  data: lines[kind],
  color: t.ink,
  lineWidth: 1.8,
  dashStyle: dash,
  zIndex: 4,
  cropThreshold: Infinity,
  enableMouseTracking: false,
  marker: { enabled: false },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Building Permit Approval · sequence-diagram-uml · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "20px", fontWeight: "600" },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  xAxis: { visible: false, min: X_MIN, max: X_MAX, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, reversed: true, min: Y_MIN, max: Y_MAX, startOnTick: false, endOnTick: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
  },
  series: [
    // Lifelines, dashed, from each name box to below the last step
    {
      type: "line",
      data: participants.flatMap((p) => [[col[p], 0], [col[p], lastY + 0.8], null]),
      color: t.inkSoft,
      lineWidth: 1.2,
      dashStyle: "Dash",
      zIndex: 1,
      enableMouseTracking: false,
      marker: { enabled: false },
    },
    // Activation bars as wide vertical lines, outer levels first; a nested bar gets a page-colored edge.
    // linecap "square" makes Highcharts skip its round cap, so the SVG butt end draws a rectangle.
    ...bars
      .slice()
      .sort((a, b) => a.lvl - b.lvl)
      .flatMap((b) => [
        {
          type: "line",
          data: [[barX(b), b.y0 - 2 * pxY], [barX(b), b.y1 + 2 * pxY]],
          color: t.pageBg,
          lineWidth: b.lvl > 0 ? BAR_PX + 4 : 0,
          linecap: "square",
          zIndex: 2 + b.lvl * 0.01,
          enableMouseTracking: false,
          marker: { enabled: false },
        },
        {
          type: "line",
          name: b.p,
          data: [[barX(b), b.y0], [barX(b), b.y1]],
          color: color(b.p),
          lineWidth: BAR_PX,
          linecap: "square",
          zIndex: 2 + b.lvl * 0.01 + 0.005,
          enableMouseTracking: false,
          marker: { enabled: false },
        },
      ]),
    arrowLine(CALL, "Solid"),
    arrowLine(ASYNC, "Solid"),
    arrowLine(REPLY, "Dash"),
    // Arrowheads
    {
      type: "scatter",
      data: heads,
      color: t.ink,
      zIndex: 5,
      enableMouseTracking: false,
      marker: { radius: 6, lineColor: t.ink, lineWidth: 1.8 },
    },
    // Message texts above their arrows, on a page-colored patch over the lifelines
    {
      type: "scatter",
      data: labels.map((l) => ({
        x: l.x,
        y: l.y,
        name: l.text,
        dataLabels: { align: l.align, verticalAlign: l.self ? "middle" : "bottom", y: l.self ? 0 : -3 },
      })),
      zIndex: 6,
      enableMouseTracking: false,
      marker: { enabled: false },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        defer: false,
        formatter: function () {
          return this.point.name;
        },
        style: { color: t.ink, fontSize: "15px", fontWeight: "normal", textOutline: "none" },
        backgroundColor: t.pageBg,
        padding: 2,
      },
    },
    // Name boxes at the top of the lifelines, bordered in each participant's Imprint color
    {
      type: "scatter",
      data: participants.map((p) => ({
        x: col[p],
        y: 0,
        name: p,
        dataLabels: { borderColor: color(p) },
      })),
      zIndex: 7,
      enableMouseTracking: false,
      marker: { enabled: false },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        align: "center",
        verticalAlign: "middle",
        y: 0,
        format: "{point.name}",
        backgroundColor: t.elevatedBg,
        borderWidth: 2.5,
        borderRadius: 4,
        padding: 10,
        style: { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" },
      },
    },
  ],
});
