// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const BANDWIDTH = 1.8; // kernel width of the density estimate, in value units
const GRID_POINTS = 120; // resolution of the shared value grid
const TAIL_SHARE = 0.05; // a ridge is cut where its density falls below this share of its peak
const SPACING = 40; // vertical distance between two baselines
const OVERLAP = 2.6; // tallest ridge height in baseline spacings (~60% overlap)

// Columns: set these to your data's column names
const MONTH = "Month"; // role: group
const TEMPERATURE = "Temperature (°C)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  const months = [
    { name: "Jan", mean: -3, std: 4.0 },
    { name: "Feb", mean: -1, std: 4.0 },
    { name: "Mar", mean: 6, std: 4.0 },
    { name: "Apr", mean: 12, std: 4.0 },
    { name: "May", mean: 18, std: 3.5 },
    { name: "Jun", mean: 24, std: 3.0 },
    { name: "Jul", mean: 27, std: 2.5 },
    { name: "Aug", mean: 26, std: 2.5 },
    { name: "Sep", mean: 21, std: 3.5 },
    { name: "Oct", mean: 14, std: 4.0 },
    { name: "Nov", mean: 6, std: 4.0 },
    { name: "Dec", mean: -1, std: 4.0 },
  ];
  let seed = 42;
  const uniform = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const rows = [];
  for (const m of months) {
    for (let k = 0; k < 150; k++) {
      const u1 = Math.max(uniform(), 1e-9);
      const u2 = uniform();
      const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
      rows.push({ [MONTH]: m.name, [TEMPERATURE]: m.mean + z * m.std });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};

const months = [...new Set(data.map((d) => d[MONTH]))];
const samples = months.map((m) => data.filter((d) => d[MONTH] === m && d[TEMPERATURE] != null).map((d) => d[TEMPERATURE]));
const means = samples.map((s) => s.reduce((a, b) => a + b, 0) / s.length);

// Kernel density estimate of every group on one shared grid
const allValues = samples.flat();
const xMin = Math.floor((Math.min(...allValues) - 2 * BANDWIDTH) / 5) * 5;
const xMax = Math.ceil((Math.max(...allValues) + 2 * BANDWIDTH) / 5) * 5;
const xGrid = Array.from({ length: GRID_POINTS }, (_, i) => xMin + (i * (xMax - xMin)) / (GRID_POINTS - 1));
const densities = samples.map((s) => {
  const norm = 1 / (s.length * BANDWIDTH * Math.sqrt(2 * Math.PI));
  return xGrid.map((x) => s.reduce((sum, v) => sum + Math.exp(-0.5 * ((x - v) / BANDWIDTH) ** 2), 0) * norm);
});
const heightScale = (OVERLAP * SPACING) / Math.max(...densities.flat());

// Color: Imprint diverging marks ramp keyed to each group's mean (hot = red, cold = blue)
const hottest = Math.max(...means);
const coldest = Math.min(...means);
const rgb = means.map((m) => rampAt(t.divMarks, hottest === coldest ? 0.5 : (hottest - m) / (hottest - coldest)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const datasets = months.map((month, i) => {
  const baseline = i * SPACING;
  // Cut the flat near-zero tails so a ridge does not run across the whole axis
  const threshold = Math.max(...densities[i]) * TAIL_SHARE;
  const lo = Math.max(0, densities[i].findIndex((v) => v >= threshold) - 1);
  const hi = Math.min(GRID_POINTS - 1, densities[i].findLastIndex((v) => v >= threshold) + 1);
  return {
    label: month,
    data: xGrid.slice(lo, hi + 1).map((x, j) => ({ x, y: baseline + densities[i][lo + j] * heightScale })),
    borderColor: `rgba(${rgb[i].join(",")},1)`,
    backgroundColor: `rgba(${rgb[i].join(",")},0.45)`,
    fill: { target: { value: baseline } },
    borderWidth: 2,
    pointRadius: 0,
    tension: 0.3,
    // Chart.js draws a higher order first, so each ridge sits in front of the one below it
    order: months.length - i,
  };
});

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "ridgeline-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        title: { display: true, text: TEMPERATURE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        min: -SPACING / 2,
        max: Math.max(...densities.map((d, i) => i * SPACING + Math.max(...d) * heightScale)) + 0.3 * SPACING,
        afterBuildTicks: (scale) => {
          scale.ticks = months.map((_, i) => ({ value: i * SPACING }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => months[value / SPACING] ?? "",
        },
        title: { display: true, text: MONTH, color: t.ink, font: { size: 16 } },
        grid: { display: false },
      },
    },
  },
});
