// anyplot.ai
// flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 60, bottom: 60, left: 60 };

// Constants
const START = "start"; // the step types of a flowchart; each decides a shape
const PROCESS = "process";
const DECISION = "decision";
const END = "end";
const SHAPE_ORDER = [START, PROCESS, DECISION, END]; // one Imprint color per step type
const [TOP, BOTTOM, LEFT, RIGHT] = ["top", "bottom", "left", "right"]; // the sides an arrow leaves or enters
const LABEL_FONT = 19;
const LINE_HEIGHT = 24;
const WRAP_AT = 13; // labels longer than this many characters break onto two lines

// Columns: set these to your data's column names
const STEP_ID = "Step ID"; // role: step_id
const LABEL = "Label"; // role: label
const STEP_TYPE = "Step type"; // role: step_type
const NEXT_STEP = "Next step"; // role: next_step
const EXIT_LABEL = "Exit answer"; // role: exit_label
const ROW = "Row"; // role: row
const COLUMN = "Column"; // role: column

// Data: replace this block with your own records, one object per arrow and one per end
const rec = (id, label, type, next, exit, row, col) => ({
  [STEP_ID]: id, [LABEL]: label, [STEP_TYPE]: type, [NEXT_STEP]: next, [EXIT_LABEL]: exit, [ROW]: row, [COLUMN]: col,
});
const data = [
  rec("S1", "Observing night begins", "start", "S2", null, 0, 0),
  rec("S2", "Open dome, cool the camera", "process", "S3", null, 1, 0),
  rec("S3", "Sky clear?", "decision", "S4", "yes", 2, 0),
  rec("S3", "Sky clear?", "decision", "S9", "no", 2, 0),
  rec("S4", "Slew to the target star", "process", "S5", null, 3, 0),
  rec("S5", "Guide star locked?", "decision", "S6", "yes", 4, 0),
  rec("S5", "Guide star locked?", "decision", "S10", "no", 4, 0),
  rec("S6", "Expose for 300 s", "process", "S7", null, 5, 0),
  rec("S7", "Star image sharp?", "decision", "S8", "yes", 6, 0),
  rec("S7", "Star image sharp?", "decision", "S11", "no", 6, 0),
  rec("S8", "Frames archived", "end", null, null, 7, 0),
  rec("S9", "Wait 20 minutes", "process", "S3", null, 2, 1),
  rec("S10", "Switch to the off-axis guider", "process", "S6", null, 4, -1),
  rec("S11", "Refocus the telescope", "process", "S6", null, 6, 1),
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Steps (one per step ID) and arrows (one per row with a next step that exists)
const byId = new Map();
for (const d of data) {
  if (d[STEP_ID] == null || byId.has(d[STEP_ID])) continue;
  byId.set(d[STEP_ID], {
    id: d[STEP_ID], label: d[LABEL] ?? "", type: d[STEP_TYPE] ?? PROCESS, row: d[ROW], col: d[COLUMN],
  });
}
const nodes = [...byId.values()];
const edges = data
  .filter((d) => d[NEXT_STEP] != null && byId.has(d[STEP_ID]) && byId.has(d[NEXT_STEP]))
  .map((d) => ({ from: byId.get(d[STEP_ID]), to: byId.get(d[NEXT_STEP]), exit: d[EXIT_LABEL] }));

// Layout fallback without rows and columns: the main path follows each step's first exit from the start,
// every other step stands beside its first placed predecessor, alternating right and left
if (nodes.some((n) => n.row == null || n.col == null)) {
  const placed = new Set();
  let cur = nodes.find((n) => n.type === START) ?? nodes[0];
  for (let r = 0; cur && !placed.has(cur); r += 1) {
    Object.assign(cur, { row: r, col: 0 });
    placed.add(cur);
    cur = edges.find((e) => e.from === cur && !placed.has(e.to))?.to;
  }
  let side = 1;
  for (const n of nodes.filter((m) => !placed.has(m))) {
    const pred = edges.find((e) => e.to === n && placed.has(e.from))?.from;
    Object.assign(n, { row: pred ? pred.row : 0, col: side });
    while (nodes.some((m) => m !== n && placed.has(m) && m.row === n.row && m.col === n.col)) n.col += side;
    placed.add(n);
    side = -side;
  }
}

// Text: break long labels at the space nearest the middle, measure every line
const measure = svg.append("text").style("font-size", `${LABEL_FONT}px`).style("font-family", "sans-serif");
for (const n of nodes) {
  const words = String(n.label).split(" ");
  n.lines = [n.label];
  if (n.label.length > WRAP_AT && words.length > 1) {
    const cuts = d3.range(1, words.length).map((i) => [words.slice(0, i).join(" "), words.slice(i).join(" ")]);
    n.lines = d3.least(cuts, (c) => Math.max(c[0].length, c[1].length));
  }
  n.textW = d3.max(n.lines, (l) => measure.text(l).node().getComputedTextLength());
}
measure.remove();

// One size per step type, large enough for its longest text
const sizeOf = new Map();
for (const [type, group] of d3.group(nodes, (n) => n.type)) {
  const tw = d3.max(group, (n) => n.textW);
  const th = d3.max(group, (n) => n.lines.length) * LINE_HEIGHT;
  // a diamond with half sizes (tw + p, th + p) holds a tw × th text box: (tw/2)/(tw+p) + (th/2)/(th+p) < 1
  sizeOf.set(type, type === DECISION ? [tw + 20, th + 14] : [(tw + 44) / 2, (th + 26) / 2]);
}
for (const n of nodes) [n.hw, n.hh] = sizeOf.get(n.type);

// Grid: rows spread evenly down the canvas, columns beside the main one
const rows = d3.extent(nodes, (n) => n.row);
const maxCol = d3.max(nodes, (n) => Math.abs(n.col)) || 1;
const maxHw = d3.max(nodes, (n) => n.hw);
const topY = margin.top + d3.max(nodes.filter((n) => n.row === rows[0]), (n) => n.hh);
const bottomY = height - margin.bottom - d3.max(nodes.filter((n) => n.row === rows[1]), (n) => n.hh);
const rowGap = rows[1] > rows[0] ? (bottomY - topY) / (rows[1] - rows[0]) : 0;
const colGap = Math.min(340, (width / 2 - margin.left - maxHw) / maxCol);
for (const n of nodes) {
  n.x = width / 2 + n.col * colGap;
  n.y = topY + (n.row - rows[0]) * rowGap;
}

// Arrows: choose the exit corner or side, then the entry side, then the orthogonal route
const port = (n, s) => ({ [TOP]: [n.x, n.y - n.hh], [BOTTOM]: [n.x, n.y + n.hh], [LEFT]: [n.x - n.hw, n.y], [RIGHT]: [n.x + n.hw, n.y] })[s];
const facing = (a, b) => (b.x > a.x ? RIGHT : LEFT);
const isSide = (s) => s === LEFT || s === RIGHT;
// decision exits claim their corners first; an arrow whose entry side is taken joins the line above instead
const usedOut = new Map(nodes.map((n) => [n, new Set()]));
const usedIn = new Map(nodes.map((n) => [n, new Set()]));
const byDecisionFirst = d3.sort(edges, (e) => (e.from.type === DECISION ? 0 : 1));
for (const e of byDecisionFirst) {
  const { from: a, to: b } = e;
  if (a.col === b.col && b.row > a.row) e.out = BOTTOM;
  else if (a.col === b.col) e.out = usedOut.get(a).has(RIGHT) ? LEFT : RIGHT;
  else if (a.type === DECISION || (a.row === b.row && !usedIn.get(a).has(facing(a, b)))) e.out = facing(a, b);
  else e.out = b.row > a.row ? BOTTOM : TOP;
  usedOut.get(a).add(e.out);
  if (a.col === b.col) e.in = b.row > a.row ? TOP : e.out;
  else if (isSide(e.out)) e.in = a.row === b.row ? facing(b, a) : b.row > a.row ? TOP : BOTTOM;
  else e.in = facing(b, a);
  e.junction = isSide(e.in) && usedOut.get(b).has(e.in);
  usedIn.get(b).add(e.in);
}

const arrowPath = [];
for (const e of edges) {
  const { from: a, to: b } = e;
  let p = port(a, e.out);
  let pts;
  if (e.junction) {
    // join the line that enters the earlier step from above, at a right angle
    if (e.out !== TOP && !usedOut.get(a).has(TOP)) p = port(a, TOP);
    const yJ = b.y - b.hh - Math.max(24, (rowGap - 2 * b.hh) / 2);
    const xJ = b.x + (p[0] > b.x ? 1 : -1);
    pts = p[1] === a.y ? [p, [p[0] + (p[0] > b.x ? 30 : -30), p[1]], [p[0] + (p[0] > b.x ? 30 : -30), yJ], [xJ, yJ]] : [p, [p[0], yJ], [xJ, yJ]];
  } else {
    const q = port(b, e.in);
    const vOut = !isSide(e.out);
    const vIn = !isSide(e.in);
    if (vOut && vIn) {
      const my = (p[1] + q[1]) / 2;
      pts = p[0] === q[0] ? [p, q] : [p, [p[0], my], [q[0], my], q];
    } else if (vOut) pts = [p, [p[0], q[1]], q];
    else if (vIn) pts = [p, [q[0], p[1]], q];
    else if (p[1] === q[1]) pts = [p, q];
    else {
      const tx = e.out === RIGHT ? Math.max(p[0], q[0]) + 46 : Math.min(p[0], q[0]) - 46;
      pts = [p, [tx, p[1]], [tx, q[1]], q];
    }
  }
  arrowPath.push({ e, p, pts });
}

// Arrowhead: tip at the end of the path, on the border of the next shape
svg.append("defs").append("marker").attr("id", "arrowhead")
  .attr("viewBox", "0 0 12 12").attr("refX", 12).attr("refY", 6)
  .attr("markerWidth", 12).attr("markerHeight", 12).attr("markerUnits", "userSpaceOnUse").attr("orient", "auto")
  .append("path").attr("d", "M0,0 L12,6 L0,12 Z").attr("fill", t.inkSoft);

svg.append("g").selectAll("path").data(arrowPath).join("path")
  .attr("d", (d) => d3.line()(d.pts))
  .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 2.2)
  .attr("marker-end", "url(#arrowhead)");

// Exit answers right beside the corner they leave
const exitPos = { [BOTTOM]: [10, 22, "start"], [RIGHT]: [10, -10, "start"], [LEFT]: [-10, -10, "end"], [TOP]: [10, -10, "start"] };
svg.append("g").selectAll("text").data(arrowPath.filter((d) => d.e.exit != null)).join("text")
  .attr("x", (d) => d.p[0] + exitPos[d.e.out][0]).attr("y", (d) => d.p[1] + exitPos[d.e.out][1])
  .attr("text-anchor", (d) => exitPos[d.e.out][2])
  .attr("fill", t.ink).style("font-size", "16px").style("font-style", "italic").style("font-weight", "600")
  .text((d) => d.e.exit);

// Shapes: stadium for start and end, rectangle for a process step, diamond for a decision
const types = [...new Set([...SHAPE_ORDER.filter((s) => nodes.some((n) => n.type === s)), ...nodes.map((n) => n.type)])];
const color = d3.scaleOrdinal().domain(types).range(t.palette);
const shape = svg.append("g").selectAll("g").data(nodes).join("g").attr("transform", (n) => `translate(${n.x},${n.y})`);
shape.filter((n) => n.type === DECISION).append("path")
  .attr("d", (n) => `M0,${-n.hh} L${n.hw},0 L0,${n.hh} L${-n.hw},0 Z`);
shape.filter((n) => n.type !== DECISION).append("rect")
  .attr("x", (n) => -n.hw).attr("y", (n) => -n.hh).attr("width", (n) => 2 * n.hw).attr("height", (n) => 2 * n.hh)
  .attr("rx", (n) => (n.type === START || n.type === END ? n.hh : 4));
shape.selectAll("path, rect")
  .attr("fill", (n) => d3.color(color(n.type)).copy({ opacity: 0.2 }).formatRgb())
  .attr("stroke", (n) => color(n.type)).attr("stroke-width", 2.6);
shape.append("text").attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", `${LABEL_FONT}px`).style("font-family", "sans-serif")
  .selectAll("tspan").data((n) => n.lines.map((l, i) => ({ l, dy: (i - (n.lines.length - 1) / 2) * LINE_HEIGHT })))
  .join("tspan").attr("x", 0).attr("y", (d) => d.dy).attr("dominant-baseline", "central").text((d) => d.l);

// Title
svg.append("text").attr("x", width / 2).attr("y", 52).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "20px").style("font-weight", "600")
  .text("Telescope Observing Night · flowchart-basic · javascript · d3 · anyplot.ai");
