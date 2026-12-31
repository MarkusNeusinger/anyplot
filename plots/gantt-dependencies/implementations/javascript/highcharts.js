// anyplot.ai
// gantt-dependencies: Gantt Chart with Dependencies
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
const MUTED = window.ANYPLOT_THEME === "light" ? "#6B6A63" : "#A8A79F";

// Columns: set these to your data's column names
const TASK = "Task";  // role: task
const START = "Start";  // role: start
const END = "End";  // role: end
const GROUP = "Phase";  // role: group
const DEPENDS_ON = "Depends on";  // role: depends_on

// Constants
const AXIS_PAD_DAYS = 3; // empty days left of the first start and right of the last end
const WEEK = 7;

// Data: a 4-phase software project, 12 tasks with finish-to-start deps
const data = [
  { [TASK]: "Gather Requirements", [START]: "2026-01-05", [END]: "2026-01-09", [GROUP]: "Requirements", [DEPENDS_ON]: null },
  { [TASK]: "Stakeholder Review", [START]: "2026-01-09", [END]: "2026-01-11", [GROUP]: "Requirements", [DEPENDS_ON]: "Gather Requirements" },
  { [TASK]: "Wireframes", [START]: "2026-01-11", [END]: "2026-01-15", [GROUP]: "Design", [DEPENDS_ON]: "Stakeholder Review" },
  { [TASK]: "Architecture Design", [START]: "2026-01-11", [END]: "2026-01-17", [GROUP]: "Design", [DEPENDS_ON]: "Stakeholder Review" },
  { [TASK]: "Design Review", [START]: "2026-01-17", [END]: "2026-01-19", [GROUP]: "Design", [DEPENDS_ON]: "Wireframes;Architecture Design" },
  { [TASK]: "Backend API", [START]: "2026-01-19", [END]: "2026-01-29", [GROUP]: "Development", [DEPENDS_ON]: "Design Review" },
  { [TASK]: "Frontend UI", [START]: "2026-01-19", [END]: "2026-01-27", [GROUP]: "Development", [DEPENDS_ON]: "Design Review" },
  { [TASK]: "Database Schema", [START]: "2026-01-19", [END]: "2026-01-23", [GROUP]: "Development", [DEPENDS_ON]: "Design Review" },
  { [TASK]: "Integration", [START]: "2026-01-29", [END]: "2026-02-02", [GROUP]: "Development", [DEPENDS_ON]: "Backend API;Frontend UI;Database Schema" },
  { [TASK]: "Unit Testing", [START]: "2026-02-02", [END]: "2026-02-06", [GROUP]: "Testing", [DEPENDS_ON]: "Integration" },
  { [TASK]: "Integration Testing", [START]: "2026-02-06", [END]: "2026-02-10", [GROUP]: "Testing", [DEPENDS_ON]: "Unit Testing" },
  { [TASK]: "UAT Sign-off", [START]: "2026-02-10", [END]: "2026-02-13", [GROUP]: "Testing", [DEPENDS_ON]: "Integration Testing" },
];

// Plot: reads only data and the constants above
const DAY = 86400000;
const PROJECT_START = Math.min(...data.map((d) => new Date(d[START]).getTime()));
const dayOf = (iso) => (new Date(iso).getTime() - PROJECT_START) / DAY;
const dateAt = (day) => PROJECT_START + day * DAY;

const TASKS = data.map((d) => ({
  task: d[TASK],
  group: d[GROUP],
  start: dayOf(d[START]),
  end: dayOf(d[END]),
  dependsOn: d[DEPENDS_ON] ? d[DEPENDS_ON].split(";") : [],
}));

const GROUP_ORDER = [...new Set(TASKS.map((task) => task.group))];
const GROUP_COLOR = Object.fromEntries(GROUP_ORDER.map((group, i) => [group, t.palette[i % t.palette.length]]));

// Display rows: an aggregate header per group followed by its own tasks, so
// groups always sit above their children (spec's hierarchy requirement).
const ROWS = [];
GROUP_ORDER.forEach((group) => {
  const groupTasks = TASKS.filter((task) => task.group === group);
  ROWS.push({
    type: "group",
    label: group,
    start: Math.min(...groupTasks.map((task) => task.start)),
    end: Math.max(...groupTasks.map((task) => task.end)),
  });
  groupTasks.forEach((task) => {
    ROWS.push({ type: "task", label: task.task, start: task.start, end: task.end, group });
  });
});

const categories = ROWS.map((row) => row.label);
const rowIndexByTask = Object.fromEntries(ROWS.map((row, i) => [row.label, i]).filter(([, i]) => ROWS[i].type === "task"));

// Dependency arrows connect a predecessor's end (right edge) to its
// successor's start (left edge) — finish-to-start, the only relation used.
const DEPENDENCIES = TASKS.flatMap((task) =>
  task.dependsOn.filter((name) => name in rowIndexByTask).map((name) => {
    const predecessor = TASKS.find((candidate) => candidate.task === name);
    return {
      fromRow: rowIndexByTask[name],
      toRow: rowIndexByTask[task.task],
      fromDay: predecessor.end,
      toDay: task.start,
    };
  })
);

// --- Stacked "floating bar" technique ---------------------------------------
// The core bundle has no xrange/gantt series, so every row is built as a
// stacked bar: an invisible "offset" series pushes the bar to its start day,
// and a visible duration series draws the actual span on top of it. Stacking
// in small day-offset integers (not raw epoch-ms timestamps) keeps every
// series in the stack the same order of magnitude — mixing a ~1.7e12 offset
// with a ~1e8 duration on the same stack corrupts Highcharts' internal
// stack geometry. The axis stays a plain linear day count; labels/tooltips
// convert back to real dates via dateAt() + Highcharts.dateFormat.
const offsetData = ROWS.map((row) => row.start);
const phaseTotalData = ROWS.map((row) =>
  row.type === "group" ? { y: row.end - row.start, start: dateAt(row.start), end: dateAt(row.end) } : null
);
const taskSeriesByGroup = GROUP_ORDER.map((group) => ({
  name: group,
  color: GROUP_COLOR[group],
  data: ROWS.map((row) =>
    row.type === "task" && row.group === group
      ? { y: row.end - row.start, start: dateAt(row.start), end: dateAt(row.end) }
      : null
  ),
}));

const lastEndDay = Math.max(...TASKS.map((task) => task.end));

// Reusable rightward arrowhead — every dependency flows left to right in time.
Highcharts.SVGRenderer.prototype.symbols.ganttArrow = (x, y, w, h) => [
  "M", x, y,
  "L", x + w, y + h / 2,
  "L", x, y + h,
  "Z",
];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    marginLeft: 210,
    style: { fontFamily: "inherit" },
    events: {
      // The core bundle has no annotations module either, so dependency
      // arrows are drawn as native SVG paths through chart.renderer — each
      // predecessor→successor pair converted from data to screen space via
      // toPixels() on every render pass, exactly like the quiver-basic
      // vector-field technique.
      render() {
        if (this.depGroup) this.depGroup.destroy();
        this.depGroup = this.renderer.g("dependencies").add();
        const rowAxis = this.xAxis[0];
        const timeAxis = this.yAxis[0];

        DEPENDENCIES.forEach(({ fromRow, toRow, fromDay, toDay }) => {
          const y1 = rowAxis.toPixels(fromRow, false);
          const y2 = rowAxis.toPixels(toRow, false);
          const x1 = timeAxis.toPixels(fromDay, false);
          const x2 = timeAxis.toPixels(toDay, false);
          // Roomy link: drop in the empty strip left of the successor's start.
          // Tight link: leave the predecessor, cross down through the gap
          // between rows, then approach the successor from its left.
          const lead = x2 - 10;
          const gapY = y2 - Math.abs(rowAxis.toPixels(1, false) - rowAxis.toPixels(0, false)) / 2;
          const route =
            x2 - x1 >= 20
              ? ["M", x1, y1, "L", lead, y1, "L", lead, y2, "L", x2 - 7, y2]
              : ["M", x1, y1, "L", x1 + 6, y1, "L", x1 + 6, gapY, "L", lead, gapY, "L", lead, y2, "L", x2 - 7, y2];

          this.renderer
            .path(route)
            .attr({ stroke: MUTED, "stroke-width": 1.5, fill: "none", opacity: 0.8, zIndex: 6 })
            .add(this.depGroup);
          this.renderer
            .symbol("ganttArrow", x2 - 8, y2 - 4, 8, 8)
            .attr({ fill: MUTED, opacity: 0.85, zIndex: 6 })
            .add(this.depGroup);
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "gantt-dependencies · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Arrows mark finish-to-start dependencies between tasks",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories,
    reversed: true,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: {
      useHTML: true,
      style: { fontSize: "14px" },
      formatter() {
        const row = ROWS[this.pos];
        return row.type === "group"
          ? `<span style="color:${t.ink};font-weight:700;font-size:15px">${row.label}</span>`
          : `<span style="display:inline-block;padding-left:18px;color:${t.inkSoft}">${row.label}</span>`;
      },
    },
  },
  yAxis: {
    min: -AXIS_PAD_DAYS,
    max: lastEndDay + AXIS_PAD_DAYS,
    startOnTick: false,
    endOnTick: false,
    // Highcharts defaults reversedStacks:true, which (combined with an
    // inverted "bar" chart) silently anchors every stacked series back to 0
    // instead of the previous series' cumulative — breaking the invisible
    // offset + visible duration floating-bar technique used here.
    reversedStacks: false,
    tickInterval: WEEK,
    title: { text: "Project Timeline", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return Highcharts.dateFormat("%b %e", dateAt(this.value));
      },
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    formatter() {
      const point = this.point;
      if (point.start === undefined) return false;
      const fmt = (ms) => Highcharts.dateFormat("%b %e, %Y", ms);
      return `<b>${ROWS[point.x].label}</b><br/>${fmt(point.start)} – ${fmt(point.end)}`;
    },
  },
  plotOptions: {
    series: { animation: false },
    bar: { stacking: "normal", pointPadding: 0.08, groupPadding: 0.12, borderWidth: 0 },
  },
  series: [
    {
      name: "offset",
      data: offsetData,
      color: "transparent",
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "Phase total",
      data: phaseTotalData,
      color: t.ink,
      opacity: 0.4,
    },
    ...taskSeriesByGroup,
  ],
});
