// anyplot.ai
// flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants: the step types that take their own shape; every other type is drawn as a stadium
const DECISION = "decision";
const PROCESS = "process";

// Columns: set these to your data's column names
const STEP_ID = "Step ID";  // role: step_id
const LABEL = "Step text";  // role: label
const STEP_TYPE = "Step type";  // role: step_type
const NEXT_STEP = "Next step";  // role: next_step
const EXIT_LABEL = "Exit answer";  // role: exit_label
const ROW = "Row";  // role: row
const COLUMN = "Column";  // role: column

// Data: replace this block with your own records, one object per arrow and one per end
const step = (id, label, type, row, column) => (next, exit = null) => ({
  [STEP_ID]: id, [LABEL]: label, [STEP_TYPE]: type, [NEXT_STEP]: next, [EXIT_LABEL]: exit, [ROW]: row, [COLUMN]: column,
});
const received = step("S1", "Permit application received", "start", 1, 2);
const checkAddress = step("S2", "Check the proof of address", "process", 2, 2);
const inZone = step("S3", "Address inside the permit zone?", "decision", 3, 2);
const carRegistered = step("S4", "Car registered at this address?", "decision", 4, 2);
const invoice = step("S5", "Send the fee invoice", "process", 5, 2);
const feePaid = step("S6", "Fee paid within 14 days?", "decision", 6, 2);
const mailPermit = step("S7", "Print and mail the permit", "process", 7, 2);
const issued = step("S8", "Parking permit issued", "end", 8, 2);
const requestPapers = step("S9", "Register the car at this address", "process", 4, 3);
const visitorPasses = step("S10", "Offer visitor parking passes", "process", 3, 1);
const newDeadline = step("S11", "Set a new payment deadline", "process", 6, 1);
const declined = step("S12", "Application declined", "end", 4, 1);
const data = [
  received("S2"),
  checkAddress("S3"),
  inZone("S4", "yes"),
  inZone("S10", "no"),
  carRegistered("S5", "yes"),
  carRegistered("S9", "no"),
  invoice("S6"),
  feePaid("S7", "yes"),
  feePaid("S11", "no"),
  mailPermit("S8"),
  issued(null),
  requestPapers("S5"),
  visitorPasses("S12"),
  newDeadline("S5"),
  declined(null),
];

// Plot: reads only data and the constants above
const TITLE = "Residential Parking Permit · flowchart-basic · javascript · chartjs · anyplot.ai";
const TITLE_SIZE = Math.round(22 * Math.min(1, 67 / TITLE.length));
const TEXT_SIZE = 17;
const LINE_HEIGHT = 22;
const PAD = 24;
const FONT = Chart.defaults.font.family;

// One node per step, in the order the records name them
const nodes = new Map();
data.forEach((d) => {
  if (!nodes.has(d[STEP_ID])) {
    nodes.set(d[STEP_ID], { id: d[STEP_ID], label: String(d[LABEL] ?? ""), type: d[STEP_TYPE], row: d[ROW], col: d[COLUMN] });
  }
});
const types = [...new Set([...nodes.values()].map((n) => n.type))];
const typeColor = Object.fromEntries(types.map((type, i) => [type, t.palette[i]]));

// Texts wrap onto two lines at the word break that keeps both lines shortest
const measure = document.createElement("canvas").getContext("2d");
measure.font = `${TEXT_SIZE}px ${FONT}`;
const textWidth = (s) => measure.measureText(s).width;
nodes.forEach((n) => {
  const words = n.label.split(" ");
  n.lines = [n.label];
  if (words.length > 1 && textWidth(n.label) > 170) {
    const splits = words.slice(1).map((_, i) => [words.slice(0, i + 1).join(" "), words.slice(i + 1).join(" ")]);
    n.lines = splits.reduce((a, b) => (Math.max(...b.map(textWidth)) < Math.max(...a.map(textWidth)) ? b : a));
  }
});

// One size per step type, large enough for its longest text
const size = Object.fromEntries(types.map((type) => {
  const members = [...nodes.values()].filter((n) => n.type === type);
  const w = Math.max(...members.flatMap((n) => n.lines.map(textWidth)));
  const h = Math.max(...members.map((n) => n.lines.length)) * LINE_HEIGHT;
  if (type === DECISION) return [type, { w: 2 * w + 44, h: 2 * h + 30 }];
  if (type === PROCESS) return [type, { w: w + 40, h: h + 28 }];
  return [type, { w: w + h + 40, h: h + 26 }];
}));
const halfW = (n) => size[n.type].w / 2;
const halfH = (n) => size[n.type].h / 2;

// Grid: the start's column is the main center line, rows run top to bottom
const area = { w: window.ANYPLOT_SIZE.width - 2 * PAD, h: window.ANYPLOT_SIZE.height - 2 * PAD - TITLE_SIZE * 1.2 - 20 };
const all = [...nodes.values()];
const maxW = Math.max(...Object.values(size).map((s) => s.w));
const rows = all.map((n) => n.row);
const cols = all.map((n) => n.col);
const [rowMin, rowMax] = [Math.min(...rows), Math.max(...rows)];
// Each row is as tall as its tallest shape, and the gaps between rows are equal
const rowHeight = Array.from({ length: rowMax - rowMin + 1 }, (_, i) =>
  Math.max(0, ...all.filter((n) => n.row === rowMin + i).map((n) => size[n.type].h)));
const rowGap = (area.h - 20 - rowHeight.reduce((a, b) => a + b, 0)) / Math.max(1, rowHeight.length - 1);
const rowCenter = rowHeight.map((h, i) => 10 + rowHeight.slice(0, i).reduce((a, b) => a + b + rowGap, 0) + h / 2);
const colStep = maxW + 90;
const colMid = (Math.min(...cols) + Math.max(...cols)) / 2;
all.forEach((n) => {
  n.x = (n.col - colMid) * colStep;
  n.y = rowCenter[n.row - rowMin];
});

// Outline of each shape as a closed polygon that starts and ends mid-edge, so the seam stays invisible
const outline = (n) => {
  const [x, y, w, h] = [n.x, n.y, halfW(n), halfH(n)];
  if (n.type === DECISION) {
    return [[x + w / 2, y - h / 2], [x + w, y], [x, y + h], [x - w, y], [x, y - h], [x + w / 2, y - h / 2]];
  }
  if (n.type === PROCESS) return [[x, y - h], [x + w, y - h], [x + w, y + h], [x - w, y + h], [x - w, y - h], [x, y - h]];
  const arc = (cx, from) => Array.from({ length: 19 }, (_, i) => {
    const a = from + (Math.PI * i) / 18;
    return [cx + h * Math.cos(a), y + h * Math.sin(a)];
  });
  return [[x, y - h], ...arc(x + w - h, -Math.PI / 2), ...arc(x - w + h, Math.PI / 2), [x, y - h]];
};

// Arrows in horizontal and vertical pieces, from border to border
const route = (s, g) => {
  const dir = Math.sign(g.x - s.x);
  if (g.col === s.col && g.row > s.row) return [[s.x, s.y + halfH(s)], [g.x, g.y - halfH(g)]];
  if (g.col !== s.col && g.row === s.row) return [[s.x + dir * halfW(s), s.y], [g.x - dir * halfW(g), g.y]];
  if (g.col !== s.col && s.type === DECISION) {
    return [[s.x + dir * halfW(s), s.y], [g.x, s.y], [g.x, g.y + (g.y > s.y ? -1 : 1) * halfH(g)]];
  }
  // A loop back up leaves on the far side and rises on its own track outside the source column
  if (g.col !== s.col && g.row < s.row) {
    const loopTrack = s.x - dir * colStep / 2;
    return [[s.x - dir * halfW(s), s.y], [loopTrack, s.y], [loopTrack, g.y], [g.x - dir * halfW(g), g.y]];
  }
  if (g.col !== s.col) return [[s.x, s.y + Math.sign(g.y - s.y) * halfH(s)], [s.x, g.y], [g.x - dir * halfW(g), g.y]];
  const track = s.x + colStep / 2;
  return [[s.x + halfW(s), s.y], [track, s.y], [track, g.y], [g.x + halfW(g), g.y]];
};
const ARROW_LENGTH = 13;
const ARROW_HALF = 6.5;
const edges = data.filter((d) => d[NEXT_STEP] != null && nodes.has(d[NEXT_STEP])).map((d) => {
  const path = route(nodes.get(d[STEP_ID]), nodes.get(d[NEXT_STEP]));
  const [[ax, ay], [bx, by]] = path.slice(-2);
  const len = Math.hypot(bx - ax, by - ay) || 1;
  const [ux, uy] = [(bx - ax) / len, (by - ay) / len];
  const base = [bx - ux * ARROW_LENGTH, by - uy * ARROW_LENGTH];
  const head = [[bx, by], [base[0] - uy * ARROW_HALF, base[1] + ux * ARROW_HALF], [base[0] + uy * ARROW_HALF, base[1] - ux * ARROW_HALF], [bx, by]];
  return { path: [...path.slice(0, -1), base], head, exit: d[EXIT_LABEL], start: path[0], next: path[1] };
});

const points = (list) => list.map(([x, y]) => ({ x, y }));
const shapeSets = all.map((n) => ({
  label: n.label,
  data: points(outline(n)),
  showLine: true,
  fill: "shape",
  backgroundColor: typeColor[n.type] + "33",
  borderColor: typeColor[n.type],
  borderWidth: 2.5,
  pointRadius: 0,
  pointHoverRadius: 0,
  clip: false,
}));
const lineSets = edges.map((e) => ({
  data: points(e.path), showLine: true, borderColor: t.inkSoft, borderWidth: 2, pointRadius: 0, pointHoverRadius: 0, clip: false,
}));
const headSets = edges.map((e) => ({
  data: points(e.head), showLine: true, fill: "shape", backgroundColor: t.inkSoft, borderColor: t.inkSoft, borderWidth: 1,
  pointRadius: 0, pointHoverRadius: 0, clip: false,
}));

// Step texts inside their shapes and exit answers beside their corners
const textLayer = {
  id: "flowText",
  afterDatasetsDraw(chart) {
    const { ctx, scales: { x: sx, y: sy } } = chart;
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.font = `${TEXT_SIZE}px ${FONT}`;
    all.forEach((n) => n.lines.forEach((line, i) => {
      ctx.fillText(line, sx.getPixelForValue(n.x), sy.getPixelForValue(n.y + (i - (n.lines.length - 1) / 2) * LINE_HEIGHT));
    }));
    ctx.font = `italic 600 ${TEXT_SIZE - 1}px ${FONT}`;
    edges.filter((e) => e.exit != null && e.exit !== "").forEach((e) => {
      const [[x0, y0], [x1, y1]] = [e.start, e.next];
      const horizontal = Math.abs(x1 - x0) > Math.abs(y1 - y0);
      ctx.textAlign = horizontal ? "center" : "left";
      const lx = horizontal ? x0 + Math.sign(x1 - x0) * 24 : x0 + 9;
      const ly = horizontal ? y0 - 13 : y0 + Math.sign(y1 - y0) * 14;
      ctx.fillText(e.exit, sx.getPixelForValue(lx), sy.getPixelForValue(ly));
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...lineSets, ...headSets, ...shapeSets] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: PAD },
    plugins: {
      title: { display: true, text: TITLE, color: t.ink, font: { size: TITLE_SIZE, weight: "600" }, padding: 10 },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", display: false, min: -area.w / 2, max: area.w / 2 },
      y: { type: "linear", display: false, min: 0, max: area.h, reverse: true },
    },
  },
  plugins: [textLayer],
});
