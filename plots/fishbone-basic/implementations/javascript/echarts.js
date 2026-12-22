// anyplot.ai
// fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const PROBLEM = "Checkout outage after release 4.2";

// Columns: set these to your data's column names
const CATEGORY = "Category"; // role: category
const CAUSE = "Cause"; // role: cause
const SUB_CAUSE = "Sub-cause"; // role: sub_cause

// Data: replace this block with your own records, one object per row
const data = [
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Node pool at capacity", [SUB_CAUSE]: "autoscaler limit too low" },
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Load balancer timeout", [SUB_CAUSE]: null },
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Stale DNS cache", [SUB_CAUSE]: null },
  { [CATEGORY]: "Code", [CAUSE]: "N+1 query in cart", [SUB_CAUSE]: "ORM lazy loading" },
  { [CATEGORY]: "Code", [CAUSE]: "Retry storm", [SUB_CAUSE]: "no backoff jitter" },
  { [CATEGORY]: "Code", [CAUSE]: "Unhandled null price", [SUB_CAUSE]: null },
  { [CATEGORY]: "Code", [CAUSE]: "Memory leak in worker", [SUB_CAUSE]: null },
  { [CATEGORY]: "Database", [CAUSE]: "Connection pool full", [SUB_CAUSE]: "pool size unchanged" },
  { [CATEGORY]: "Database", [CAUSE]: "Missing index", [SUB_CAUSE]: null },
  { [CATEGORY]: "Monitoring", [CAUSE]: "Alert threshold too high", [SUB_CAUSE]: null },
  { [CATEGORY]: "Monitoring", [CAUSE]: "No synthetic checks", [SUB_CAUSE]: "checkout flow uncovered" },
  { [CATEGORY]: "Monitoring", [CAUSE]: "Dashboards lag 5 min", [SUB_CAUSE]: null },
  { [CATEGORY]: "Process", [CAUSE]: "Friday deployment", [SUB_CAUSE]: null },
  { [CATEGORY]: "Process", [CAUSE]: "Canary stage skipped", [SUB_CAUSE]: "release pressure" },
  { [CATEGORY]: "Process", [CAUSE]: "Load test outdated", [SUB_CAUSE]: null },
  { [CATEGORY]: "People", [CAUSE]: "On-call handover gap", [SUB_CAUSE]: null },
  { [CATEGORY]: "People", [CAUSE]: "Runbook unknown", [SUB_CAUSE]: "new team members" },
];

// Plot: reads only data and the constants above
// Layout in CSS px of the plot area, so the value axes map one unit to one pixel
const grid = { left: 20, right: 20, top: 76, bottom: 24 };
const plotW = window.ANYPLOT_SIZE.width - grid.left - grid.right;
const plotH = window.ANYPLOT_SIZE.height - grid.top - grid.bottom;
const halfH = plotH / 2;
const headW = 240;
const spineStart = 20;
const spineEnd = plotW - headW - 16;
const boneH = halfH - 78;
const boneLean = boneH * 0.45;
const ribLen = 70;

const rows = data.filter((d) => d[CATEGORY] != null && d[CAUSE] != null);
const categories = [...new Set(rows.map((d) => d[CATEGORY]))];
const pairs = Math.ceil(categories.length / 2);
const firstJoint = 380;
const lastJoint = spineEnd - 80;
const jointStep = pairs > 1 ? (lastJoint - firstJoint) / (pairs - 1) : 0;

const segments = [{ coords: [[spineStart, 0], [spineEnd, 0]], lineStyle: { color: t.ink, width: 6 } }];
const labels = [];

categories.forEach((category, i) => {
  const color = t.palette[i];
  const side = i % 2 === 0 ? 1 : -1;
  const jointX = pairs > 1 ? firstJoint + Math.floor(i / 2) * jointStep : (firstJoint + lastJoint) / 2;
  const outerX = jointX - boneLean;
  const outerY = side * boneH;
  segments.push({ coords: [[jointX, 0], [outerX, outerY]], lineStyle: { color, width: 5 } });
  labels.push({
    value: [outerX, outerY],
    label: {
      formatter: category,
      position: side > 0 ? "top" : "bottom",
      distance: 10,
      color: t.ink,
      fontSize: 18,
      fontWeight: "bold",
    },
  });

  const causeRows = rows.filter((d) => d[CATEGORY] === category);
  const causes = [...new Set(causeRows.map((d) => d[CAUSE]))];
  causes.forEach((cause, j) => {
    const f = causes.length > 1 ? 0.22 + (0.66 * j) / (causes.length - 1) : 0.55;
    const boneX = jointX - boneLean * f;
    const ribY = side * boneH * f;
    const ribEndX = boneX - ribLen;
    segments.push({ coords: [[boneX, ribY], [ribEndX, ribY]], lineStyle: { color, width: 3 } });
    labels.push({
      value: [ribEndX, ribY],
      label: { formatter: cause, position: "left", distance: 8, color: t.ink, fontSize: 15 },
    });

    const subs = [...new Set(causeRows.filter((d) => d[CAUSE] === cause && d[SUB_CAUSE] != null).map((d) => d[SUB_CAUSE]))];
    subs.forEach((sub, s) => {
      const twigX = boneX - ribLen * (0.55 - (0.3 * s) / subs.length);
      const twigEndX = twigX - 14;
      const twigEndY = ribY - side * (30 + 4 * s);
      segments.push({ coords: [[twigX, ribY], [twigEndX, twigEndY]], lineStyle: { color, width: 2 } });
      labels.push({
        value: [twigEndX, twigEndY],
        label: { formatter: sub, position: "left", distance: 6, color: t.inkSoft, fontSize: 14, fontStyle: "italic" },
      });
    });
  });
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "fishbone-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
  },
  grid,
  xAxis: { type: "value", min: 0, max: plotW, show: false },
  yAxis: { type: "value", min: -halfH, max: halfH, show: false },
  series: [
    {
      type: "lines",
      coordinateSystem: "cartesian2d",
      silent: true,
      lineStyle: { opacity: 1, cap: "round" },
      data: segments,
    },
    {
      type: "scatter",
      symbolSize: 0,
      silent: true,
      label: { show: true },
      data: labels,
    },
    {
      type: "scatter",
      symbolSize: 0,
      silent: true,
      data: [
        {
          value: [spineEnd, 0],
          label: {
            show: true,
            formatter: PROBLEM,
            position: "right",
            distance: 0,
            width: headW - 40,
            overflow: "break",
            lineHeight: 28,
            color: t.ink,
            fontSize: 20,
            fontWeight: "bold",
            backgroundColor: t.elevatedBg,
            borderColor: t.ink,
            borderWidth: 3,
            borderRadius: 6,
            padding: [18, 18],
          },
        },
      ],
    },
  ],
});
