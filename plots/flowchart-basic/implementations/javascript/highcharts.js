// anyplot.ai
// flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const [START, PROCESS, DECISION, END] = ["start", "process", "decision", "end"]; // the step types of the spec
const STEP_TYPES = [START, PROCESS, DECISION, END]; // one shape and one Imprint color per type
const SHAPES = { [START]: "stadium", [PROCESS]: "rectangle", [DECISION]: "diamond", [END]: "stadium" };
const FONT = 16; // px of the text inside the shapes
const CHAR_W = 0.54 * FONT; // average glyph width of that text
const LINE_H = 1.25 * FONT;
const WRAP = 14; // labels longer than this many characters go on two lines
const HEAD = 13; // arrowhead length in px
const TRACK_OFF = 34; // distance of a loop track from the shape it leaves

// Columns: set these to your data's column names
const STEP_ID = "Step";  // role: step_id
const LABEL = "Label";  // role: label
const STEP_TYPE = "Step type";  // role: step_type
const NEXT_STEP = "Next step";  // role: next_step
const EXIT_LABEL = "Exit";  // role: exit_label
const ROW = "Row";  // role: row
const COLUMN = "Column";  // role: column

// Data: replace this block with your own records, one object per arrow or end
const data = [
  { [STEP_ID]: "S1", [LABEL]: "Bake day begins", [STEP_TYPE]: "start", [NEXT_STEP]: "S2", [EXIT_LABEL]: null, [ROW]: 1, [COLUMN]: 2 },
  { [STEP_ID]: "S2", [LABEL]: "Starter bubbly?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S3", [EXIT_LABEL]: "yes", [ROW]: 2, [COLUMN]: 2 },
  { [STEP_ID]: "S2", [LABEL]: "Starter bubbly?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S9", [EXIT_LABEL]: "no", [ROW]: 2, [COLUMN]: 2 },
  { [STEP_ID]: "S3", [LABEL]: "Mix the dough", [STEP_TYPE]: "process", [NEXT_STEP]: "S4", [EXIT_LABEL]: null, [ROW]: 3, [COLUMN]: 2 },
  { [STEP_ID]: "S4", [LABEL]: "Kitchen warm enough?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S5", [EXIT_LABEL]: "yes", [ROW]: 4, [COLUMN]: 2 },
  { [STEP_ID]: "S4", [LABEL]: "Kitchen warm enough?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S10", [EXIT_LABEL]: "no", [ROW]: 4, [COLUMN]: 2 },
  { [STEP_ID]: "S5", [LABEL]: "Let the dough rise", [STEP_TYPE]: "process", [NEXT_STEP]: "S6", [EXIT_LABEL]: null, [ROW]: 5, [COLUMN]: 2 },
  { [STEP_ID]: "S6", [LABEL]: "Shape and bake the loaf", [STEP_TYPE]: "process", [NEXT_STEP]: "S7", [EXIT_LABEL]: null, [ROW]: 6, [COLUMN]: 2 },
  { [STEP_ID]: "S7", [LABEL]: "Crust deep brown?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S8", [EXIT_LABEL]: "yes", [ROW]: 7, [COLUMN]: 2 },
  { [STEP_ID]: "S7", [LABEL]: "Crust deep brown?", [STEP_TYPE]: "decision", [NEXT_STEP]: "S11", [EXIT_LABEL]: "no", [ROW]: 7, [COLUMN]: 2 },
  { [STEP_ID]: "S8", [LABEL]: "Loaf ready to cool", [STEP_TYPE]: "end", [NEXT_STEP]: null, [EXIT_LABEL]: null, [ROW]: 8, [COLUMN]: 2 },
  { [STEP_ID]: "S9", [LABEL]: "Wait two more hours", [STEP_TYPE]: "process", [NEXT_STEP]: "S2", [EXIT_LABEL]: null, [ROW]: 2, [COLUMN]: 3 },
  { [STEP_ID]: "S10", [LABEL]: "Proof in the oven with the light on", [STEP_TYPE]: "process", [NEXT_STEP]: "S5", [EXIT_LABEL]: null, [ROW]: 4, [COLUMN]: 1 },
  { [STEP_ID]: "S11", [LABEL]: "Bake five more minutes", [STEP_TYPE]: "process", [NEXT_STEP]: "S7", [EXIT_LABEL]: null, [ROW]: 7, [COLUMN]: 3 },
];

// Plot: reads only data and the constants above
// Steps, in the order of their first row, and the arrows between known steps
const steps = new Map();
data.forEach((d) => {
  const id = String(d[STEP_ID] ?? "");
  if (!id || steps.has(id)) return;
  const type = STEP_TYPES.includes(d[STEP_TYPE]) ? d[STEP_TYPE] : PROCESS;
  steps.set(id, { id, type, label: String(d[LABEL] ?? ""), row: Number(d[ROW]), col: Number(d[COLUMN]), out: [] });
});
const edges = data
  .filter((d) => d[NEXT_STEP] != null && d[NEXT_STEP] !== "" && steps.has(String(d[STEP_ID])) && steps.has(String(d[NEXT_STEP])))
  .map((d) => ({ from: steps.get(String(d[STEP_ID])), to: steps.get(String(d[NEXT_STEP])), exit: d[EXIT_LABEL] ?? "" }));
edges.forEach((e) => e.from.out.push(e));
const stepList = [...steps.values()];
const start = stepList.find((s) => s.type === START) ?? stepList[0];

// Breadth-first depth from the start: an arrow back to a step that reaches its source is a loop
const depth = new Map([[start, 0]]);
const queue = [start];
while (queue.length) {
  const s = queue.shift();
  s.out.forEach((e) => {
    if (!depth.has(e.to)) {
      depth.set(e.to, depth.get(s) + 1);
      queue.push(e.to);
    }
  });
}
const reaches = (a, b) => {
  const seen = new Set([a]);
  const todo = [a];
  while (todo.length) {
    const s = todo.shift();
    if (s === b) return true;
    s.out.forEach((e) => !seen.has(e.to) && (seen.add(e.to), todo.push(e.to)));
  }
  return false;
};
edges.forEach((e) => {
  e.back = (depth.get(e.to) ?? Infinity) <= (depth.get(e.from) ?? Infinity) && reaches(e.to, e.from);
});

// Layout: row and column from the data; steps without them follow the main path or the step that leads to them
const placed = stepList.filter((s) => Number.isFinite(s.row) && Number.isFinite(s.col));
if (placed.length < stepList.length) {
  const mainCol = placed.length ? placed[0].col : 1;
  const taken = new Set(placed.map((s) => `${s.row},${s.col}`));
  let s = start;
  let r = placed.length ? Math.min(...placed.map((p) => p.row)) : 1;
  while (s && !Number.isFinite(s.row)) {
    s.row = r;
    s.col = mainCol;
    taken.add(`${r},${mainCol}`);
    r += 1;
    s = s.out.map((e) => e.to).find((n) => !Number.isFinite(n.row));
  }
  [...depth.keys(), ...stepList].forEach((n) => {
    if (Number.isFinite(n.row) && Number.isFinite(n.col)) return;
    const parent = edges.find((e) => e.to === n && Number.isFinite(e.from.row))?.from;
    n.row = parent ? parent.row : r++;
    n.col = (parent ? parent.col : mainCol) + 1;
    while (taken.has(`${n.row},${n.col}`)) n.col += 1;
    taken.add(`${n.row},${n.col}`);
  });
}

// Text on two balanced lines where needed, and one size per step type from its longest text
stepList.forEach((s) => {
  const words = s.label.split(" ");
  s.lines = [s.label];
  if (s.label.length > WRAP && words.length > 1) {
    let best = Infinity;
    for (let i = 1; i < words.length; i++) {
      const a = words.slice(0, i).join(" ");
      const b = words.slice(i).join(" ");
      if (Math.max(a.length, b.length) < best) {
        best = Math.max(a.length, b.length);
        s.lines = [a, b];
      }
    }
  }
});
const size = {};
STEP_TYPES.forEach((type) => {
  const ofType = stepList.filter((s) => s.type === type);
  const textW = Math.max(4, ...ofType.flatMap((s) => s.lines.map((l) => l.length))) * CHAR_W;
  const textH = Math.max(1, ...ofType.map((s) => s.lines.length)) * LINE_H;
  if (SHAPES[type] === "diamond") size[type] = { hw: textW + 14, hh: textH + 14 };
  else if (SHAPES[type] === "stadium") size[type] = { hw: textW / 2 + textH / 2 + 26, hh: textH / 2 + 12 };
  else size[type] = { hw: textW / 2 + 20, hh: textH / 2 + 13 };
});

// Shape centers in plot pixels: columns spread over the width, rows evenly down the height
const W = window.ANYPLOT_SIZE.width - 20;
const H = window.ANYPLOT_SIZE.height - 84;
const rows = stepList.map((s) => s.row);
const cols = stepList.map((s) => s.col);
const [minRow, maxRow, minCol, maxCol] = [Math.min(...rows), Math.max(...rows), Math.min(...cols), Math.max(...cols)];
const maxHH = Math.max(...stepList.map((s) => size[s.type].hh));
const rowPitch = (H - 2 * maxHH - 8) / Math.max(1, maxRow - minRow);
const colPitch = W / (maxCol - minCol + 1.6);
stepList.forEach((s) => {
  Object.assign(s, size[s.type]);
  s.cx = (s.col - minCol + 0.8) * colPitch;
  s.cy = maxHH + 4 + (s.row - minRow) * rowPitch;
});
const side = (s, where) =>
  ({ top: [s.cx, s.cy - s.hh], bottom: [s.cx, s.cy + s.hh], left: [s.cx - s.hw, s.cy], right: [s.cx + s.hw, s.cy] })[where];

// Exits: the arrow that continues straight down leaves at the bottom, the others at the corner toward their target
stepList.forEach((s) => {
  const free = ["bottom", "right", "left"];
  const down = s.out.find((e) => !e.back && e.to.col === s.col && e.to.row > s.row) ?? (s.type !== DECISION ? s.out[0] : null);
  s.out.forEach((e) => {
    let where = e === down ? "bottom" : e.to.cx < s.cx ? "left" : "right";
    if (e.back) where = e.to.cx < s.cx ? "right" : "left";
    if (s.type === DECISION && !free.includes(where)) where = free[0];
    if (s.type === DECISION) free.splice(free.indexOf(where), 1);
    e.where = where;
  });
});

// Routes in horizontal and vertical pieces; loops run on a track beside their shape and join the line into the earlier step
const routes = [];
edges
  .filter((e) => !e.back)
  .forEach((e) => {
    const [s, n] = [e.from, e.to];
    const p0 = side(s, e.where);
    let pts;
    if (e.where === "bottom" && n.col === s.col) pts = [p0, side(n, "top")];
    else if (e.where === "bottom" && n.cy > s.cy) pts = [p0, [s.cx, n.cy], side(n, n.cx < s.cx ? "right" : "left")];
    else if (Math.abs(n.cy - s.cy) < 1) pts = [p0, side(n, n.cx < s.cx ? "right" : "left")];
    else pts = [p0, [n.cx, p0[1]], side(n, n.cy > s.cy ? "top" : "bottom")];
    if (pts.at(-1)[1] === n.cy - n.hh) n.topIn = true;
    routes.push({ e, pts, head: true });
  });
edges
  .filter((e) => e.back)
  .forEach((e) => {
    const [s, n] = [e.from, e.to];
    const p0 = side(s, e.where);
    const trackX = p0[0] + (e.where === "right" ? TRACK_OFF : -TRACK_OFF);
    const above = stepList.filter((m) => m.col === n.col && m.row < n.row).sort((a, b) => b.row - a.row)[0];
    const joinY = above ? (above.cy + above.hh + n.cy - n.hh) / 2 : n.cy - n.hh - TRACK_OFF;
    const pts = [p0, [trackX, p0[1]], [trackX, joinY], [n.cx, joinY]];
    if (!n.topIn) pts.push(side(n, "top"));
    routes.push({ e, pts, head: !n.topIn, junction: n.topIn ? [n.cx, joinY] : null });
  });

// The line of each arrow stops under its head, and the head points along the last piece
const lineData = [];
const heads = { up: [], down: [], left: [], right: [] };
routes.forEach((r) => {
  const pts = r.pts.map((p) => [...p]);
  if (r.head) {
    const [a, b] = pts.slice(-2);
    const dir = b[0] === a[0] ? (b[1] > a[1] ? "down" : "up") : b[0] > a[0] ? "right" : "left";
    heads[dir].push({ x: b[0], y: b[1] });
    const back = { down: [0, -1], up: [0, 1], right: [-1, 0], left: [1, 0] }[dir];
    pts[pts.length - 1] = [b[0] + back[0] * HEAD * 0.6, b[1] + back[1] * HEAD * 0.6];
  }
  pts.forEach(([x, y]) => lineData.push({ x, y }));
  lineData.push(null);
});
const junctions = routes.filter((r) => r.junction).map((r) => ({ x: r.junction[0], y: r.junction[1] }));

// Exit answers stand right beside the corner they leave
const exitLabels = routes
  .filter((r) => r.e.from.type === DECISION && r.e.exit !== "")
  .map((r) => {
    const [x, y] = r.pts[0];
    const offset = { bottom: [9, 15, "left"], right: [9, -14, "left"], left: [-9, -14, "right"] }[r.e.where];
    return { x: x + offset[0], y: y + offset[1], name: String(r.e.exit), dataLabels: { align: offset[2] } };
  });

// Marker symbols: each shape fills its marker box in width, its height keeps the type's proportion
const symbols = Highcharts.SVGRenderer.prototype.symbols;
STEP_TYPES.forEach((type) => {
  const ratio = size[type].hh / size[type].hw;
  symbols[`flow-${type}`] = (x, y, w) => {
    const [cx, cy, hw, hh] = [x + w / 2, y + w / 2, w / 2, (w / 2) * ratio];
    if (SHAPES[type] === "diamond") return [["M", cx, cy - hh], ["L", cx + hw, cy], ["L", cx, cy + hh], ["L", cx - hw, cy], ["Z"]];
    if (SHAPES[type] === "rectangle") return [["M", cx - hw, cy - hh], ["L", cx + hw, cy - hh], ["L", cx + hw, cy + hh], ["L", cx - hw, cy + hh], ["Z"]];
    return [["M", cx - hw + hh, cy - hh], ["L", cx + hw - hh, cy - hh], ["A", hh, hh, 0, 0, 1, cx + hw - hh, cy + hh],
      ["L", cx - hw + hh, cy + hh], ["A", hh, hh, 0, 0, 1, cx - hw + hh, cy - hh], ["Z"]];
  };
});
const arrowPaths = {
  down: (cx, cy, r) => [["M", cx, cy], ["L", cx - r / 2, cy - r], ["L", cx + r / 2, cy - r], ["Z"]],
  up: (cx, cy, r) => [["M", cx, cy], ["L", cx - r / 2, cy + r], ["L", cx + r / 2, cy + r], ["Z"]],
  right: (cx, cy, r) => [["M", cx, cy], ["L", cx - r, cy - r / 2], ["L", cx - r, cy + r / 2], ["Z"]],
  left: (cx, cy, r) => [["M", cx, cy], ["L", cx + r, cy - r / 2], ["L", cx + r, cy + r / 2], ["Z"]],
};
Object.entries(arrowPaths).forEach(([dir, path]) => {
  symbols[`flow-arrow-${dir}`] = (x, y, w) => path(x + w / 2, y + w / 2, w / 2);
});

const typesUsed = [...new Set(stepList.map((s) => s.type))];
const shapeSeries = STEP_TYPES.filter((type) => typesUsed.includes(type)).map((type) => {
  const color = t.palette[STEP_TYPES.indexOf(type)];
  return {
    type: "scatter",
    name: type,
    zIndex: 2,
    marker: {
      symbol: `flow-${type}`,
      radius: size[type].hw,
      fillColor: Highcharts.color(color).setOpacity(0.2).get(),
      lineColor: color,
      lineWidth: 2.5,
      states: { hover: { enabled: false } },
    },
    dataLabels: {
      enabled: true,
      format: "{point.name}",
      align: "center",
      verticalAlign: "middle",
      y: 0,
      allowOverlap: true,
      crop: false,
      overflow: "allow",
      style: { color: t.ink, fontSize: `${FONT}px`, fontWeight: "500", textOutline: "none", textAlign: "center" },
    },
    data: stepList.filter((s) => s.type === type).map((s) => ({ x: s.cx, y: s.cy, name: s.lines.join("<br>") })),
  };
});

const title = "flowchart-basic · javascript · highcharts · anyplot.ai";
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    margin: [74, 10, 10, 10],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: title, style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  legend: { enabled: false },
  tooltip: { enabled: false },
  xAxis: { min: 0, max: W, visible: false, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: { min: 0, max: H, visible: false, reversed: true, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, cropThreshold: Infinity, states: { inactive: { opacity: 1 } } },
  },
  series: [
    { type: "line", name: "Arrows", data: lineData, color: t.inkSoft, lineWidth: 2, marker: { enabled: false }, zIndex: 1 },
    ...shapeSeries,
    ...Object.entries(heads).map(([dir, pts]) => ({
      type: "scatter",
      name: `Arrowheads ${dir}`,
      data: pts,
      zIndex: 3,
      marker: { symbol: `flow-arrow-${dir}`, radius: HEAD, fillColor: t.inkSoft, lineWidth: 0 },
    })),
    {
      type: "scatter",
      name: "Joins",
      data: junctions,
      zIndex: 3,
      marker: { symbol: "circle", radius: 5, fillColor: t.inkSoft, lineWidth: 0 },
    },
    {
      type: "scatter",
      name: "Exit answers",
      data: exitLabels,
      zIndex: 4,
      marker: { enabled: false },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        verticalAlign: "middle",
        y: 0,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        style: { color: t.ink, fontSize: "15px", fontWeight: "600", fontStyle: "italic", textOutline: "none" },
      },
    },
  ],
});
