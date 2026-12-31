// anyplot.ai
// gantt-dependencies: Gantt Chart with Dependencies
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31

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
const CATEGORY_PCT = 0.8;
const BAR_PCT = 0.7;

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Link routing: orthogonal finish-to-start links, one channel each --------
// A link leaves its predecessor's end, runs in the gap between two rows and
// crosses the rows in between only where no bar or group span stands, so no
// link cuts through a bar it does not belong to. Parallel lines keep SPACING
// pixels apart; only links that leave or reach the same task share a line.
const ARROW = 11; // arrowhead length, px
const LEAD = 18; // straight run before the arrowhead tip, px
const STUB = 10; // run beyond the predecessor's end, px
const CLEAR = 6; // distance kept between a vertical leg and a bar edge, px
const CLEAR_BEFORE = ARROW + 4; // distance kept before a bar start, so a leg never touches that bar's arrowhead, px
const SPACING = 8;// distance between parallel lines, px

const mergeRanges = (ranges) => {
  const merged = [];
  for (const [s, e] of [...ranges].sort((a, b) => a[0] - b[0])) {
    if (merged.length && s <= merged[merged.length - 1][1]) merged[merged.length - 1][1] = Math.max(merged[merged.length - 1][1], e);
    else merged.push([s, e]);
  }
  return merged;
};

// Drops repeated points and the middle point of three on one line.
const simplify = (points) => {
  const out = [];
  for (const p of points) {
    const prev = out[out.length - 1];
    if (prev && Math.abs(prev[0] - p[0]) < 0.01 && Math.abs(prev[1] - p[1]) < 0.01) continue;
    const before = out[out.length - 2];
    if (before && prev && ((before[0] === prev[0] && prev[0] === p[0]) || (before[1] === prev[1] && prev[1] === p[1]))) out.pop();
    out.push(p);
  }
  return out;
};

function routeLinks(scales) {
  const px = (day) => scales.x.getPixelForValue(day);
  const rowY = (i) => scales.y.getPixelForValue(i);
  const gapY = (g) => (rowY(g) + rowY(g + 1)) / 2;
  const pitch = Math.abs(rowY(1) - rowY(0));
  const gapHalf = pitch / 2 - (pitch * CATEGORY_PCT * BAR_PCT) / 2 - 3; // room for lanes either side of a gap's middle
  const spans = rows.map((row) => [px(row.start) - CLEAR_BEFORE, px(row.end) + CLEAR]);
  const lo = scales.x.left + CLEAR;
  const hi = scales.x.right - CLEAR;
  const grid = [];
  for (let x = Math.ceil(lo); x <= hi; x += 2) grid.push(x);

  const links = [];
  for (const succ of tasks) {
    for (const pred of succ.dependsOn) {
      const from = taskRowIndex.get(pred);
      const to = taskRowIndex.get(succ.task);
      if (from === to) continue;
      const dir = Math.sign(to - from);
      const fx = px(tasksByName.get(pred).end);
      const tx = px(succ.start);
      links.push({
        pred, succ: succ.task, from, to, fx, tx, fy: rowY(from), ty: rowY(to),
        x1: fx + STUB, x2: tx - LEAD,
        gA: Math.min(from, from + dir), gB: Math.min(to - dir, to),
        blocked: mergeRanges(spans.slice(Math.min(from, to) + 1, Math.max(from, to))),
        critical: criticalEdges.has(`${pred}=>${succ.task}`),
      });
    }
  }

  const isFree = (link, x) => !link.blocked.some(([s, e]) => x > s && x < e);
  const verticals = [];
  const addVertical = (link, x, ya, yb) => verticals.push({ x, y0: Math.min(ya, yb), y1: Math.max(ya, yb), pred: link.pred, succ: link.succ });
  const addFixed = (link) => {
    addVertical(link, link.x1, link.fy, gapY(link.gA));
    addVertical(link, link.x2, gapY(link.gB), link.ty);
  };
  // The x in [a, b] with the lowest cost that is free of bars and clear of other verticals;
  // a tier below the strict one is the fallback when the strict one is empty.
  const choose = (link, a, b, ya, yb, cost, strictOnly) => {
    const y0 = Math.min(ya, yb);
    const y1 = Math.max(ya, yb);
    const near = verticals.filter((v) => v.y1 + SPACING / 2 > y0 && v.y0 - SPACING / 2 < y1);
    const clear = (x) =>
      near.every((v) => {
        const d = Math.abs(v.x - x);
        return d >= SPACING || (d < 0.5 && (v.pred === link.pred || v.succ === link.succ));
      });
    const xs = [...grid, ...near.map((v) => v.x)].filter((x) => x >= a && x <= b).sort((p, q) => p - q);
    const tiers = strictOnly ? [(x) => isFree(link, x) && clear(x)] : [(x) => isFree(link, x) && clear(x), (x) => isFree(link, x), () => true];
    for (const ok of tiers) {
      let best = null;
      for (const x of xs) if (ok(x) && (best === null || cost(x) < cost(best))) best = x;
      if (best !== null) return best;
    }
    return null;
  };

  // A link whose rows in between leave room runs straight: one vertical leg.
  for (const link of links) {
    link.direct = link.fx + SPACING <= link.tx - LEAD && grid.some((x) => x >= link.fx + SPACING && x <= link.tx - LEAD && isFree(link, x));
    if (!link.direct) addFixed(link);
  }
  for (const link of [...links].sort((a, b) => Math.abs(b.to - b.from) - Math.abs(a.to - a.from))) {
    if (link.direct) {
      const a = link.fx + SPACING;
      const b = link.tx - LEAD;
      link.xc = choose(link, a, b, link.fy, link.ty, (x) => Math.abs(x - (a + b) / 2), true);
      if (link.xc !== null) {
        addVertical(link, link.xc, link.fy, link.ty);
        continue;
      }
      link.direct = false;
      addFixed(link);
    }
    if (link.gA === link.gB) continue;
    link.xc = choose(link, lo, hi, gapY(link.gA), gapY(link.gB), (x) => Math.abs(x - link.x1) + Math.abs(x - link.x2), false);
    addVertical(link, link.xc, gapY(link.gA), gapY(link.gB));
  }

  // Horizontal runs in a gap between two rows take lanes; only runs that leave
  // or reach the same task may share one.
  const runs = [];
  for (const link of links) {
    if (link.direct) continue;
    const run = (gap, xa, xb, tags) => {
      if (Math.abs(xa - xb) < 0.01) return null;
      const r = { gap, xa, xb, lo: Math.min(xa, xb), hi: Math.max(xa, xb), tags };
      runs.push(r);
      return r;
    };
    if (link.gA === link.gB) link.runA = run(link.gA, link.x1, link.x2, [`p:${link.pred}`, `s:${link.succ}`]);
    else {
      link.runA = run(link.gA, link.x1, link.xc, [`p:${link.pred}`]);
      link.runB = run(link.gB, link.xc, link.x2, [`s:${link.succ}`]);
    }
  }
  const laneCount = new Map();
  for (const gap of new Set(runs.map((r) => r.gap))) {
    const lanes = [];
    for (const r of runs.filter((q) => q.gap === gap).sort((p, q) => p.lo - q.lo)) {
      const conflicts = (o) => !o.tags.some((tag) => r.tags.includes(tag)) && o.hi + SPACING > r.lo && r.hi + SPACING > o.lo;
      let k = lanes.findIndex((lane) => !lane.some(conflicts));
      if (k < 0) k = lanes.push([]) - 1;
      lanes[k].push(r);
      r.lane = k;
    }
    laneCount.set(gap, lanes.length);
  }
  const laneY = (r, gap) => {
    if (!r) return gapY(gap);
    const n = laneCount.get(gap);
    const step = n > 1 ? Math.min(SPACING, (2 * gapHalf) / (n - 1)) : 0;
    return gapY(gap) + (r.lane - (n - 1) / 2) * step;
  };

  for (const link of links) {
    const end = [link.tx - ARROW, link.ty];
    if (link.direct) link.points = [[link.fx, link.fy], [link.xc, link.fy], [link.xc, link.ty], end];
    else {
      const yA = laneY(link.runA, link.gA);
      const yB = link.gA === link.gB ? yA : laneY(link.runB, link.gB);
      const xc = link.gA === link.gB ? link.x2 : link.xc;
      link.points = [[link.fx, link.fy], [link.x1, link.fy], [link.x1, yA], [xc, yA], [xc, yB], [link.x2, yB], [link.x2, link.ty], end];
    }
    link.points = simplify(link.points);
  }
  // The critical path is drawn last, on top of every other link.
  return [...links.filter((link) => !link.critical), ...links.filter((link) => link.critical)];
}

// --- Dependency-arrow plugin (finish-to-start connectors) --------------------
const dependencyArrows = {
  id: "dependencyArrows",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.lineJoin = "round";
    for (const link of routeLinks(scales)) {
      ctx.strokeStyle = link.critical ? t.ink : t.inkSoft;
      ctx.fillStyle = ctx.strokeStyle;
      ctx.lineWidth = link.critical ? 3 : 2;
      ctx.beginPath();
      link.points.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.stroke();

      // Arrowhead pointing into the successor bar's start edge.
      ctx.beginPath();
      ctx.moveTo(link.tx, link.ty);
      ctx.lineTo(link.tx - ARROW, link.ty - ARROW / 2);
      ctx.lineTo(link.tx - ARROW, link.ty + ARROW / 2);
      ctx.closePath();
      ctx.fill();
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
        barPercentage: BAR_PCT,
        categoryPercentage: CATEGORY_PCT,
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
