// anyplot.ai
// profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const SCALE_MIN = 1;
const SCALE_MAX = 7;
const NEUTRAL = 4;
const MARKER_SHAPES = ["circle", "rectRot", "triangle", "rect", "rectRounded", "star", "crossRot", "cross"];

// Columns: set these to your data's column names
const ITEM_ORDER = "Item order";  // role: item_order
const LEFT_POLE = "Low-end word (rating 1)";  // role: left_pole
const RIGHT_POLE = "High-end word (rating 7)";  // role: right_pole
const MODULE = "Course module";  // role: group
const MEAN_RATING = "Mean rating (1–7 scale)";  // role: mean_rating

// Data: replace this block with your own records, one object per row
const wordPairs = [
  ["boring", "fascinating"],
  ["difficult", "easy"],
  ["abstract", "concrete"],
  ["useless", "useful"],
  ["chaotic", "orderly"],
  ["old-fashioned", "modern"],
  ["counterintuitive", "intuitive"],
  ["solitary", "collaborative"],
  ["theoretical", "experimental"],
  ["unfamiliar", "familiar"],
];
const meanRatings = {
  "Classical Mechanics": [3.4, 4.6, 5.8, 6.0, 6.1, 2.3, 5.2, 3.6, 4.4, 6.2],
  "Quantum Mechanics": [5.9, 1.8, 1.9, 4.1, 3.2, 6.0, 1.7, 4.0, 2.6, 2.4],
  "Astrophysics": [6.5, 3.1, 3.9, 3.8, 4.4, 5.6, 3.6, 5.5, 5.0, 3.5],
};
const data = Object.entries(meanRatings).flatMap(([module, values]) =>
  wordPairs.map(([low, high], i) => ({
    [ITEM_ORDER]: i + 1,
    [LEFT_POLE]: low,
    [RIGHT_POLE]: high,
    [MODULE]: module,
    [MEAN_RATING]: values[i],
  })),
);

// Plot: reads only data and the constants above
const items = [...new Map(
  [...data].sort((a, b) => a[ITEM_ORDER] - b[ITEM_ORDER]).map((d) => [d[ITEM_ORDER], d]),
).values()];
const modules = [...new Set(data.map((d) => d[MODULE]))];

const datasets = modules.map((module, i) => ({
  label: module,
  data: items.map(
    (item) => data.find((d) => d[ITEM_ORDER] === item[ITEM_ORDER] && d[MODULE] === module)?.[MEAN_RATING] ?? null,
  ),
  borderColor: t.palette[i],
  backgroundColor: t.palette[i],
  borderWidth: 4,
  borderJoinStyle: "round",
  tension: 0,
  pointStyle: MARKER_SHAPES[i],
  pointRadius: 11,
  pointHoverRadius: 14,
  pointBorderColor: t.pageBg,
  pointBorderWidth: 2,
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Neutral reference line: ink at 40 % alpha, clearly fainter than the 4 px profiles
const NEUTRAL_LINE = window.ANYPLOT_THEME === "dark" ? "rgba(240,239,232,0.4)" : "rgba(26,26,23,0.4)";

const poleTicks = { color: t.ink, font: { size: 17 }, padding: 12 };
const poleTitle = (text) => ({ display: true, text, color: t.inkSoft, font: { size: 15 } });

new Chart(canvas, {
  type: "line",
  data: { labels: items.map((d) => d[LEFT_POLE]), datasets },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 24 } },
    plugins: {
      title: {
        display: true,
        text: "profile-semantic-differential · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: `How first-year students rate ${modules.length} course modules on ${items.length} opposite word pairs`,
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 10 },
      },
      tooltip: {
        callbacks: {
          title: (ctx) => {
            const item = items[ctx[0].dataIndex];
            return `${item[LEFT_POLE]} (1) ↔ ${item[RIGHT_POLE]} (7)`;
          },
          label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.x}`,
        },
      },
      legend: {
        position: "top",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyleWidth: 22, padding: 28 },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: SCALE_MIN,
        max: SCALE_MAX,
        afterBuildTicks: (axis) => {
          axis.ticks = Array.from({ length: SCALE_MAX - SCALE_MIN + 1 }, (_, k) => ({ value: SCALE_MIN + k }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 15 },
          callback: (v) => (v === NEUTRAL ? [String(v), "neutral"] : String(v)),
        },
        grid: {
          color: (ctx) => (ctx.tick?.value === NEUTRAL ? NEUTRAL_LINE : t.grid),
          lineWidth: (ctx) => (ctx.tick?.value === NEUTRAL ? 2 : 1),
        },
        border: { display: false },
        title: { display: true, text: MEAN_RATING, color: t.ink, font: { size: 16 }, padding: { top: 8 } },
      },
      y: {
        type: "category",
        position: "left",
        offset: true,
        ticks: poleTicks,
        grid: { color: t.grid },
        border: { display: false },
        title: poleTitle(LEFT_POLE),
      },
      y2: {
        type: "category",
        position: "right",
        offset: true,
        labels: items.map((d) => d[RIGHT_POLE]),
        ticks: poleTicks,
        grid: { display: false },
        border: { display: false },
        title: poleTitle(RIGHT_POLE),
      },
    },
  },
});
