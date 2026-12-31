// anyplot.ai
// gantt-dependencies: Gantt Chart with Dependencies
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 60, bottom: 80, left: 230 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const GROUP = "Phase";  // role: group
const TASK = "Task";  // role: task
const START = "Start";  // role: start
const END = "End";  // role: end
const DEPENDS_ON = "Depends on";  // role: depends_on

// Data: replace this block with your own records, one object per task. Dates are
// ISO strings; DEPENDS_ON holds predecessor task names separated by ";" (finish-to-start).
const data = [
  { [GROUP]: "Requirements", [TASK]: "Gather Requirements", [START]: "2026-01-05", [END]: "2026-01-10", [DEPENDS_ON]: null },
  { [GROUP]: "Requirements", [TASK]: "Stakeholder Review", [START]: "2026-01-10", [END]: "2026-01-13", [DEPENDS_ON]: "Gather Requirements" },
  { [GROUP]: "Design", [TASK]: "System Architecture", [START]: "2026-01-13", [END]: "2026-01-19", [DEPENDS_ON]: "Stakeholder Review" },
  { [GROUP]: "Design", [TASK]: "UI/UX Design", [START]: "2026-01-13", [END]: "2026-01-21", [DEPENDS_ON]: "Stakeholder Review" },
  { [GROUP]: "Design", [TASK]: "Database Schema", [START]: "2026-01-22", [END]: "2026-01-26", [DEPENDS_ON]: "System Architecture" },
  { [GROUP]: "Development", [TASK]: "Backend API", [START]: "2026-01-26", [END]: "2026-02-09", [DEPENDS_ON]: "Database Schema" },
  { [GROUP]: "Development", [TASK]: "Frontend Components", [START]: "2026-01-21", [END]: "2026-02-04", [DEPENDS_ON]: "UI/UX Design" },
  { [GROUP]: "Development", [TASK]: "Auth Module", [START]: "2026-01-26", [END]: "2026-02-03", [DEPENDS_ON]: "Database Schema" },
  { [GROUP]: "Development", [TASK]: "Integration", [START]: "2026-02-09", [END]: "2026-02-13", [DEPENDS_ON]: "Backend API;Frontend Components" },
  { [GROUP]: "Testing", [TASK]: "Unit Testing", [START]: "2026-02-06", [END]: "2026-02-14", [DEPENDS_ON]: "Auth Module" },
  { [GROUP]: "Testing", [TASK]: "Integration Testing", [START]: "2026-02-13", [END]: "2026-02-19", [DEPENDS_ON]: "Integration" },
  { [GROUP]: "Testing", [TASK]: "User Acceptance Testing", [START]: "2026-02-19", [END]: "2026-02-23", [DEPENDS_ON]: "Integration Testing" },
  { [GROUP]: "Deployment", [TASK]: "Staging Deployment", [START]: "2026-02-26", [END]: "2026-03-01", [DEPENDS_ON]: "User Acceptance Testing" },
  { [GROUP]: "Deployment", [TASK]: "Production Release", [START]: "2026-03-01", [END]: "2026-03-04", [DEPENDS_ON]: "Staging Deployment" },
];

// Plot: reads only data and the constants above
const toDate = (s) => new Date(s);

// Rows: a group header row, then its indented task rows, in order of appearance
const groupNames = Array.from(new Set(data.map((d) => d[GROUP])));
const rows = [];
groupNames.forEach((name, groupIndex) => {
  const tasks = data.filter((d) => d[GROUP] === name && d[START] != null && d[END] != null);
  rows.push({
    kind: "group",
    name,
    start: d3.min(tasks, (d) => toDate(d[START])),
    end: d3.max(tasks, (d) => toDate(d[END])),
    groupIndex,
  });
  tasks.forEach((d) => rows.push({
    kind: "task",
    task: d[TASK],
    start: toDate(d[START]),
    end: toDate(d[END]),
    dependsOn: d[DEPENDS_ON] ? d[DEPENDS_ON].split(";").map((n) => n.trim()) : [],
    groupIndex,
  }));
});

// --- Scales -------------------------------------------------------------------
const x = d3.scaleUtc()
  .domain([d3.min(rows, (d) => d.start), d3.max(rows, (d) => d.end)])
  .nice(d3.utcWeek)
  .range([0, iw]);

const rowHeight = ih / rows.length;
const y = (i) => i * rowHeight + rowHeight / 2;

// Pixel extent of every row's bar (group aggregate or task), keyed by row
// index — used below to route dependency arrows around bars they would
// otherwise cross.
const rowExtent = rows.map((row) => ({ xStart: x(row.start), xEnd: x(row.end) }));
const taskRowIndex = new Map();
rows.forEach((row, i) => {
  if (row.kind === "task") taskRowIndex.set(row.task, i);
});

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

svg.append("defs").append("marker")
  .attr("id", "arrowhead")
  .attr("viewBox", "0 0 10 10")
  .attr("refX", 9)
  .attr("refY", 5)
  .attr("markerWidth", 7)
  .attr("markerHeight", 7)
  .attr("orient", "auto-start-reverse")
  .append("path")
  .attr("d", "M0,0 L10,5 L0,10 Z")
  .attr("fill", t.inkSoft);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Axes -----------------------------------------------------------------
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcWeek.every(1)).tickFormat(d3.utcFormat("%b %d")));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("g")
  .attr("class", "grid")
  .selectAll("line")
  .data(x.ticks(d3.utcWeek.every(1)))
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`Date (${[...new Set(x.domain().map((v) => v.getUTCFullYear()))].join("–")})`);

// --- Row labels (group names bold, task names indented) -----------------------
g.selectAll(".row-label")
  .data(rows)
  .join("text")
  .attr("class", "row-label")
  .attr("x", (d) => (d.kind === "group" ? -30 : -14))
  .attr("y", (d, i) => y(i))
  .attr("dy", "0.32em")
  .attr("text-anchor", "end")
  .style("font-size", (d) => (d.kind === "group" ? "14px" : "13px"))
  .style("font-weight", (d) => (d.kind === "group" ? "600" : "400"))
  .attr("fill", (d) => (d.kind === "group" ? t.ink : t.inkSoft))
  .text((d) => d.name || d.task);

// --- Group aggregate span bars (thin bracket behind the group's tasks) --------
const groupRows = rows.map((d, i) => ({ ...d, rowIndex: i })).filter((d) => d.kind === "group");
g.selectAll(".group-span")
  .data(groupRows)
  .join("rect")
  .attr("class", "group-span")
  .attr("x", (d) => rowExtent[d.rowIndex].xStart)
  .attr("y", (d) => y(d.rowIndex) - rowHeight * 0.16)
  .attr("width", (d) => rowExtent[d.rowIndex].xEnd - rowExtent[d.rowIndex].xStart)
  .attr("height", rowHeight * 0.32)
  .attr("rx", 3)
  .attr("fill", (d) => t.palette[d.groupIndex % t.palette.length])
  .attr("fill-opacity", 0.35);

// --- Task bars ------------------------------------------------------------
const taskRows = rows.map((d, i) => ({ ...d, rowIndex: i })).filter((d) => d.kind === "task");
const barHeight = rowHeight * 0.6;
g.selectAll(".task-bar")
  .data(taskRows)
  .join("rect")
  .attr("class", "task-bar")
  .attr("x", (d) => rowExtent[d.rowIndex].xStart)
  .attr("y", (d) => y(d.rowIndex) - barHeight / 2)
  .attr("width", (d) => Math.max(rowExtent[d.rowIndex].xEnd - rowExtent[d.rowIndex].xStart, 2))
  .attr("height", barHeight)
  .attr("rx", 4)
  .attr("fill", (d) => t.palette[d.groupIndex % t.palette.length]);

// --- Dependency arrows: predecessor's right edge -> successor's left edge ----
const edges = [];
taskRows.forEach((row) => {
  (row.dependsOn || []).forEach((depName) => {
    const fromRow = taskRowIndex.get(depName);
    if (fromRow === undefined) return;
    edges.push({ pred: depName, succ: row.task, fromRow, toRow: row.rowIndex });
  });
});

// Routing keeps every link on its own track: vertical runs stay at least
// MIN_GAP apart (they coincide only where links leave or reach the same task),
// no run crosses a bar or the arrowhead zone of a row, and long runs travel in
// the free lanes between rows. Each link is placed once, so the cost grows
// with links x candidate columns, not with the number of rows squared.
const MIN_GAP = 8;
const APPROACH = 18;
const LANE_OFFSETS = [-4, 4, -12, 12, -20, 20];
const incoming = new Set(edges.map((e) => e.toRow));
const barHalf = rows.map((row) => rowHeight * (row.kind === "group" ? 0.16 : 0.3));
const rowBlock = rowExtent.map((e, i) => ({ lo: e.xStart - (incoming.has(i) ? APPROACH + 2 : 6), hi: e.xEnd + 6 }));
const verticals = [];
const lanes = [];

// Nearest whole pixel to target inside [lo, hi] that ok() accepts, or null
const nearestFree = (target, lo, hi, ok) => {
  for (let d = 0; target - d >= lo || target + d <= hi; d++) {
    if (target + d >= lo && target + d <= hi && ok(target + d)) return target + d;
    if (d > 0 && target - d >= lo && target - d <= hi && ok(target - d)) return target - d;
  }
  return null;
};
const clearOfBars = (x, a, b) => rowBlock.slice(Math.max(a, 0), b + 1).every((r) => x < r.lo || x > r.hi);
const clearOfLinks = (x, y0, y1, e) => verticals.every((v) =>
  Math.min(y1, v.y1) - Math.max(y0, v.y0) <= 1 || Math.abs(x - v.x) >= MIN_GAP ||
  (x === v.x && (v.pred === e.pred || v.succ === e.succ)));

for (const e of edges) {
  const dir = Math.sign(e.toRow - e.fromRow);
  const xe = rowExtent[e.fromRow].xEnd;
  const xs = rowExtent[e.toRow].xStart;
  const yp = y(e.fromRow);
  const ys = y(e.toRow);
  const first = Math.min(e.fromRow, e.toRow) + 1;
  const last = Math.max(e.fromRow, e.toRow) - 1;
  const reach = xs - APPROACH;
  const run = (x, y0, y1) => ({ x, y0: Math.min(y0, y1), y1: Math.max(y0, y1), pred: e.pred, succ: e.succ });

  // Direct route: one vertical run right of the predecessor, in a free column
  const c = nearestFree(xe + 8, xe + 6, reach, (x) => clearOfBars(x, first, last) && clearOfLinks(x, Math.min(yp, ys), Math.max(yp, ys), e));
  if (c !== null) {
    verticals.push(run(c, yp, ys));
    e.points = [[xe, yp], [c, yp], [c, ys], [xs - 1, ys]];
    continue;
  }

  // Lane route: step out, travel in the gap below (or above) the predecessor,
  // then run down in a free column left of the successor and enter its left edge.
  const gap = Math.min(e.fromRow, e.fromRow + dir);
  const gapTop = y(gap) + barHalf[gap];
  const gapBottom = y(gap + 1) - barHalf[gap + 1];
  const gapMid = (gapTop + gapBottom) / 2;
  const slots = LANE_OFFSETS.filter((o) => Math.abs(o) + 2 <= (gapBottom - gapTop) / 2);
  const vx = nearestFree(xe + 8, xe + 6, xe + 120, (x) => clearOfLinks(x, Math.min(yp, gapMid), Math.max(yp, gapMid), e)) ?? xe + 8;
  const cx = nearestFree(vx, 6, reach, (x) => clearOfBars(x, first, last) && clearOfLinks(x, Math.min(gapMid, ys), Math.max(gapMid, ys), e))
    ?? nearestFree(vx, 6, reach, (x) => clearOfBars(x, first, last)) ?? Math.max(6, reach);
  const lo = Math.min(vx, cx);
  const hi = Math.max(vx, cx);
  const free = (o) => lanes.every((l) => l.gap !== gap || l.off !== o || l.pred === e.pred || l.hi + MIN_GAP <= lo || hi + MIN_GAP <= l.lo);
  const off = slots.find(free) ?? slots[0] ?? 0;
  const laneY = gapMid + off;
  lanes.push({ gap, off, lo, hi, pred: e.pred });
  verticals.push(run(vx, yp, laneY), run(cx, laneY, ys));
  e.points = [[xe, yp], [vx, yp], [vx, laneY], [cx, laneY], [cx, ys], [xs - 1, ys]];
}

g.selectAll(".dependency-arrow")
  .data(edges)
  .join("path")
  .attr("class", "dependency-arrow")
  .attr("d", (d) => d3.line()(d.points))
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("marker-end", "url(#arrowhead)");

// --- Legend: group colors ------------------------------------------------
const legend = svg.append("g").attr("transform", `translate(${margin.left},${margin.top - 46})`);
let legendX = 0;
groupNames.forEach((name, i) => {
  const item = legend.append("g").attr("transform", `translate(${legendX},0)`);
  item.append("rect")
    .attr("width", 14)
    .attr("height", 14)
    .attr("rx", 3)
    .attr("fill", t.palette[i % t.palette.length]);
  const label = item.append("text")
    .attr("x", 20)
    .attr("y", 11)
    .style("font-size", "13px")
    .attr("fill", t.inkSoft)
    .text(name);
  legendX += 20 + label.node().getComputedTextLength() + 28;
});

// --- Title ------------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("gantt-dependencies · javascript · d3 · anyplot.ai");
