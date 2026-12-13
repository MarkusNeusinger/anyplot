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
// The vertical trunk is routed around any bar (task or group-aggregate) that
// occupies a row strictly between predecessor and successor, so arrows skirt
// around unrelated bars instead of cutting through them.
const edges = [];
taskRows.forEach((row) => {
  (row.dependsOn || []).forEach((depName) => {
    const fromRow = taskRowIndex.get(depName);
    if (fromRow === undefined) return;
    edges.push({ id: `${depName}->${row.task}`, fromRow, toRow: row.rowIndex });
  });
});

// Vertical drop x: the first free column right of the predecessor's end that no
// task bar between the two rows covers; falls back to just past the widest one.
const dropX = (fromXEnd, toXStart, intervening) => {
  const PAD = 6;
  const covered = (c) => intervening.some((e) => c >= e.xStart - PAD && c <= e.xEnd + PAD);
  for (let c = fromXEnd + 8; c <= Math.max(fromXEnd + 8, toXStart - 10); c += 4) {
    if (!covered(c)) return c;
  }
  return d3.max(intervening, (e) => e.xEnd) + PAD + 4;
};

// Route: leave the predecessor's right edge, drop in a free column to the gap
// between rows just before the successor, run along that gap, and step into the
// successor's left edge with a right-pointing head.
g.selectAll(".dependency-arrow")
  .data(edges)
  .join("path")
  .attr("class", "dependency-arrow")
  .attr("d", (d) => {
    const lo = Math.min(d.fromRow, d.toRow);
    const hi = Math.max(d.fromRow, d.toRow);
    const intervening = rowExtent.slice(lo + 1, hi).filter((e, k) => rows[lo + 1 + k].kind === "task");
    const fromXEnd = rowExtent[d.fromRow].xEnd;
    const toXStart = rowExtent[d.toRow].xStart;
    const vx = intervening.length ? dropX(fromXEnd, toXStart, intervening) : fromXEnd + 8;
    const approachX = toXStart - 10;
    const fromY = y(d.fromRow);
    const toY = y(d.toRow);
    const laneY = toY + (toY > fromY ? -rowHeight / 2 : rowHeight / 2);
    if (vx <= approachX - 4 && intervening.length === 0 && Math.abs(d.toRow - d.fromRow) === 1) {
      return d3.line()([[fromXEnd, fromY], [vx, fromY], [vx, toY], [toXStart - 1, toY]]);
    }
    return d3.line()([
      [fromXEnd, fromY],
      [vx, fromY],
      [vx, laneY],
      [approachX, laneY],
      [approachX, toY],
      [toXStart - 1, toY],
    ]);
  })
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
