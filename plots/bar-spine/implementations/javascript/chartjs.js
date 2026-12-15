// anyplot.ai
// bar-spine: Spine Plot for Two-Variable Proportions
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-09-27

const t = window.ANYPLOT_TOKENS;

// Constants
const FULL = 100; // every bar is normalized to the whole, in percent
const LABEL_MIN_PX = 45; // a segment shorter than this holds no percentage label
const SEGMENT_LABEL_COLOR = "#FAF8F1"; // fixed light label, reads on the saturated fills in both themes
const GROUP_COLORS = { Retained: t.palette[0], Churned: t.palette[4] }; // semantic: brand green keeps, matte red is lost

// Columns: set these to your data's column names
const TIER = "Subscription tier"; // role: x_category
const STATUS = "Customer status"; // role: fill_category
const CUSTOMERS = "Customers"; // role: count

// Data: replace this block with your own records, one object per row
// Customer churn by subscription tier: bar WIDTH = tier size, segment HEIGHT =
// retained/churned split within the tier.
const data = [
  { [TIER]: "Free", [STATUS]: "Retained", [CUSTOMERS]: 360 },
  { [TIER]: "Free", [STATUS]: "Churned", [CUSTOMERS]: 240 },
  { [TIER]: "Basic", [STATUS]: "Retained", [CUSTOMERS]: 702 },
  { [TIER]: "Basic", [STATUS]: "Churned", [CUSTOMERS]: 198 },
  { [TIER]: "Pro", [STATUS]: "Retained", [CUSTOMERS]: 360 },
  { [TIER]: "Pro", [STATUS]: "Churned", [CUSTOMERS]: 40 },
  { [TIER]: "Enterprise", [STATUS]: "Retained", [CUSTOMERS]: 144 },
  { [TIER]: "Enterprise", [STATUS]: "Churned", [CUSTOMERS]: 6 },
];

// Plot: reads only data and the constants above
const tiers = [...new Set(data.map((d) => d[TIER]))];
const statuses = [...new Set(data.map((d) => d[STATUS]))];
const count = (tier, status) =>
  data.filter((d) => d[TIER] === tier && d[STATUS] === status).reduce((sum, d) => sum + d[CUSTOMERS], 0);
const tierTotals = tiers.map((tier) => statuses.reduce((sum, s) => sum + count(tier, s), 0));
const share = (i, k) => (count(tiers[i], statuses[k]) / tierTotals[i]) * FULL;

// Cumulative edges along x: bar width is proportional to tier size, bars are flush.
const grandTotal = tierTotals.reduce((sum, n) => sum + n, 0);
const edges = tierTotals.reduce((acc, n) => [...acc, acc[acc.length - 1] + n], [0]);
const centers = tiers.map((_, i) => (edges[i] + edges[i + 1]) / 2);

// Chart.js's bar controller gives every bar of a dataset one shared width, so
// each stacked level is a stepped area instead: its outline climbs to the
// level's cumulative share across a tier's span of x, and each area fills down
// to the level below.
const levelSteps = (k) =>
  tiers.flatMap((_, i) => {
    const top = statuses.slice(0, k + 1).reduce((sum, _s, j) => sum + share(i, j), 0);
    return [
      { x: edges[i], y: top },
      { x: edges[i + 1], y: top },
    ];
  });
const levels = statuses.map((status, k) => ({
  label: status,
  data: levelSteps(k),
  backgroundColor: GROUP_COLORS[status] ?? t.palette[k],
  borderColor: t.ink,
  borderWidth: 1.25,
  pointRadius: 0,
  fill: k === 0 ? "origin" : "-1",
  order: statuses.length - k,
}));
// Page-colored hairlines mark where adjacent bars meet.
const dividers = {
  label: "Tier boundary",
  data: edges.slice(1, -1).flatMap((x) => [
    { x, y: 0 },
    { x, y: FULL },
    { x, y: null },
  ]),
  borderColor: t.pageBg,
  borderWidth: 2.5,
  pointRadius: 0,
  fill: false,
  order: 0,
};

// Percentage labels centered in the segments tall enough to hold them.
const segmentLabels = {
  id: "segmentLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "600 17px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = SEGMENT_LABEL_COLOR;
    tiers.forEach((_, i) => {
      let base = 0;
      statuses.forEach((_s, k) => {
        const lo = scales.y.getPixelForValue(base);
        const hi = scales.y.getPixelForValue(base + share(i, k));
        if (lo - hi >= LABEL_MIN_PX) {
          ctx.fillText(`${Math.round(share(i, k))}%`, scales.x.getPixelForValue(centers[i]), (lo + hi) / 2);
        }
        base += share(i, k);
      });
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Customer Churn by Subscription Tier · bar-spine · javascript · chartjs · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / title.length));

new Chart(canvas, {
  type: "line",
  data: { datasets: [...levels, dividers] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    layout: { padding: { top: 8, right: 20, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleSize, weight: "500" },
        padding: { bottom: 18 },
      },
      legend: {
        position: "top",
        align: "center",
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 22,
          boxHeight: 16,
          filter: (item) => item.text !== dividers.label,
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
        },
      },
      tooltip: { enabled: false },
      filler: { propagate: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: grandTotal,
        afterBuildTicks: (axis) => {
          axis.ticks = centers.map((value) => ({ value }));
        },
        ticks: {
          autoSkip: false,
          color: t.inkSoft,
          font: { size: 15 },
          callback: (_value, index) => tiers[index],
        },
        grid: { display: false },
        title: { display: true, text: `${TIER} — bar width ∝ ${CUSTOMERS.toLowerCase()}`, color: t.ink, font: { size: 15 } },
      },
      y: {
        type: "linear",
        min: 0,
        max: FULL,
        ticks: { stepSize: 20, color: t.inkSoft, font: { size: 14 }, callback: (value) => `${value}%` },
        grid: { color: t.grid },
        title: { display: true, text: "Share of customers", color: t.ink, font: { size: 15 } },
      },
    },
  },
  plugins: [segmentLabels],
});
