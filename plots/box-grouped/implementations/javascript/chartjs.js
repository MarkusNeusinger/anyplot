// anyplot.ai
// box-grouped: Grouped Box Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// --- Deterministic PRNG (LCG + Box-Muller, no seeded Math.random in browser) ---
const lcgState = { s: 20260818 >>> 0 };
function rand() {
  lcgState.s = (lcgState.s * 1664525 + 1013904223) >>> 0;
  return lcgState.s / 4294967296;
}
function randNormal() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

function quantile(sorted, q) {
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  if (lo === hi) return sorted[lo];
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Columns: set these to your data's column names
const DEPARTMENT = "Department";  // role: category
const LEVEL = "Experience level";  // role: subcategory
const RATING = "Quarterly Performance Rating";  // role: value

// Data: replace this block with your own records, one object per observation
const data = [
  { dept: "Engineering", shift: 4 },
  { dept: "Sales", shift: 0 },
  { dept: "Marketing", shift: -2 },
  { dept: "Support", shift: -4 },
]
  .flatMap(({ dept, shift }) =>
    [
      { name: "Junior", baseRating: 58, sd: 10 },
      { name: "Mid-level", baseRating: 68, sd: 8 },
      { name: "Senior", baseRating: 77, sd: 6 },
    ].flatMap((level) =>
      Array.from({ length: 45 }, () => ({
        [DEPARTMENT]: dept,
        [LEVEL]: level.name,
        [RATING]: Math.round((level.baseRating + shift + randNormal() * level.sd) * 10) / 10,
      })),
    ),
  )
  // A handful of genuine outliers so "beyond whiskers" has something to show
  .concat(
    [
      ["Engineering", "Junior", 15.2],
      ["Engineering", "Junior", 12.8],
      ["Marketing", "Senior", 99.1],
      ["Support", "Mid-level", 28.4],
    ].map(([dept, level, value]) => ({ [DEPARTMENT]: dept, [LEVEL]: level, [RATING]: value })),
  );

// Plot: reads only data and the constants above
const departments = [...new Set(data.map((d) => d[DEPARTMENT]))];
const levels = [...new Set(data.map((d) => d[LEVEL]))];

// Box statistics per department x level: quartiles, 1.5*IQR whiskers, outliers
const stats = departments.map((dept) =>
  levels.map((level) => {
    const sorted = data
      .filter((d) => d[DEPARTMENT] === dept && d[LEVEL] === level && d[RATING] != null)
      .map((d) => d[RATING])
      .sort((a, b) => a - b);
    if (!sorted.length) return null;
    const q1 = quantile(sorted, 0.25);
    const q3 = quantile(sorted, 0.75);
    const inRange = sorted.filter((v) => v >= q1 - 1.5 * (q3 - q1) && v <= q3 + 1.5 * (q3 - q1));
    const whiskerLo = inRange.length ? inRange[0] : q1;
    const whiskerHi = inRange.length ? inRange[inRange.length - 1] : q3;
    const outliers = sorted.filter((v) => v < whiskerLo || v > whiskerHi);
    return { q1, median: quantile(sorted, 0.5), q3, whiskerLo, whiskerHi, outliers };
  }),
);

const allValues = stats.flatMap((row) =>
  row.flatMap((s) => (s ? [s.whiskerLo, s.whiskerHi, ...s.outliers] : [])),
);
const dataMin = Math.min(...allValues);
const dataMax = Math.max(...allValues);
const dataPad = (dataMax - dataMin) * 0.1;
const axisMin = Math.floor((dataMin - dataPad) / 5) * 5;
const axisMax = Math.ceil((dataMax + dataPad) / 5) * 5;

// Every glyph is a native Chart.js dataset on one numeric x axis: category i sits
// at x = i and its levels are spread symmetrically around it.
const SLOT = 0.27;  // x distance between neighbouring boxes of one cluster
const TICK = (axisMax - axisMin) * 0.0025;  // half-height of a median / cap line in value units
const slotX = (di, li) => di + (li - (levels.length - 1) / 2) * SLOT;
const cellsOf = (li, pick) =>
  departments.flatMap((_, di) => (stats[di][li] ? pick(stats[di][li], slotX(di, li)) : []));
const line = (x, v) => ({ x, y: [v - TICK, v + TICK] });

const datasets = levels.flatMap((level, li) => {
  const color = t.palette[li];
  // grouped: false — each glyph is placed at its own x, so bars must not dodge each other
  // `level` ties every glyph of a level to its one legend entry
  const base = { grouped: false, barPercentage: 1, categoryPercentage: 1, borderSkipped: false, level };
  return [
    // Median line, ink-colored so it stays visible on every fill
    { ...base, label: `${level} median`, order: 1, backgroundColor: t.ink, barThickness: 76,
      data: cellsOf(li, (s, x) => [line(x, s.median)]) },
    // Quartile box (Q1 to Q3) with a solid outline; the one legend entry per level
    { ...base, label: level, order: 2, legendEntry: true, backgroundColor: hexToRgba(color, 0.45),
      borderColor: color, borderWidth: 2.5, barThickness: 76,
      data: cellsOf(li, (s, x) => [{ x, y: [s.q1, s.q3] }]) },
    // Whisker stems from the box to the most extreme value inside 1.5*IQR
    { ...base, label: `${level} whiskers`, order: 3, backgroundColor: color, barThickness: 3,
      data: cellsOf(li, (s, x) => [{ x, y: [s.whiskerLo, s.q1] }, { x, y: [s.q3, s.whiskerHi] }]) },
    // Whisker caps
    { ...base, label: `${level} caps`, order: 3, backgroundColor: color, barThickness: 36,
      data: cellsOf(li, (s, x) => [line(x, s.whiskerLo), line(x, s.whiskerHi)]) },
    // Outliers beyond the whiskers, at their data values
    { type: "scatter", level, label: `${level} outliers`, order: 0, backgroundColor: color, borderColor: t.pageBg,
      borderWidth: 1.5, pointRadius: 5.5, pointHoverRadius: 5.5,
      data: cellsOf(li, (s, x) => s.outliers.map((v) => ({ x, y: v }))) },
  ];
});

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 20, bottom: 0, left: 0 } },
    plugins: {
      title: {
        display: true,
        text: "box-grouped · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        display: true,
        // A click hides or restores every glyph of that level: box, median, whiskers, caps, outliers
        onClick: (e, item, legend) => {
          const chart = legend.chart;
          const lvl = chart.data.datasets[item.datasetIndex].level;
          const show = !chart.isDatasetVisible(item.datasetIndex);
          chart.data.datasets.forEach((ds, i) => {
            if (ds.level === lvl) chart.setDatasetVisibility(i, show);
          });
          chart.update();
        },
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 24,
          boxHeight: 16,
          // One swatch per level: the quartile-box datasets only
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].legendEntry === true,
        },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => {
            const { y } = ctx.raw;
            const v = Array.isArray(y) ? `${y[0].toFixed(1)} to ${y[1].toFixed(1)}` : y.toFixed(1);
            return `${ctx.dataset.label}: ${v}`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        offset: false,
        min: -0.5,
        max: departments.length - 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = departments.map((_, i) => ({ value: i }));
        },
        ticks: { color: t.inkSoft, font: { size: 16 }, callback: (v) => departments[v] },
        grid: { display: false },
        title: { display: true, text: DEPARTMENT, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: axisMin,
        max: axisMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: RATING, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
