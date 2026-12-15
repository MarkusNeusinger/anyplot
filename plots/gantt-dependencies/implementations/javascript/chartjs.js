// anyplot.ai
// gantt-dependencies: Gantt Chart with Dependencies
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const START = "Start"; // role: start
const END = "End"; // role: end
const GROUP = "Group"; // role: group
const DEPENDS_ON = "Depends on"; // role: depends_on

// Data: software delivery plan, four phases. A dependent task starts at or
// after the latest end of its predecessors (finish-to-start, names joined by ";").
const task = (name, group, start, end, dependsOn) => ({
  [TASK]: name,
  [GROUP]: group,
  [START]: start,
  [END]: end,
  [DEPENDS_ON]: dependsOn,
});
const data = [
  task("Stakeholder Interviews", "Requirements", "2026-02-02", "2026-02-06", null),
  task("Gather Requirements", "Requirements", "2026-02-02", "2026-02-07", null),
  task("Requirements Sign-off", "Requirements", "2026-02-07", "2026-02-10", "Stakeholder Interviews;Gather Requirements"),
  task("System Architecture", "Design", "2026-02-10", "2026-02-16", "Requirements Sign-off"),
  task("UI/UX Design", "Design", "2026-02-10", "2026-02-18", "Requirements Sign-off"),
  task("Database Schema", "Design", "2026-02-16", "2026-02-20", "System Architecture"),
  task("API Development", "Development", "2026-02-20", "2026-03-03", "Database Schema"),
  task("Frontend Build", "Development", "2026-02-18", "2026-03-04", "UI/UX Design"),
  task("Data Pipeline", "Development", "2026-02-20", "2026-03-01", "Database Schema"),
  task("Auth Integration", "Development", "2026-03-03", "2026-03-07", "API Development"),
  task("Unit Testing", "Testing", "2026-03-01", "2026-03-06", "Data Pipeline"),
  task("Integration Testing", "Testing", "2026-03-07", "2026-03-12", "Auth Integration;Frontend Build"),
  task("User Acceptance Testing", "Testing", "2026-03-12", "2026-03-17", "Integration Testing;Unit Testing"),
];

// Plot: reads only data and the constants above
// Day offsets from the earliest start; every date is read and shown in UTC.
const dayMs = 86400000;
const origin = Math.min(...data.map((d) => Date.parse(d[START])));
const dayOf = (iso) => (Date.parse(iso) - origin) / dayMs;
const formatDay = (offset) =>
  new Date(origin + offset * dayMs).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

const GROUPS = [...new Set(data.map((d) => String(d[GROUP] ?? "")))];
const groupColor = Object.fromEntries(GROUPS.map((g, i) => [g, t.palette[i]]));
const tasks = data.map((d) => ({
  task: d[TASK],
  group: String(d[GROUP] ?? ""),
  start: dayOf(d[START]),
  end: dayOf(d[END]),
  dependsOn: d[DEPENDS_ON] == null ? [] : String(d[DEPENDS_ON]).split(";"),
}));
// A predecessor that is not a task of the table draws no link.
const knownNames = new Set(tasks.map((task) => task.task));
for (const task of tasks) task.dependsOn = task.dependsOn.filter((name) => knownNames.has(name));
const lastEnd = Math.max(...tasks.map((task) => task.end));
const axisMax = Math.ceil((lastEnd + 1) / 5) * 5;

// --- Rows: a header row per group (aggregate span) above its indented tasks -
const rows = [];
const taskRowIndex = new Map();
for (const group of GROUPS) {
  const members = tasks.filter((task) => task.group === group);
  const groupStart = Math.min(...members.map((task) => task.start));
  const groupEnd = Math.max(...members.map((task) => task.end));
  rows.push({ label: group.toUpperCase(), isHeader: true, color: groupColor[group], start: groupStart, end: groupEnd });
  for (const task of members) {
    taskRowIndex.set(task.task, rows.length);
    rows.push({ label: `  ${task.task}`, isHeader: false, color: groupColor[group], start: task.start, end: task.end });
  }
}

// --- Critical path: the chain of tasks binding the project finish date -----
// Walk back from the last-finishing task, at each step following whichever
// predecessor finishes latest (the one actually constraining the successor's
// start). Rendered with heavier emphasis so the driving chain stands out.
const tasksByName = new Map(tasks.map((task) => [task.task, task]));
const criticalEdges = new Set();
{
  let current = tasks.reduce((latest, task) => (task.end > latest.end ? task : latest), tasks[0]);
  while (current.dependsOn.length) {
    let predName = current.dependsOn[0];
    let pred = tasksByName.get(predName);
    for (const depName of current.dependsOn) {
      const dep = tasksByName.get(depName);
      if (dep.end > pred.end) {
        pred = dep;
        predName = depName;
      }
    }
    criticalEdges.add(`${predName}=>${current.task}`);
    current = pred;
  }
}

const labels = rows.map((row) => row.label);
const barData = rows.map((row) => [row.start, row.end]);
const barBackground = rows.map((row) => (row.isHeader ? "transparent" : row.color));
const barBorder = rows.map((row) => row.color);
const barBorderWidth = rows.map((row) => (row.isHeader ? 3 : 0));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Find a day offset in [loX, hiX] for the elbow's vertical segment that
// avoids passing through any of the given task bars (each a [start, end]
// range), preferring the value closest to the midpoint.
function freeElbowX(loX, hiX, blockingRanges) {
  const mid = (loX + hiX) / 2;
  const isBlocked = (x) => blockingRanges.some(([s, e]) => x > s && x < e);
  if (!isBlocked(mid)) return mid;
  const step = 0.1;
  for (let d = step; d <= (hiX - loX) / 2 + step; d += step) {
    const right = mid + d;
    if (right <= hiX && !isBlocked(right)) return right;
    const left = mid - d;
    if (left >= loX && !isBlocked(left)) return left;
  }
  return mid;
}

// --- Dependency-arrow plugin (finish-to-start connectors) --------------------
const dependencyArrows = {
  id: "dependencyArrows",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    const arrowSize = 11;
    for (const task of tasks) {
      if (!task.dependsOn.length) continue;
      const toRow = taskRowIndex.get(task.task);
      const toY = scales.y.getPixelForValue(toRow);
      const toX = scales.x.getPixelForValue(task.start);
      for (const depName of task.dependsOn) {
        const pred = tasks.find((candidate) => candidate.task === depName);
        if (!pred) continue;
        const fromRow = taskRowIndex.get(pred.task);
        const fromY = scales.y.getPixelForValue(fromRow);
        const fromX = scales.x.getPixelForValue(pred.end);

        // Route the elbow's vertical segment through a day offset not
        // covered by any task bar strictly between the two rows, so the
        // connector doesn't cut across unrelated tasks.
        const rowLo = Math.min(fromRow, toRow);
        const rowHi = Math.max(fromRow, toRow);
        const blockingRanges = rows
          .slice(rowLo + 1, rowHi)
          .filter((row) => !row.isHeader)
          .map((row) => [row.start, row.end]);
        const midDay = freeElbowX(pred.end, task.start, blockingRanges);
        const midX = scales.x.getPixelForValue(midDay);

        const isCritical = criticalEdges.has(`${depName}=>${task.task}`);
        ctx.strokeStyle = isCritical ? t.ink : t.inkSoft;
        ctx.fillStyle = isCritical ? t.ink : t.inkSoft;
        ctx.lineWidth = isCritical ? 3 : 2;

        ctx.beginPath();
        ctx.moveTo(fromX, fromY);
        ctx.lineTo(midX, fromY);
        ctx.lineTo(midX, toY);
        ctx.lineTo(toX - arrowSize, toY);
        ctx.stroke();

        // Arrowhead pointing into the successor bar's start edge.
        ctx.beginPath();
        ctx.moveTo(toX, toY);
        ctx.lineTo(toX - arrowSize, toY - arrowSize / 2);
        ctx.lineTo(toX - arrowSize, toY + arrowSize / 2);
        ctx.closePath();
        ctx.fill();
      }
    }
    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "Timeline",
        data: barData,
        backgroundColor: barBackground,
        borderColor: barBorder,
        borderWidth: barBorderWidth,
        borderSkipped: false,
        barPercentage: 0.7,
        categoryPercentage: 0.8,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 24 } },
    plugins: {
      title: {
        display: true,
        text: "Software Delivery Plan · gantt-dependencies · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 19 }, // 67/79 chars × 22px default title size, rounded
        padding: { bottom: 20 },
      },
      // Key for the two connector styles the dependencyArrows plugin draws.
      legend: {
        display: true,
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 15 },
          usePointStyle: true,
          pointStyle: "line",
          boxWidth: 44,
          generateLabels: () => [
            { text: "Critical path", strokeStyle: t.ink, fillStyle: t.ink, lineWidth: 3, pointStyle: "line", hidden: false, fontColor: t.ink },
            { text: "Dependency", strokeStyle: t.inkSoft, fillStyle: t.inkSoft, lineWidth: 2, pointStyle: "line", hidden: false, fontColor: t.ink },
          ],
        },
        onClick: () => {},
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        min: 0,
        max: axisMax,
        title: { display: true, text: `Project Timeline (${new Date(origin).getUTCFullYear()})`, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 15 }, stepSize: 5, callback: (value) => formatDay(value) },
        grid: { color: t.grid },
      },
      y: {
        reverse: false,
        ticks: {
          color: (ctx) => (rows[ctx.index] && rows[ctx.index].isHeader ? t.ink : t.inkSoft),
          font: (ctx) => (rows[ctx.index] && rows[ctx.index].isHeader ? { size: 16, weight: "bold" } : { size: 15 }),
        },
        grid: { display: false },
      },
    },
  },
  plugins: [dependencyArrows],
});
