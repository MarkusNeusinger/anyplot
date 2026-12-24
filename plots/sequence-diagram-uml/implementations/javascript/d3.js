// anyplot.ai
// sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 85/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 76, right: 110, bottom: 48, left: 110 };

// Constants
const BAR_W = 16; // activation bar width (px)
const NEST_OFFSET = BAR_W / 2; // a nested bar shifts right by half a bar width
const LOOP_W = 34; // width of a self-call loop (px)
const CALL = "call"; // UML message kinds, as the kind column spells them
const ASYNC = "async";
const REPLY = "reply";
const KINDS = [
  { kind: CALL, label: "call (sender waits)" },
  { kind: ASYNC, label: "asynchronous message" },
  { kind: REPLY, label: "reply" },
];

// Columns: set these to your data's column names
const STEP = "Step"; // role: step
const SENDER = "Sender"; // role: sender
const RECEIVER = "Receiver"; // role: receiver
const MESSAGE = "Message"; // role: message
const KIND = "Kind"; // role: kind
const REPLY_TO = "Reply to"; // role: reply_to

// Data: replace this block with your own records, one object per row
const data = [
  [1, "Student", "Thesis portal", "upload thesis PDF", "call", null],
  [2, "Thesis portal", "Thesis portal", "validate file format", "call", null],
  [3, "Thesis portal", "Similarity check", "scan for overlap", "call", null],
  [4, "Similarity check", "Thesis portal", "overlap report", "reply", 3],
  [5, "Thesis portal", "Supervisor", "request sign-off", "call", null],
  [6, "Supervisor", "Supervisor", "read final draft", "call", null],
  [7, "Supervisor", "Exam office", "propose defense date", "call", null],
  [8, "Exam office", "Supervisor", "date booked", "reply", 7],
  [9, "Supervisor", "Thesis portal", "signed off", "reply", 5],
  [10, "Thesis portal", "Library archive", "deposit copy", "async", null],
  [11, "Thesis portal", "Student", "submission accepted", "reply", 1],
].map(([step, sender, receiver, message, kind, replyTo]) => ({
  [STEP]: step, [SENDER]: sender, [RECEIVER]: receiver,
  [MESSAGE]: message, [KIND]: kind, [REPLY_TO]: replyTo,
}));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[STEP] != null).sort((a, b) => a[STEP] - b[STEP]);
const participants = [...new Set(rows.flatMap((d) => [d[SENDER], d[RECEIVER]]))];
const color = d3.scaleOrdinal().domain(participants).range(t.palette);
const firstStep = d3.min(rows, (d) => d[STEP]);
const lastStep = d3.max(rows, (d) => d[STEP]);

const boxTop = margin.top;
const boxH = 48;
const keyH = 44;
const x = d3.scalePoint().domain(participants).range([margin.left, width - margin.right]);
const y = d3.scaleLinear()
  .domain([firstStep - 0.6, lastStep + 0.8])
  .range([boxTop + boxH, height - margin.bottom - keyH]);
const stepH = y(firstStep + 1) - y(firstStep);
const loopFrac = Math.min(0.34, 22 / stepH); // self-call loop drop, in steps

// Activation bars: walk the steps like a call stack
const bars = [];
const runningAt = (who, s) => bars.filter((b) => b.who === who && b.start <= s && s <= b.end);
const addBar = (who, start, end) => {
  const depth = runningAt(who, start).length;
  const bar = { who, start, end, depth };
  bars.push(bar);
  return bar;
};
const starter = rows[0][SENDER];
addBar(starter, firstStep, d3.max(rows.filter((d) => d[SENDER] === starter || d[RECEIVER] === starter), (d) => d[STEP]));
const openCalls = [];
for (const d of rows) {
  const s = d[STEP];
  if (d[KIND] === REPLY) {
    const idx = d[REPLY_TO] != null
      ? openCalls.findLastIndex((c) => c.step === d[REPLY_TO])
      : openCalls.length - 1;
    if (idx >= 0) openCalls.splice(idx, 1)[0].bar.end = s;
  } else if (d[SENDER] === d[RECEIVER]) {
    addBar(d[SENDER], s + loopFrac, s + Math.min(0.62, loopFrac + 0.28));
  } else if (d[KIND] === ASYNC) {
    addBar(d[RECEIVER], s, s + 0.45);
  } else {
    openCalls.push({ step: s, bar: addBar(d[RECEIVER], s, lastStep) });
  }
}

// x of a participant's innermost running bar edge (or its lifeline) at time s
const edgeAt = (who, s, side) => {
  const run = runningAt(who, s);
  if (!run.length) return x(who);
  const depth = d3.max(run, (b) => b.depth);
  return x(who) + depth * NEST_OFFSET + side * BAR_W / 2;
};

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Arrowheads: filled for calls, two open strokes for async messages and replies
const defs = svg.append("defs");
defs.append("marker").attr("id", "head-filled").attr("viewBox", "0 0 12 10")
  .attr("refX", 12).attr("refY", 5).attr("markerWidth", 14).attr("markerHeight", 12)
  .attr("markerUnits", "userSpaceOnUse").attr("orient", "auto")
  .append("path").attr("d", "M0,0 L12,5 L0,10 Z").attr("fill", t.ink);
defs.append("marker").attr("id", "head-open").attr("viewBox", "-1 -1 14 12")
  .attr("refX", 11.5).attr("refY", 5).attr("markerWidth", 16).attr("markerHeight", 14)
  .attr("markerUnits", "userSpaceOnUse").attr("orient", "auto")
  .append("path").attr("d", "M0,0 L11.5,5 L0,10").attr("fill", "none")
  .attr("stroke", t.ink).attr("stroke-width", 1.8).attr("stroke-linejoin", "miter");
const lineStyle = (sel, kind) => sel
  .attr("fill", "none").attr("stroke", t.ink).attr("stroke-width", 1.8)
  .attr("stroke-dasharray", kind === REPLY ? "8 5" : null)
  .attr("marker-end", kind === ASYNC || kind === REPLY ? "url(#head-open)" : "url(#head-filled)");

// Lifelines
const lifeBottom = y(lastStep + 0.8);
svg.append("g").selectAll("line").data(participants).join("line")
  .attr("x1", (p) => x(p)).attr("x2", (p) => x(p))
  .attr("y1", boxTop + boxH).attr("y2", lifeBottom)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.4).attr("stroke-dasharray", "6 6");

// Name boxes
const boxes = svg.append("g").selectAll("g").data(participants).join("g");
const boxText = boxes.append("text").attr("x", (p) => x(p)).attr("y", boxTop + boxH / 2)
  .attr("text-anchor", "middle").attr("dominant-baseline", "central")
  .attr("fill", t.ink).style("font-size", "18px").style("font-weight", "600").text((p) => p);
boxText.each(function (p) { this.__w = this.getComputedTextLength(); });
boxes.insert("rect", "text")
  .attr("x", (p, i, n) => x(p) - (n[i].parentNode.querySelector("text").__w + 32) / 2)
  .attr("width", (p, i, n) => n[i].parentNode.querySelector("text").__w + 32)
  .attr("y", boxTop).attr("height", boxH).attr("rx", 4)
  .attr("fill", t.elevatedBg).attr("stroke", (p) => color(p)).attr("stroke-width", 3);

// Message geometry
const messages = rows.map((d) => {
  const s = d[STEP];
  const self = d[SENDER] === d[RECEIVER];
  if (self) {
    const x0 = edgeAt(d[SENDER], s, 1);
    const x1 = edgeAt(d[SENDER], s + loopFrac, 1);
    return { d, self, x0, x1, y0: y(s), y1: y(s + loopFrac) };
  }
  const dir = x(d[RECEIVER]) > x(d[SENDER]) ? 1 : -1;
  return { d, self, x0: edgeAt(d[SENDER], s, dir), x1: edgeAt(d[RECEIVER], s, -dir), y0: y(s), y1: y(s) };
});

// Label text and its page-colored patch that interrupts the lifelines behind it
const labels = svg.append("g").selectAll("g").data(messages).join("g");
const labelText = labels.append("text")
  .attr("x", (m) => m.self ? Math.max(m.x0, m.x1) + LOOP_W + 10 : (m.x0 + m.x1) / 2)
  .attr("y", (m) => m.self ? (m.y0 + m.y1) / 2 : m.y0 - 9)
  .attr("text-anchor", (m) => m.self ? "start" : "middle")
  .attr("dominant-baseline", (m) => m.self ? "central" : "auto")
  .attr("fill", t.ink).style("font-size", "17px").text((m) => m.d[MESSAGE]);
labelText.each(function (m) {
  const bb = this.getBBox();
  const bottom = m.self ? bb.y + bb.height : m.y0 - 2; // reach down to the arrow line
  d3.select(this.parentNode).insert("rect", "text")
    .attr("x", bb.x - 4).attr("y", bb.y).attr("width", bb.width + 8).attr("height", bottom - bb.y)
    .attr("fill", t.pageBg);
});

// Activation bars, outer levels first so nested bars sit on top
svg.append("g").selectAll("rect").data(d3.sort(bars, (b) => b.depth)).join("rect")
  .attr("x", (b) => x(b.who) + b.depth * NEST_OFFSET - BAR_W / 2).attr("width", BAR_W)
  .attr("y", (b) => y(b.start) - 5).attr("height", (b) => y(b.end) - y(b.start) + 10)
  .attr("fill", (b) => color(b.who))
  .attr("stroke", (b) => b.depth > 0 ? t.pageBg : "none").attr("stroke-width", 1.5);

// Arrows, drawn over lifelines and bars in between
svg.append("g").selectAll("path").data(messages).join("path")
  .attr("d", (m) => m.self
    ? `M${m.x0},${m.y0} H${Math.max(m.x0, m.x1) + LOOP_W} V${m.y1} H${m.x1}`
    : `M${m.x0},${m.y0} H${m.x1}`)
  .call((sel) => sel.each(function (m) { lineStyle(d3.select(this), m.d[KIND]); }));

// Key: a short sample of each line and arrowhead, below the diagram
const keyY = height - margin.bottom + 4;
const key = svg.append("g");
let keyX = 0;
for (const k of KINDS) {
  const item = key.append("g").attr("transform", `translate(${keyX},0)`);
  item.append("path").attr("d", `M0,${keyY} H64`).call((sel) => lineStyle(sel, k.kind));
  const label = item.append("text").attr("x", 76).attr("y", keyY).attr("dominant-baseline", "central")
    .attr("fill", t.inkSoft).style("font-size", "16px").text(k.label);
  keyX += 76 + label.node().getComputedTextLength() + 48;
}
key.attr("transform", `translate(${(width - (keyX - 48)) / 2},0)`);

// Title
const title = "Thesis Submission · sequence-diagram-uml · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 44).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`)
  .style("font-weight", "600").text(title);
