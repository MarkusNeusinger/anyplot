// anyplot.ai
// gantt-dependencies: Gantt Chart with Dependencies
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "task"; // role: task
const START = "start"; // role: start
const END = "end"; // role: end
const GROUP = "group"; // role: group
const DEPENDS_ON = "depends_on"; // role: depends_on

// Data: replace this block with your own records, one object per row
const data = [
  { [TASK]: "Gather Requirements", [START]: "2026-01-05", [END]: "2026-01-09", [GROUP]: "Requirements", [DEPENDS_ON]: null },
  { [TASK]: "Stakeholder Review", [START]: "2026-01-09", [END]: "2026-01-12", [GROUP]: "Requirements", [DEPENDS_ON]: "Gather Requirements" },
  { [TASK]: "UI/UX Design", [START]: "2026-01-12", [END]: "2026-01-21", [GROUP]: "Design", [DEPENDS_ON]: "Stakeholder Review" },
  { [TASK]: "System Architecture", [START]: "2026-01-12", [END]: "2026-01-19", [GROUP]: "Design", [DEPENDS_ON]: "Stakeholder Review" },
  { [TASK]: "Frontend Implementation", [START]: "2026-01-21", [END]: "2026-02-04", [GROUP]: "Development", [DEPENDS_ON]: "UI/UX Design" },
  { [TASK]: "Backend API", [START]: "2026-01-19", [END]: "2026-02-02", [GROUP]: "Development", [DEPENDS_ON]: "System Architecture" },
  { [TASK]: "Database Setup", [START]: "2026-01-19", [END]: "2026-01-26", [GROUP]: "Development", [DEPENDS_ON]: "System Architecture" },
  { [TASK]: "Integration Testing", [START]: "2026-02-04", [END]: "2026-02-09", [GROUP]: "Testing", [DEPENDS_ON]: "Backend API;Database Setup;Frontend Implementation" },
  { [TASK]: "QA Review", [START]: "2026-02-09", [END]: "2026-02-12", [GROUP]: "Testing", [DEPENDS_ON]: "Integration Testing" },
  { [TASK]: "Deployment", [START]: "2026-02-12", [END]: "2026-02-13", [GROUP]: "Testing", [DEPENDS_ON]: "QA Review" },
];

// Plot: reads only data and the constants above
const DAY_MS = 24 * 60 * 60 * 1000;
const toMs = (iso) => new Date(iso).getTime();

// Rows: a group header (aggregate span of its tasks) above each group's tasks.
const groups = [...new Set(data.map((d) => d[GROUP]))];
const rows = groups.flatMap((group) => {
  const members = data.filter((d) => d[GROUP] === group);
  const header = {
    name: group,
    group,
    isGroup: true,
    start: Math.min(...members.map((d) => toMs(d[START]))),
    end: Math.max(...members.map((d) => toMs(d[END]))),
  };
  const tasks = members.map((d) => ({
    name: d[TASK],
    group,
    isGroup: false,
    start: toMs(d[START]),
    end: toMs(d[END]),
    deps: d[DEPENDS_ON] == null ? [] : d[DEPENDS_ON].split(";"),
  }));
  return [header, ...tasks];
});

// A dependency on a task the table does not hold is dropped.
const knownTasks = new Set(rows.map((r) => r.name));
rows.forEach((r) => {
  if (!r.isGroup) r.deps = r.deps.filter((dep) => knownTasks.has(dep));
});

const rowIndex = new Map(rows.map((row, i) => [row.name, i]));
const groupColor = new Map(groups.map((g, i) => [g, t.palette[i % t.palette.length]]));

// Critical-path hue: the amber anchor on the dark page; a deeper amber on the
// light page, where #DDCC77 falls to about 1.5:1 (this one holds 4.6:1).
const criticalColor = window.ANYPLOT_THEME === "light" ? "#8C6D00" : t.amber;

// One bar per row — group headers render as thin outlined spans, tasks as solid bars.
const barData = rows.map((row, i) => {
  const color = groupColor.get(row.group);
  return {
    value: [i, row.start, row.end, row.isGroup ? 1 : 0],
    itemStyle: row.isGroup
      ? { color: echarts.color.modifyAlpha(color, 0.28), borderColor: color, borderWidth: 2 }
      : { color },
  };
});

// Critical path (CPM forward/backward pass): a dependency edge is on the
// critical path when both ends have zero slack against the fixed schedule
// and the edge itself is the tight one (no idle gap).
const taskRows = rows.filter((r) => !r.isGroup);
const successorsOf = new Map(taskRows.map((r) => [r.name, []]));
taskRows.forEach((r) => r.deps.forEach((dep) => successorsOf.get(dep).push(r.name)));
const taskByName = new Map(taskRows.map((r) => [r.name, r]));
const projectFinish = Math.max(...taskRows.map((r) => r.end));

const lateFinish = new Map();
[...taskRows]
  .sort((a, b) => b.end - a.end)
  .forEach((r) => {
    const succs = successorsOf.get(r.name);
    lateFinish.set(
      r.name,
      succs.length
        ? Math.min(...succs.map((s) => lateFinish.get(s) - (taskByName.get(s).end - taskByName.get(s).start)))
        : projectFinish
    );
  });
const isCritical = (name) => {
  const r = taskByName.get(name);
  return lateFinish.get(name) - (r.end - r.start) === r.start;
};

// Dependency edges: predecessor's end (finish) -> successor's start.
const depData = [];
taskRows.forEach((row) => {
  row.deps.forEach((predName) => {
    const pred = taskByName.get(predName);
    const critical = pred.end === row.start && isCritical(predName) && isCritical(row.name);
    depData.push({ value: [rowIndex.get(predName), pred.end, rowIndex.get(row.name), row.start, critical ? 1 : 0] });
  });
});
depData.sort((a, b) => a.value[4] - b.value[4]); // critical-path arrows paint last, on top

const GROUP_BAR = 0.32; // bar height as a share of the row
const TASK_BAR = 0.56;

function renderTask(params, api) {
  const idx = api.value(0);
  const isGroup = api.value(3) === 1;
  const start = api.coord([api.value(1), idx]);
  const end = api.coord([api.value(2), idx]);
  const rowHeight = api.size([0, 1])[1];
  const barHeight = rowHeight * (isGroup ? GROUP_BAR : TASK_BAR);
  const shape = echarts.graphic.clipRectByRect(
    { x: start[0], y: start[1] - barHeight / 2, width: Math.max(end[0] - start[0], 2), height: barHeight },
    { x: params.coordSys.x, y: params.coordSys.y, width: params.coordSys.width, height: params.coordSys.height }
  );
  if (shape) shape.r = isGroup ? 2 : 4;
  return shape && { type: "rect", shape, style: api.style() };
}

// Elbow connector with an arrowhead landing on the successor's left edge. Of
// several candidate routes (a plain elbow, or a detour through the gap between
// rows) the one that crosses the fewest bars wins, so a line avoids task bars
// and, where possible, group headers too. Critical-path edges render bolder in
// accent amber so the scheduling bottleneck reads at a glance.
function renderDependency(params, api) {
  const p1 = api.coord([api.value(1), api.value(0)]);
  const p2 = api.coord([api.value(3), api.value(2)]);
  const critical = api.value(4) === 1;
  const stroke = critical ? criticalColor : t.inkSoft;
  const lineWidth = critical ? 3 : 2;
  const arrow = critical ? 11 : 9;
  const rowHeight = api.size([0, 1])[1];

  // Pixel boxes of every bar except the two this edge joins, weighted by how
  // bad it is to cross them (task bar 10, group header 1).
  const boxes = rows
    .map((row, i) => {
      const a = api.coord([row.start, i]);
      const b = api.coord([row.end, i]);
      const h = rowHeight * (row.isGroup ? GROUP_BAR : TASK_BAR);
      return { i, x0: a[0], x1: b[0], y0: a[1] - h / 2, y1: a[1] + h / 2, weight: row.isGroup ? 1 : 10 };
    })
    .filter((b) => b.i !== api.value(0) && b.i !== api.value(2));
  const crossings = (pts) => {
    let cost = 0;
    for (let k = 1; k < pts.length; k++) {
      const [xa, ya] = pts[k - 1];
      const [xb, yb] = pts[k];
      boxes.forEach((b) => {
        const hit = Math.max(xa, xb) > b.x0 - 3 && Math.min(xa, xb) < b.x1 + 3 && Math.max(ya, yb) > b.y0 - 3 && Math.min(ya, yb) < b.y1 + 3;
        if (hit) cost += b.weight;
      });
    }
    return cost;
  };

  const xEnd = p2[0] - arrow;
  const xOut = p1[0] + 8;
  const xIn = xEnd - 8;
  const dir = p2[1] >= p1[1] ? 1 : -1;
  const yBelowPred = p1[1] + (dir * rowHeight) / 2;
  const yAbovePred = p2[1] - (dir * rowHeight) / 2;
  const routes = [];
  if (xOut + 8 <= xIn) routes.push([[p1[0], p1[1]], [xOut, p1[1]], [xOut, p2[1]], [xEnd, p2[1]]]);
  if (xOut + 8 <= xIn) routes.push([[p1[0], p1[1]], [xIn, p1[1]], [xIn, p2[1]], [xEnd, p2[1]]]);
  [yBelowPred, yAbovePred].forEach((yGap) =>
    routes.push([[p1[0], p1[1]], [xOut, p1[1]], [xOut, yGap], [xIn, yGap], [xIn, p2[1]], [xEnd, p2[1]]])
  );
  const points = routes.reduce((best, r) => (crossings(r) < crossings(best) ? r : best), routes[0]);

  return {
    type: "group",
    children: [
      { type: "polyline", shape: { points }, style: { stroke, lineWidth, fill: "none" } },
      {
        type: "polygon",
        shape: { points: [[p2[0], p2[1]], [xEnd, p2[1] - arrow / 2], [xEnd, p2[1] + arrow / 2]] },
        style: { fill: stroke },
      },
    ],
  };
}

function formatDate(ts) {
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const dt = new Date(ts);
  return `${months[dt.getUTCMonth()]} ${dt.getUTCDate()}`;
}

const formatRowLabel = (name, index) => (rows[index].isGroup ? `{group|${name}}` : `{task|${name}}`);

const title = "Software Release Plan · gantt-dependencies · javascript · echarts · anyplot.ai";
const titleFontSize = title.length > 67 ? Math.round(24 * (67 / title.length)) : 24;

const pad = 2 * DAY_MS; // 2-day breathing room on each side

// Key for the two connector styles, centred under the subtitle.
const keyItem = (x, color, width, label) => [
  { type: "line", shape: { x1: x, y1: 8, x2: x + 44, y2: 8 }, style: { stroke: color, lineWidth: width } },
  { type: "polygon", shape: { points: [[x + 52, 8], [x + 41, 2], [x + 41, 14]] }, style: { fill: color } },
  { type: "text", x: x + 64, y: 8, style: { text: label, fill: t.inkSoft, fontSize: 14, textVerticalAlign: "middle", textBaseline: "middle" } },
];

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    subtext: "Finish-to-start dependencies; group bars span the earliest start to the latest end of their tasks",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  graphic: [
    {
      type: "group",
      left: "center",
      top: 86,
      children: [
        ...keyItem(0, criticalColor, 3, "Critical path (zero slack)"),
        ...keyItem(290, t.inkSoft, 2, "Other dependency (has slack)"),
      ],
    },
  ],
  grid: { left: 300, right: 70, top: 130, bottom: 76 },
  xAxis: {
    // A plain value axis (timestamps in ms) rather than type "time": a value
    // axis honors a fixed "interval" exactly, so the 4-day cadence cannot put
    // two tick labels a day apart.
    type: "value",
    min: Math.min(...rows.map((r) => r.start)) - pad,
    max: Math.max(...rows.map((r) => r.end)) + pad,
    interval: 4 * DAY_MS,
    name: "Timeline",
    nameLocation: "middle",
    nameGap: 34,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: formatDate },
    axisLine: { lineStyle: { color: t.grid, width: 1 } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    inverse: true,
    data: rows.map((r) => r.name),
    axisLabel: {
      fontSize: 15,
      formatter: formatRowLabel,
      rich: {
        group: { color: t.ink, fontWeight: 700, fontSize: 16 },
        task: { color: t.inkSoft, fontSize: 14, padding: [0, 0, 0, 22] },
      },
    },
    axisLine: { lineStyle: { color: t.grid, width: 1 } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    { type: "custom", name: "Tasks", renderItem: renderTask, encode: { x: [1, 2], y: 0 }, data: barData, z: 2 },
    { type: "custom", name: "Dependencies", renderItem: renderDependency, data: depData, silent: true, z: 3 },
  ],
});
chart.on("finished", () => {
  window.__anyplotReady = true;
});
