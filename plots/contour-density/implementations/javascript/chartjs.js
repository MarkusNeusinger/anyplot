// anyplot.ai
// contour-density: Density Contour Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-04

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Reactor Temperature (°C)"; // role: x
const PRESSURE = "Reactor Pressure (bar)"; // role: y

// Data: reactor temperature vs. pressure readings, two operating modes (stable, high-load)
let seed = 42;
function lcg() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function gaussian() {
  const u1 = Math.max(lcg(), 1e-9);
  const u2 = lcg();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const modes = [
  { name: "stable", count: 650, temp: 72, tempSd: 3.2, press: 4.2, pressSd: 0.55 },
  { name: "high-load", count: 450, temp: 85, tempSd: 3.8, press: 6.1, pressSd: 0.65 },
];
const data = modes.flatMap((m) =>
  Array.from({ length: m.count }, () => ({
    [TEMPERATURE]: m.temp + gaussian() * m.tempSd,
    [PRESSURE]: m.press + gaussian() * m.pressSd,
  }))
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[TEMPERATURE] != null && d[PRESSURE] != null);
const temperature = rows.map((d) => d[TEMPERATURE]);
const pressure = rows.map((d) => d[PRESSURE]);

// --- Kernel density estimate on a grid --------------------------------------
const xMin = Math.min(...temperature);
const xMax = Math.max(...temperature);
const yMin = Math.min(...pressure);
const yMax = Math.max(...pressure);
const xPad = (xMax - xMin) * 0.06;
const yPad = (yMax - yMin) * 0.08;
const gridX0 = xMin - xPad;
const gridX1 = xMax + xPad;
const gridY0 = yMin - yPad;
const gridY1 = yMax + yPad;
const hx = (gridX1 - gridX0) / 14;
const hy = (gridY1 - gridY0) / 14;

const nx = 60;
const ny = 60;
const xs = Array.from({ length: nx }, (_, i) => gridX0 + (i * (gridX1 - gridX0)) / (nx - 1));
const ys = Array.from({ length: ny }, (_, j) => gridY0 + (j * (gridY1 - gridY0)) / (ny - 1));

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

// Density peaks: grid cells above all 8 neighbours and above 30% of the maximum, used to place labels.
const peaks = [];
for (let j = 1; j < ny - 1; j++) {
  for (let i = 1; i < nx - 1; i++) {
    const v = grid[j][i];
    if (v < 0.3 * maxDensity) continue;
    let isPeak = true;
    for (let dj = -1; dj <= 1; dj++) {
      for (let di = -1; di <= 1; di++) {
        if ((di || dj) && grid[j + dj][i + di] >= v) isPeak = false;
      }
    }
    if (isPeak) peaks.push({ x: xs[i], y: ys[j] });
  }
}
peaks.sort((a, b) => a.x - b.x);
const clusters = peaks.map((p, k) => ({ ...p, text: `Density peak ${k + 1}` }));

// =============================================================================
// Marching-squares geometry helpers (extract iso-density line segments)
// =============================================================================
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
// =============================================================================

// --- Sequential Imprint gradient (imprint_seq, marks stops) -------------------
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const levelFractions = [0.12, 0.3, 0.5, 0.7, 0.88];
const contourDatasets = levelFractions.map((frac) => {
  const segments = marchingSquares(frac * maxDensity);
  const points = [];
  segments.forEach(([p1, p2]) => points.push(p1, p2, { x: NaN, y: NaN }));
  return {
    type: "line",
    label: `${Math.round(frac * 100)}% density`,
    data: points,
    borderColor: rampAt(t.seqMarks, frac),
    borderWidth: 2.5,
    pointRadius: 0,
    fill: false,
    tension: 0,
    spanGaps: false,
  };
});

const rawReadings = {
  type: "scatter",
  label: "Process readings",
  data: rows.map((d) => ({ x: d[TEMPERATURE], y: d[PRESSURE] })),
  backgroundColor: `${t.inkSoft}59`,
  borderWidth: 0,
  pointRadius: 2.5,
};

// --- Custom plugin: name the two operating-mode clusters --------------------
// Uses Chart.js's own public plugin hook (afterDatasetsDraw) — no external
// annotation package, just the core Canvas 2D API drawn onto the chart ctx.
const clusterLabelPlugin = {
  id: "clusterLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "600 13px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    clusters.forEach(({ text, x, y }) => {
      const px = scales.x.getPixelForValue(x);
      const py = scales.y.getPixelForValue(y) - 55;
      const w = ctx.measureText(text).width;
      ctx.fillStyle = t.pageBg;
      ctx.fillRect(px - w / 2 - 6, py - 15, w + 12, 22);
      ctx.fillStyle = t.ink;
      ctx.fillText(text, px, py);
    });
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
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
        text: "Contours run from green to blue as point density rises",
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 12 },
      },
      legend: {
        display: true,
        position: "right",
        labels: {
          color: t.inkSoft,
          font: { size: 12 },
          boxWidth: 20,
          boxHeight: 3,
          filter: (item, data) => data.datasets[item.datasetIndex].type === "line",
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
