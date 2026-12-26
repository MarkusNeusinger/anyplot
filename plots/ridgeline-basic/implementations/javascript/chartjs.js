// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const BANDWIDTH = 1.8; // kernel width of the density estimate, in dB
const GRID_POINTS = 140; // resolution of the shared value grid
const TAIL_SHARE = 0.01; // a ridge is cut where its density falls below this share of its peak
const SPACING = 40; // vertical distance between two baselines
const OVERLAP = 2.7; // tallest ridge height in baseline spacings
const FLOOR_DB = 35; // street noise never drops below this level

// Columns: set these to your data's column names
const BLOCK = "Time of day (h)"; // role: group
const LEVEL = "Sound level (dB)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Invented one-minute averages of street noise at a crossing; each block has one or two bumps
  const blocks = [
    { name: "00 to 02", bumps: [[42, 1.6, 1]] },
    { name: "02 to 04", bumps: [[41.5, 1.5, 1]] },
    { name: "04 to 06", bumps: [[48, 2.2, 0.5], [59, 2.4, 0.5]] },
    { name: "06 to 08", bumps: [[60.5, 2.6, 0.5], [71.5, 2.6, 0.5]] },
    { name: "08 to 10", bumps: [[68, 3.2, 1]] },
    { name: "10 to 12", bumps: [[67.5, 3.0, 1]] },
    { name: "12 to 14", bumps: [[68.5, 2.8, 1]] },
    { name: "14 to 16", bumps: [[68, 3.0, 1]] },
    { name: "16 to 18", bumps: [[69, 3.2, 1]] },
    { name: "18 to 20", bumps: [[68, 3.0, 1]] },
    { name: "20 to 22", bumps: [[59.5, 2.5, 0.5], [70.5, 2.5, 0.5]] },
    { name: "22 to 24", bumps: [[47.5, 2.2, 0.5], [58.5, 2.4, 0.5]] },
  ];
  let seed = 42;
  const uniform = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const rows = [];
  for (const b of blocks) {
    const count = 100 + Math.floor(uniform() * 81);
    for (let k = 0; k < count; k++) {
      let pick = uniform();
      const [mean, std] = b.bumps.find(([, , share]) => (pick -= share) < 0) ?? b.bumps[b.bumps.length - 1];
      const u1 = Math.max(uniform(), 1e-9);
      const u2 = uniform();
      const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
      rows.push({ [BLOCK]: b.name, [LEVEL]: Math.max(FLOOR_DB, mean + z * std) });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rampAt = (stops, v) => {
  // a missing value draws nothing, never the low end
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const blocks = [...new Set(data.map((d) => d[BLOCK]))];
const samples = blocks.map((b) => data.filter((d) => d[BLOCK] === b && d[LEVEL] != null).map((d) => d[LEVEL]));
const medians = samples.map((s) => {
  const sorted = [...s].sort((a, b) => a - b);
  const mid = sorted.length >> 1;
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
});

// Kernel density estimate of every block on one shared grid
const allValues = samples.flat();
const xMin = Math.floor((Math.min(...allValues) - 2 * BANDWIDTH) / 5) * 5;
const xMax = Math.ceil((Math.max(...allValues) + 2 * BANDWIDTH) / 5) * 5;
const xGrid = Array.from({ length: GRID_POINTS }, (_, i) => xMin + (i * (xMax - xMin)) / (GRID_POINTS - 1));
const densities = samples.map((s) => {
  const norm = 1 / (Math.max(s.length, 1) * BANDWIDTH * Math.sqrt(2 * Math.PI));
  return xGrid.map((x) => s.reduce((sum, v) => sum + Math.exp(-0.5 * ((x - v) / BANDWIDTH) ** 2), 0) * norm);
});
const heightScale = (OVERLAP * SPACING) / Math.max(...densities.flat());

// Color: Imprint sequential marks ramp keyed to each block's median level
const quietest = Math.min(...medians);
const loudest = Math.max(...medians);
const colors = medians.map((m) => rampAt(t.seqMarks, (m - quietest) / (loudest - quietest || 1)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// The first block sits at the top, so its baseline is the highest one
const baselineOf = (i) => (blocks.length - 1 - i) * SPACING;

const datasets = blocks.map((block, i) => {
  const baseline = baselineOf(i);
  // Cut the flat tails, then close the ridge on its baseline at both ends so it tapers to it
  const threshold = Math.max(...densities[i]) * TAIL_SHARE;
  const lo = Math.max(0, densities[i].findIndex((v) => v >= threshold));
  const hi = Math.min(GRID_POINTS - 1, densities[i].findLastIndex((v) => v >= threshold));
  const body = xGrid.slice(lo, hi + 1).map((x, j) => ({ x, y: baseline + densities[i][lo + j] * heightScale }));
  const edge = (x) => ({ x, y: baseline });
  return {
    label: block,
    median: medians[i],
    data: [edge(xGrid[Math.max(0, lo - 1)]), ...body, edge(xGrid[Math.min(GRID_POINTS - 1, hi + 1)])],
    borderColor: t.pageBg,
    backgroundColor: colors[i],
    fill: { target: { value: baseline } },
    borderWidth: 2.5,
    pointRadius: 0,
    pointHitRadius: 12,
    cubicInterpolationMode: "monotone",
    // A lower order is drawn later, so the lower ridges sit in front of the ridge above them
    order: blocks.length - i,
  };
});

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "ridgeline-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (ctx) => `${ctx.dataset.label}, ${Math.round(ctx.dataset.median)} dB`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        title: { display: true, text: LEVEL, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        min: -SPACING / 2,
        max: Math.max(...densities.map((d, i) => baselineOf(i) + Math.max(...d) * heightScale)) + 0.3 * SPACING,
        afterBuildTicks: (scale) => {
          scale.ticks = blocks.map((_, i) => ({ value: baselineOf(i) }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => blocks[blocks.length - 1 - value / SPACING] ?? "",
        },
        title: { display: true, text: BLOCK, color: t.ink, font: { size: 16 } },
        grid: { display: false },
      },
    },
  },
});
