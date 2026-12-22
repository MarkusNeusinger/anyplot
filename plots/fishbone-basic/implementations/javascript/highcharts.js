// anyplot.ai
// fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the layout lives in a fixed 0–100 by -50–50 drawing space
const PROBLEM = "Checkout requests time out after release 4.2"; // the effect at the head
const SPINE_START = 3;
const HEAD_X = 77;
const FIRST_JOINT = 31; // where the bone pair nearest the tail meets the spine
const BONE_HEIGHT = 39;
const BONE_LEAN = 8; // horizontal run of each bone, leaning away from the head
const RIB_LENGTH = 4;
const STUB_DROP = 3.6; // vertical drop from a rib to each of its sub-causes

// Columns: set these to your data's column names
const CATEGORY = "Category"; // role: category
const CAUSE = "Cause"; // role: cause
const SUB_CAUSE = "Sub-cause"; // role: sub_cause

// Data: replace this block with your own records, one object per row
const data = [
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Undersized DB pool", [SUB_CAUSE]: "Default config kept" },
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Noisy neighbour VM", [SUB_CAUSE]: null },
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Load balancer timeout", [SUB_CAUSE]: null },
  { [CATEGORY]: "Application code", [CAUSE]: "N+1 query in cart", [SUB_CAUSE]: "ORM lazy loading" },
  { [CATEGORY]: "Application code", [CAUSE]: "Blocking payment call", [SUB_CAUSE]: null },
  { [CATEGORY]: "Application code", [CAUSE]: "Retry storm", [SUB_CAUSE]: "No backoff jitter" },
  { [CATEGORY]: "Application code", [CAUSE]: "Cache key collision", [SUB_CAUSE]: null },
  { [CATEGORY]: "Database", [CAUSE]: "Missing index on orders", [SUB_CAUSE]: "Migration skipped" },
  { [CATEGORY]: "Database", [CAUSE]: "Lock contention", [SUB_CAUSE]: null },
  { [CATEGORY]: "Process", [CAUSE]: "No load test gate", [SUB_CAUSE]: "Staging data too small" },
  { [CATEGORY]: "Process", [CAUSE]: "Friday evening deploy", [SUB_CAUSE]: null },
  { [CATEGORY]: "Process", [CAUSE]: "Rollback plan untested", [SUB_CAUSE]: null },
  { [CATEGORY]: "People", [CAUSE]: "On-call handover gap", [SUB_CAUSE]: null },
  { [CATEGORY]: "People", [CAUSE]: "Reviewer new to service", [SUB_CAUSE]: "No ownership docs" },
  { [CATEGORY]: "People", [CAUSE]: "Alert fatigue", [SUB_CAUSE]: null },
  { [CATEGORY]: "Monitoring", [CAUSE]: "p99 latency not alerted", [SUB_CAUSE]: null },
  { [CATEGORY]: "Monitoring", [CAUSE]: "Traces sampled at 1%", [SUB_CAUSE]: "Cost cap on tracing" },
  { [CATEGORY]: "Monitoring", [CAUSE]: "Dashboards lag 5 min", [SUB_CAUSE]: null },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CATEGORY] != null && d[CAUSE] != null);
const categories = [...new Set(rows.map((d) => d[CATEGORY]))];
const pairCount = Math.ceil(categories.length / 2);
const pairStep = pairCount > 1 ? (HEAD_X - 4 - FIRST_JOINT) / (pairCount - 1) : 0;

const lineSeries = [];
const labelPoints = [];
categories.forEach((category, i) => {
  const color = t.palette[i];
  const side = i % 2 === 0 ? 1 : -1; // alternate above and below the spine
  const jointX = pairCount > 1 ? FIRST_JOINT + pairStep * Math.floor(i / 2) : (FIRST_JOINT + HEAD_X - 4) / 2;
  const boneX = (f) => jointX - BONE_LEAN * f;
  const outerX = boneX(1);

  lineSeries.push({ data: [[jointX, 0], [outerX, side * BONE_HEIGHT]], color, lineWidth: 5 });
  labelPoints.push({
    x: outerX,
    y: side * (BONE_HEIGHT + 3.2),
    name: category,
    dataLabels: {
      align: "center",
      verticalAlign: "middle",
      shape: "rect",
      borderColor: color,
      borderWidth: 3,
      borderRadius: 4,
      padding: 7,
      style: { color: t.ink, fontSize: "18px", fontWeight: "700" },
    },
  });

  const causes = [...new Set(rows.filter((d) => d[CATEGORY] === category).map((d) => d[CAUSE]))];
  const ribs = [];
  causes.forEach((cause, k) => {
    const f = 0.24 + (0.7 * (causes.length - k - 0.5)) / causes.length; // outermost cause first
    const ribY = side * BONE_HEIGHT * f;
    const ribStart = boneX(f);
    const ribEnd = ribStart - RIB_LENGTH;
    ribs.push([ribStart, ribY], [ribEnd, ribY], null);
    labelPoints.push({
      x: ribEnd - 0.4,
      y: ribY,
      name: cause,
      dataLabels: { align: "right", verticalAlign: "middle", style: { color: t.ink, fontSize: "16px", fontWeight: "500" } },
    });

    const subs = rows.filter((d) => d[CATEGORY] === category && d[CAUSE] === cause && d[SUB_CAUSE] != null);
    const stubX = ribStart - RIB_LENGTH / 2;
    subs.forEach((d, m) => {
      const stubY = ribY - side * STUB_DROP * (m + 1); // toward the spine
      ribs.push([stubX, ribY], [stubX, stubY], [stubX - 1.2, stubY], null);
      labelPoints.push({
        x: stubX - 1.5,
        y: stubY,
        name: d[SUB_CAUSE],
        dataLabels: {
          align: "right",
          verticalAlign: "middle",
          style: { color: t.inkSoft, fontSize: "13px", fontStyle: "italic", fontWeight: "400" },
        },
      });
    });
  });
  lineSeries.push({ data: ribs, color, lineWidth: 2.5 });
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [24, 24, 24, 24],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "fishbone-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  legend: { enabled: false },
  xAxis: { visible: false, min: 0, max: 100, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: -50, max: 50, startOnTick: false, endOnTick: false },
  tooltip: {
    headerFormat: "",
    pointFormat: "{point.name}",
    backgroundColor: t.elevatedBg,
    style: { color: t.ink, fontSize: "14px" },
  },
  plotOptions: {
    series: { animation: false, states: { inactive: { enabled: false } } },
    line: {
      marker: { enabled: false },
      enableMouseTracking: false,
      cropThreshold: Infinity,
      linecap: "round",
    },
    scatter: {
      marker: { enabled: false },
      dataLabels: { enabled: true, allowOverlap: true, crop: false, overflow: "allow", format: "{point.name}", style: { textOutline: "none" } },
    },
  },
  series: [
    { type: "line", data: [[SPINE_START, 0], [HEAD_X, 0]], color: t.ink, lineWidth: 6 },
    ...lineSeries.map((s) => ({ type: "line", ...s })),
    { type: "scatter", data: labelPoints },
    {
      type: "scatter",
      enableMouseTracking: false,
      data: [{ x: HEAD_X, y: 0, name: PROBLEM }],
      dataLabels: {
        align: "left",
        verticalAlign: "middle",
        x: 0,
        shape: "rect",
        backgroundColor: t.elevatedBg,
        borderColor: t.ink,
        borderWidth: 3,
        borderRadius: 6,
        padding: 16,
        style: { color: t.ink, fontSize: "19px", fontWeight: "700", width: "300px", textOutline: "none" },
      },
    },
  ],
});
