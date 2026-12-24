// anyplot.ai
// sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 85/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;

// Constants: diagram geometry in CSS px (x) and steps (y)
const BAR_W = 18; // activation bar width
const HEAD_L = 16; // arrowhead length
const HEAD_H = 7; // arrowhead half-height
const LOOP_W = 34; // how far a self-call loop reaches to the right
const SELF_DROP = 0.32; // how far a self-call loop runs down, in steps
const SHORT_BAR = 0.62; // length of a self-call or asynchronous bar, in steps
const KEY_W = 250; // width reserved for the key on the right
const MSG_FONT = 15;
// The three message kinds of UML sequence diagrams and their key labels
const CALL = "call";
const ASYNC = "async";
const REPLY = "reply";
const KIND_NAMES = [[CALL, "call (sender waits)"], [ASYNC, "asynchronous message"], [REPLY, "reply"]];
const rect = (x0, x1, y0, y1) => [
  { x: x0, y: y0 }, { x: x1, y: y0 }, { x: x1, y: y1 }, { x: x0, y: y1 }, { x: x0, y: y0 },
];
const shape = (points, fill, stroke, width, dash = []) => ({
  data: points, showLine: true, fill: fill ? "shape" : false, backgroundColor: fill || "transparent",
  borderColor: stroke, borderWidth: width, borderDash: dash, pointRadius: 0, pointHoverRadius: 0, tension: 0,
});

// Columns: set these to your data's column names
const STEP = "Step"; // role: step
const SENDER = "Sender"; // role: sender
const RECEIVER = "Receiver"; // role: receiver
const MESSAGE = "Message"; // role: message
const KIND = "Kind"; // role: kind
const REPLY_TO = "Reply to"; // role: reply_to

// Data: replace this block with your own records, one object per row
const data = [
  { [STEP]: 1, [SENDER]: "Camera trap", [RECEIVER]: "Field gateway", [MESSAGE]: "upload image burst", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 2, [SENDER]: "Field gateway", [RECEIVER]: "Field gateway", [MESSAGE]: "verify checksums", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 3, [SENDER]: "Field gateway", [RECEIVER]: "Species classifier", [MESSAGE]: "classify images", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 4, [SENDER]: "Species classifier", [RECEIVER]: "Species classifier", [MESSAGE]: "detect animals", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 5, [SENDER]: "Species classifier", [RECEIVER]: "Field gateway", [MESSAGE]: "Eurasian lynx, 94 %", [KIND]: "reply", [REPLY_TO]: 3 },
  { [STEP]: 6, [SENDER]: "Field gateway", [RECEIVER]: "Sighting database", [MESSAGE]: "store sighting", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 7, [SENDER]: "Sighting database", [RECEIVER]: "Sighting database", [MESSAGE]: "match known individual", [KIND]: "call", [REPLY_TO]: null },
  { [STEP]: 8, [SENDER]: "Sighting database", [RECEIVER]: "Field gateway", [MESSAGE]: "individual LX-07", [KIND]: "reply", [REPLY_TO]: 6 },
  { [STEP]: 9, [SENDER]: "Field gateway", [RECEIVER]: "Ranger app", [MESSAGE]: "sighting alert", [KIND]: "async", [REPLY_TO]: null },
  { [STEP]: 10, [SENDER]: "Field gateway", [RECEIVER]: "Camera trap", [MESSAGE]: "upload accepted", [KIND]: "reply", [REPLY_TO]: 1 },
];

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[STEP] != null && d[SENDER] != null && d[RECEIVER] != null)
  .sort((a, b) => a[STEP] - b[STEP]);
const n = rows.length;
const participants = [...new Set(rows.flatMap((d) => [d[SENDER], d[RECEIVER]]))];
const left = 120;
const right = W - KEY_W - 170;
const spacing = participants.length > 1 ? (right - left) / (participants.length - 1) : 0;
const xOf = new Map(participants.map((p, i) => [p, participants.length > 1 ? left + i * spacing : (left + right) / 2]));
const colorOf = new Map(participants.map((p, i) => [p, t.palette[i]]));
const yMin = -0.95;
const yMax = n + 0.8;
const hy = HEAD_H / ((H - 60) / (yMax - yMin)); // arrowhead half-height in steps

// Activation bars: a call stack walked in step order (y = evenly spaced position)
const bars = [];
const running = (who, y) => bars.filter((b) => b.who === who && b.y0 <= y + 1e-9 && b.y1 >= y - 1e-9);
const innermost = (who, y) => running(who, y).reduce((a, b) => (!a || b.level > a.level ? b : a), null);
const barEdge = (b, dir) => xOf.get(b.who) + (b.level * BAR_W) / 2 + (dir * BAR_W) / 2;
const edgeOf = (who, y, dir) => {
  const b = innermost(who, y);
  return b ? barEdge(b, dir) : xOf.get(who);
};
const starter = rows[0]?.[SENDER];
const starterLast = rows.reduce((last, d, i) => (d[SENDER] === starter || d[RECEIVER] === starter ? i + 1 : last), 1);
if (n) bars.push({ who: starter, level: 0, y0: 1, y1: starterLast });

const arrows = [];
const loops = [];
const open = [];
rows.forEach((d, i) => {
  const y = i + 1;
  const from = d[SENDER];
  const to = d[RECEIVER];
  const text = `${d[STEP]}: ${d[MESSAGE] ?? ""}`;
  if (from === to) {
    const base = innermost(from, y);
    const xr = base ? barEdge(base, 1) : xOf.get(from);
    const level = base ? base.level + 1 : 0;
    bars.push({ who: from, level, y0: y + SELF_DROP - 1.8 * hy, y1: y + SHORT_BAR });
    loops.push({ xr, tip: xOf.get(from) + (level * BAR_W) / 2 + BAR_W / 2, y, text });
    return;
  }
  const dir = Math.sign(xOf.get(to) - xOf.get(from));
  if (d[KIND] === REPLY) {
    let k = open.findIndex((c) => c.step === d[REPLY_TO]);
    if (k < 0) k = open.findLastIndex((c) => c.receiver === from && c.sender === to);
    const x0 = k >= 0 ? barEdge(open[k].bar, dir) : edgeOf(from, y, dir);
    if (k >= 0) open.splice(k, 1)[0].bar.y1 = y;
    arrows.push({ x0, x1: edgeOf(to, y, -dir), y, kind: REPLY, text });
    return;
  }
  const x0 = edgeOf(from, y, dir);
  const host = innermost(to, y);
  const kind = d[KIND] === ASYNC ? ASYNC : CALL;
  const bar = { who: to, level: host ? host.level + 1 : 0, y0: y, y1: kind === ASYNC ? y + SHORT_BAR : Infinity };
  bars.push(bar);
  if (kind === CALL) open.push({ step: d[STEP], sender: from, receiver: to, bar });
  arrows.push({ x0, x1: barEdge(bar, -dir), y, kind, text });
});
bars.forEach((b) => { if (!Number.isFinite(b.y1)) b.y1 = n; });

// Datasets, listed bottom to top
const datasets = [];
const labels = [];
const filledHead = (tip, y, dir) => shape(
  [{ x: tip, y }, { x: tip - dir * HEAD_L, y: y - hy }, { x: tip - dir * HEAD_L, y: y + hy }, { x: tip, y }],
  t.ink, t.ink, 1,
);
const openHead = (tip, y, dir) => shape(
  [{ x: tip - dir * HEAD_L, y: y - hy }, { x: tip, y }, { x: tip - dir * HEAD_L, y: y + hy }], null, t.ink, 2.5,
);
const boxW = Math.min(participants.length > 1 ? spacing * 0.8 : 200, 200);
participants.forEach((p) => {
  const x = xOf.get(p);
  datasets.push(shape([{ x, y: -0.1 }, { x, y: n + 0.6 }], null, t.inkSoft, 1.6, [7, 6]));
  datasets.push(shape(rect(x - boxW / 2, x + boxW / 2, -0.8, -0.1), t.elevatedBg, colorOf.get(p), 3));
  labels.push({ x, y: -0.45, text: p, font: "bold 16px", align: "center", base: "middle", color: t.ink });
});
[...bars].sort((a, b) => a.level - b.level).forEach((b) => {
  const cx = xOf.get(b.who) + (b.level * BAR_W) / 2;
  datasets.push(shape(rect(cx - BAR_W / 2, cx + BAR_W / 2, b.y0, b.y1), colorOf.get(b.who), t.pageBg, 1.5));
});
arrows.forEach((a) => {
  const dir = Math.sign(a.x1 - a.x0);
  datasets.push(shape([{ x: a.x0, y: a.y }, { x: a.x1, y: a.y }], null, t.ink, 2.5, a.kind === REPLY ? [9, 6] : []));
  datasets.push(a.kind === CALL ? filledHead(a.x1, a.y, dir) : openHead(a.x1, a.y, dir));
  labels.push({ x: (a.x0 + a.x1) / 2, y: a.y, dy: -7, text: a.text, align: "center", base: "bottom", patch: true });
});
loops.forEach((l) => {
  const yb = l.y + SELF_DROP;
  datasets.push(shape(
    [{ x: l.xr, y: l.y }, { x: l.xr + LOOP_W, y: l.y }, { x: l.xr + LOOP_W, y: yb }, { x: l.tip, y: yb }], null, t.ink, 2.5,
  ));
  datasets.push(filledHead(l.tip, yb, -1));
  labels.push({ x: l.xr + LOOP_W + 10, y: l.y + SELF_DROP / 2, text: l.text, align: "left", base: "middle", patch: true });
});

// Key: a short sample of each line and arrowhead, beside the last participant
const kx = W - KEY_W - 30;
labels.push({ x: kx, y: -0.45, text: "Message kinds", font: "bold 15px", align: "left", base: "middle", color: t.ink });
KIND_NAMES.forEach(([kind, name], i) => {
  const y = 0.35 + i * 0.75;
  datasets.push(shape([{ x: kx, y }, { x: kx + 60, y }], null, t.ink, 2.5, kind === REPLY ? [9, 6] : []));
  datasets.push(kind === CALL ? filledHead(kx + 60, y, 1) : openHead(kx + 60, y, 1));
  labels.push({ x: kx + 74, y, text: name, align: "left", base: "middle", color: t.inkSoft });
});
datasets.forEach((ds, i) => { ds.order = datasets.length - i; });

// Text layer: participant names, message texts and key labels; a page-colored patch interrupts lifelines behind text
const textLayer = {
  id: "sequenceText",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    labels.forEach((l) => {
      const px = scales.x.getPixelForValue(l.x);
      const py = scales.y.getPixelForValue(l.y) + (l.dy || 0);
      ctx.font = `${l.font || `${MSG_FONT}px`} ${Chart.defaults.font.family}`;
      ctx.textAlign = l.align;
      ctx.textBaseline = l.base;
      if (l.patch) {
        const w = ctx.measureText(l.text).width;
        const x0 = l.align === "center" ? px - w / 2 : px;
        const top = l.base === "bottom" ? py - MSG_FONT - 2 : py - MSG_FONT / 2 - 3;
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(x0 - 4, top, w + 8, MSG_FONT + 5);
      }
      ctx.fillStyle = l.color || t.ink;
      ctx.fillText(l.text, px, py);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [textLayer],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 0, right: 0, top: 0, bottom: 10 } },
    plugins: {
      title: {
        display: true, text: "sequence-diagram-uml · javascript · chartjs · anyplot.ai",
        color: t.ink, font: { size: 22, weight: "600" }, padding: { top: 16, bottom: 8 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", min: 0, max: W, display: false },
      y: { type: "linear", min: yMin, max: yMax, reverse: true, display: false },
    },
  },
});
