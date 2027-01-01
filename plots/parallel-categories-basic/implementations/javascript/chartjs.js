// anyplot.ai
// parallel-categories-basic: Basic Parallel Categories Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
// The first dimension colors the ribbons; dimensions run left to right.
const DIMENSIONS = ["Priority", "Department", "Outcome"]; // role: dimension_
const [PRIORITY, DEPARTMENT, OUTCOME] = DIMENSIONS;
const TICKETS = "Tickets"; // role: count

// Data: support-ticket routing, one object per distinct path with its ticket count.
// Categories and their order on each axis come from the order of appearance.
const data = [
  { [PRIORITY]: "High", [DEPARTMENT]: "Technical", [OUTCOME]: "Resolved", [TICKETS]: 8 },
  { [PRIORITY]: "High", [DEPARTMENT]: "Technical", [OUTCOME]: "Escalated", [TICKETS]: 22 },
  { [PRIORITY]: "High", [DEPARTMENT]: "Billing", [OUTCOME]: "Resolved", [TICKETS]: 5 },
  { [PRIORITY]: "High", [DEPARTMENT]: "Billing", [OUTCOME]: "Escalated", [TICKETS]: 10 },
  { [PRIORITY]: "Medium", [DEPARTMENT]: "Technical", [OUTCOME]: "Resolved", [TICKETS]: 26 },
  { [PRIORITY]: "Medium", [DEPARTMENT]: "Technical", [OUTCOME]: "Escalated", [TICKETS]: 9 },
  { [PRIORITY]: "Medium", [DEPARTMENT]: "Billing", [OUTCOME]: "Resolved", [TICKETS]: 21 },
  { [PRIORITY]: "Medium", [DEPARTMENT]: "Billing", [OUTCOME]: "Escalated", [TICKETS]: 5 },
  { [PRIORITY]: "Medium", [DEPARTMENT]: "Account", [OUTCOME]: "Resolved", [TICKETS]: 14 },
  { [PRIORITY]: "Low", [DEPARTMENT]: "Technical", [OUTCOME]: "Resolved", [TICKETS]: 30 },
  { [PRIORITY]: "Low", [DEPARTMENT]: "Billing", [OUTCOME]: "Resolved", [TICKETS]: 25 },
  { [PRIORITY]: "Low", [DEPARTMENT]: "Account", [OUTCOME]: "Resolved", [TICKETS]: 18 },
  { [PRIORITY]: "Low", [DEPARTMENT]: "Account", [OUTCOME]: "Escalated", [TICKETS]: 2 },
];

// Plot: reads only data and the constants above
const dims = DIMENSIONS;
const rows = data.filter((d) => dims.every((c) => d[c] != null) && d[TICKETS] > 0);
const cats = dims.map((c) => [...new Set(rows.map((d) => d[c]))]);
const sumTickets = (match) => rows.filter(match).reduce((s, d) => s + d[TICKETS], 0);
const priorityColor = (pr) => t.palette[cats[0].indexOf(pr)] ?? t.inkSoft;

function hexToRgba(hex, alpha) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
}

// Node blocks: each axis stacks its categories top-down, centred, with a gap.
const GAP = sumTickets(() => true) / 14;
const totals = dims.map((c, d) => cats[d].map((cat) => sumTickets((r) => r[c] === cat)));
const extents = totals.map((tt) => tt.reduce((s, v) => s + v, 0) + GAP * (tt.length - 1));
const maxExtent = Math.max(...extents);
const nodePos = totals.map((tt, d) => {
  let cursor = maxExtent - (maxExtent - extents[d]) / 2;
  return tt.map((h) => {
    const range = [cursor - h, cursor];
    cursor -= h + GAP;
    return range;
  });
});

// Flows between neighbouring axes, one per (first-axis category, source, target).
// The loop order (priority, source, target) makes each node's outgoing stack
// ordered by priority then target and its incoming stack by priority then
// source, so a priority's colour stays one contiguous block through every axis.
const flows = dims.slice(0, -1).map((c, d) => {
  const list = [];
  cats[0].forEach((pr) =>
    cats[d].forEach((a, ai) =>
      cats[d + 1].forEach((b, bi) => {
        const n = sumTickets((r) => r[dims[0]] === pr && r[c] === a && r[dims[d + 1]] === b);
        if (n > 0) list.push({ pr, a, b, ai, bi, n });
      }),
    ),
  );
  return list;
});
flows.forEach((list, d) => {
  cats[d].forEach((a, ai) => {
    let cursor = nodePos[d][ai][1];
    list.filter((f) => f.ai === ai).forEach((f) => {
      f.src = [cursor - f.n, cursor];
      cursor -= f.n;
    });
  });
  cats[d + 1].forEach((b, bi) => {
    let cursor = nodePos[d + 1][bi][1];
    list.filter((f) => f.bi === bi).forEach((f) => {
      f.dst = [cursor - f.n, cursor];
      cursor -= f.n;
    });
  });
});

// Ribbons: a smoothstep-eased band, drawn as a top-edge line and a bottom-edge
// line filled up to the top one ("fill: -1").
const STEPS = 14;
function curvePoints(x0, y0, x1, y1) {
  return Array.from({ length: STEPS + 1 }, (_, i) => {
    const u = i / STEPS;
    return { x: x0 + (x1 - x0) * u, y: y0 + (y1 - y0) * u * u * (3 - 2 * u) };
  });
}

const datasets = [];
flows.forEach((list, d) => {
  list.forEach((f) => {
    const edge = { borderWidth: 1, borderColor: hexToRgba(priorityColor(f.pr), 0.85), pointRadius: 0, tension: 0 };
    datasets.push({ ...edge, data: curvePoints(d, f.src[1], d + 1, f.dst[1]), fill: false });
    datasets.push({
      ...edge,
      data: curvePoints(d, f.src[0], d + 1, f.dst[0]),
      pointHitRadius: 10,
      fill: "-1",
      backgroundColor: hexToRgba(priorityColor(f.pr), 0.55),
      tipText: `${f.pr}: ${f.a} → ${f.b}, ${f.n} ${TICKETS}`,
      ribbon: { axis: d, src: f.src, dst: f.dst },
    });
  });
});

// Nodes: thick vertical strokes act as the category blocks.
dims.forEach((_, d) => {
  cats[d].forEach((cat, ci) => {
    const [y0, y1] = nodePos[d][ci];
    datasets.push({
      data: [
        { x: d, y: y0 },
        { x: d, y: y1 },
      ],
      borderColor: t.inkSoft,
      borderWidth: 30,
      borderCapStyle: "butt",
      pointRadius: 0,
      pointHitRadius: Math.max(15, (y1 - y0) / 2),
      fill: false,
      tension: 0,
      tipText: `${cat}: ${totals[d][ci]} ${TICKETS}`,
      node: { axis: d, range: [y0, y1] },
    });
  });
});

// Legend proxies: one swatch per category of the colouring axis.
cats[0].forEach((pr) => {
  datasets.push({ label: pr, data: [], backgroundColor: priorityColor(pr), borderColor: priorityColor(pr), isLegend: true });
});

// Category labels above each node.
const nodeLabelPlugin = {
  id: "nodeLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    dims.forEach((_, d) => {
      cats[d].forEach((cat, ci) => {
        ctx.fillText(cat, scales.x.getPixelForValue(d), scales.y.getPixelForValue(nodePos[d][ci][1]) - 10);
      });
    });
    ctx.restore();
  },
};

// Hover: a custom interaction mode hit-tests the pointer against the drawn
// shapes (nodes on top, then the ribbon drawn last), so the tooltip shows
// anywhere inside a ribbon and never over empty page.
Chart.Interaction.modes.shape = (chart, e) => {
  const { chartArea, scales } = chart;
  if (e.x < chartArea.left || e.x > chartArea.right || e.y < chartArea.top || e.y > chartArea.bottom) return [];
  const x = scales.x.getValueForPixel(e.x);
  const y = scales.y.getValueForPixel(e.y);
  const halfNode = 15 / (scales.x.getPixelForValue(1) - scales.x.getPixelForValue(0));
  const hit = (i) => [{ element: chart.getDatasetMeta(i).data[0], datasetIndex: i, index: 0 }];
  for (let i = chart.data.datasets.length - 1; i >= 0; i--) {
    const { node } = chart.data.datasets[i];
    if (node && Math.abs(x - node.axis) <= halfNode && y >= node.range[0] && y <= node.range[1]) return hit(i);
  }
  for (let i = chart.data.datasets.length - 1; i >= 0; i--) {
    const { ribbon } = chart.data.datasets[i];
    if (!ribbon || x < ribbon.axis || x > ribbon.axis + 1) continue;
    const u = x - ribbon.axis;
    const s = u * u * (3 - 2 * u);
    const lo = ribbon.src[0] + (ribbon.dst[0] - ribbon.src[0]) * s;
    const hi = ribbon.src[1] + (ribbon.dst[1] - ribbon.src[1]) * s;
    if (y >= lo && y <= hi) return hit(i);
  }
  return [];
};
Chart.Tooltip.positioners.cursor = (items, eventPosition) => eventPosition;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  plugins: [nodeLabelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 40, bottom: 10, left: 12, right: 12 } },
    plugins: {
      title: {
        display: true,
        text: "parallel-categories-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
      },
      legend: {
        position: "top",
        onClick: () => {},
        title: { display: true, text: dims[0], color: t.inkSoft, font: { size: 14 } },
        labels: {
          color: t.ink,
          font: { size: 14 },
          usePointStyle: true,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].isLegend === true,
        },
      },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        displayColors: false,
        position: "cursor",
        filter: (item) => Boolean(item.dataset.tipText),
        callbacks: { title: () => "", label: (item) => item.dataset.tipText },
      },
    },
    interaction: { mode: "shape", intersect: false },
    scales: {
      x: {
        type: "linear",
        min: -0.25,
        max: dims.length - 1 + 0.25,
        grid: { display: false },
        border: { display: false },
        afterBuildTicks: (axis) => {
          axis.ticks = dims.map((_, v) => ({ value: v }));
        },
        ticks: {
          color: t.ink,
          font: { size: 16, weight: "500" },
          callback: (v) => dims[v] ?? "",
        },
      },
      y: {
        display: false,
        min: -maxExtent * 0.05,
        max: maxExtent * 1.08,
      },
    },
  },
});
