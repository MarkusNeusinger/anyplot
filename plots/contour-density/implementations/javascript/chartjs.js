// anyplot.ai
// contour-density: Density Contour Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-04

const t = window.ANYPLOT_TOKENS;

// Seeded generator for the sample data (browser has no seeded RNG)
let seed = 42;
const lcg = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const gaussian = () => {
  const u1 = Math.max(lcg(), 1e-9);
  const u2 = lcg();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};

// Columns: set these to your data's column names
const TEMPERATURE = "Reactor Temperature (°C)"; // role: x
const PRESSURE = "Reactor Pressure (bar)"; // role: y
const MODE = "Operating mode"; // optional label column: one named cluster per value

// Data: reactor temperature vs. pressure readings, two operating modes
const stable = Array.from({ length: 650 }, () => ({
  [TEMPERATURE]: 72 + gaussian() * 3.2,
  [PRESSURE]: 4.2 + gaussian() * 0.55,
  [MODE]: "Stable operation",
}));
const highLoad = Array.from({ length: 450 }, () => ({
  [TEMPERATURE]: 85 + gaussian() * 3.8,
  [PRESSURE]: 6.1 + gaussian() * 0.65,
  [MODE]: "High-load operation",
}));
const data = stable.concat(highLoad);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[TEMPERATURE] != null && d[PRESSURE] != null);
const temperature = rows.map((d) => d[TEMPERATURE]);
const pressure = rows.map((d) => d[PRESSURE]);
const modes = [...new Set(rows.map((d) => d[MODE]))];

// Cluster centroids (group means), used to place the operating-mode labels.
const mean = (arr) => arr.reduce((s, v) => s + v, 0) / arr.length;
const centroids = modes.map((mode) => {
  const members = rows.filter((d) => d[MODE] === mode);
  return { text: mode, x: mean(members.map((d) => d[TEMPERATURE])), y: mean(members.map((d) => d[PRESSURE])) };
});

// Kernel density estimate on a grid
const xMin = Math.min(...temperature) - 3;
const xMax = Math.max(...temperature) + 3;
const yMin = Math.min(...pressure) - 0.5;
const yMax = Math.max(...pressure) + 0.5;
const hx = (xMax - xMin) / 14;
const hy = (yMax - yMin) / 14;

const nx = 60;
const ny = 60;
const xs = Array.from({ length: nx }, (_, i) => xMin + (i * (xMax - xMin)) / (nx - 1));
const ys = Array.from({ length: ny }, (_, j) => yMin + (j * (yMax - yMin)) / (ny - 1));

const grid = Array.from({ length: ny }, () => new Array(nx).fill(0));
for (let j = 0; j < ny; j++) {
  for (let i = 0; i < nx; i++) {
    let density = 0;
    for (let k = 0; k < temperature.length; k++) {
      const dx = (xs[i] - temperature[k]) / hx;
      const dy = (ys[j] - pressure[k]) / hy;
      density += Math.exp(-0.5 * (dx * dx + dy * dy));
    }
    grid[j][i] = density / temperature.length;
  }
}
const maxDensity = Math.max(...grid.map((row) => Math.max(...row)));

// Marching-squares helpers (extract iso-density line segments)
function edgeInterp(level, va, pa, vb, pb) {
  const denom = vb - va;
  const frac = denom === 0 ? 0.5 : (level - va) / denom;
  return { x: pa.x + frac * (pb.x - pa.x), y: pa.y + frac * (pb.y - pa.y) };
}

function marchingSquares(level) {
  const segments = [];
  for (let j = 0; j < ny - 1; j++) {
    for (let i = 0; i < nx - 1; i++) {
      const a = grid[j][i]; // bottom-left
      const b = grid[j][i + 1]; // bottom-right
      const c = grid[j + 1][i + 1]; // top-right
      const d = grid[j + 1][i]; // top-left
      let idx = 0;
      if (a > level) idx |= 1;
      if (b > level) idx |= 2;
      if (c > level) idx |= 4;
      if (d > level) idx |= 8;
      if (idx === 0 || idx === 15) continue;

      const bl = { x: xs[i], y: ys[j] };
      const br = { x: xs[i + 1], y: ys[j] };
      const tr = { x: xs[i + 1], y: ys[j + 1] };
      const tl = { x: xs[i], y: ys[j + 1] };
      const bottom = () => edgeInterp(level, a, bl, b, br);
      const right = () => edgeInterp(level, b, br, c, tr);
      const top = () => edgeInterp(level, d, tl, c, tr);
      const left = () => edgeInterp(level, a, bl, d, tl);

      // Standard 16-case marching-squares table (cases 5 and 10 are the
      // ambiguous saddle points, resolved with two crossing segments).
      switch (idx) {
        case 1:
          segments.push([left(), bottom()]);
          break;
        case 2:
          segments.push([bottom(), right()]);
          break;
        case 3:
          segments.push([left(), right()]);
          break;
        case 4:
          segments.push([right(), top()]);
          break;
        case 5:
          segments.push([left(), top()], [bottom(), right()]);
          break;
        case 6:
          segments.push([bottom(), top()]);
          break;
        case 7:
          segments.push([left(), top()]);
          break;
        case 8:
          segments.push([top(), left()]);
          break;
        case 9:
          segments.push([bottom(), top()]);
          break;
        case 10:
          segments.push([left(), bottom()], [right(), top()]);
          break;
        case 11:
          segments.push([right(), top()]);
          break;
        case 12:
          segments.push([left(), right()]);
          break;
        case 13:
          segments.push([bottom(), right()]);
          break;
        case 14:
          segments.push([left(), bottom()]);
          break;
      }
    }
  }
  return segments;
}

// Color at v (0..1) along the theme's imprint_seq marks stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const levelFractions = [0.12, 0.3, 0.5, 0.7, 0.88];
const outerSegments = marchingSquares(levelFractions[0] * maxDensity);
const contourDatasets = levelFractions.map((frac, k) => {
  const segments = k === 0 ? outerSegments : marchingSquares(frac * maxDensity);
  const points = [];
  segments.forEach(([p1, p2]) => points.push(p1, p2, { x: NaN, y: NaN }));
  return {
    type: "line",
    label: `${Math.round(frac * 100)}% density`,
    data: points,
    borderColor: rampAt(t.seqMarks, k / (levelFractions.length - 1)),
    borderWidth: 2.5,
    pointRadius: 0,
    fill: false,
    tension: 0,
    spanGaps: false,
  };
});

// Each label sits just above the outermost contour near its cluster, clear of every ring.
const labelAnchors = centroids.map((c) => {
  const near = outerSegments.flat().filter((p) => Math.abs(p.x - c.x) <= hx);
  return { text: c.text, x: c.x, y: near.length ? Math.max(...near.map((p) => p.y)) : c.y };
});

const rawReadings = {
  type: "scatter",
  label: "Process readings",
  data: rows.map((d) => ({ x: d[TEMPERATURE], y: d[PRESSURE] })),
  backgroundColor: `${t.inkSoft}59`,
  borderWidth: 0,
  pointRadius: 2.5,
};

// Custom plugin: name the operating-mode clusters (Chart.js afterDatasetsDraw hook)
const clusterLabelPlugin = {
  id: "clusterLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "600 14px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    labelAnchors.forEach(({ text, x, y }) => {
      ctx.fillText(text, scales.x.getPixelForValue(x), scales.y.getPixelForValue(y) - 12);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [rawReadings, ...contourDatasets] },
  plugins: [clusterLabelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "contour-density · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
      },
      subtitle: {
        display: true,
        text: "Inner rings and the end of the color ramp mark higher point density",
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 12 },
      },
      legend: {
        display: true,
        position: "right",
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          boxWidth: 20,
          boxHeight: 3,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].type === "line",
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        title: { display: true, text: TEMPERATURE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        title: { display: true, text: PRESSURE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
