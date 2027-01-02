// anyplot.ai
// contour-filled: Filled Contour Plot
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02

//# anyplot-orientation: landscape

// Chart.js has no native contour/isoband chart type (that lives in unpinned
// community plugins, out of scope). Instead this samples the field on a
// regular grid, then rasterizes bilinearly interpolated, level-quantized bands
// via Chart.js's own draw-hook `plugins` API onto a real linear x/y system.

// Constants
const TARGET_LEVELS = 16; // about this many bands; the step snaps to a round value
const REFINE = 4; // cubic-interpolated steps per grid cell

// Columns: set these to your data's column names
const EAST = "Distance east (km)"; // role: x
const NORTH = "Distance north (km)"; // role: y
const RAIN = "Precipitation (mm/hr)"; // role: z

// Data: replace this block with your own grid, one record per grid point.
// Three storm cells of different size/intensity over ambient drizzle (mm/hr).
const GRID_N = 60;
const bump = (x, y, cx, cy, sx, sy, amp) => amp * Math.exp(-0.5 * (((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2));
const data = Array.from({ length: GRID_N * GRID_N }, (_, k) => {
  const x = (120 * Math.floor(k / GRID_N)) / (GRID_N - 1);
  const y = (70 * (k % GRID_N)) / (GRID_N - 1);
  const z = 1.4 + bump(x, y, 42, 48, 16, 12, 44) + bump(x, y, 88, 22, 13, 10, 24) + bump(x, y, 18, 18, 9, 7, 12);
  return { [EAST]: x, [NORTH]: y, [RAIN]: z };
});

// Plot: reads only data and the constants above
const t = window.ANYPLOT_TOKENS;

const xArr = [...new Set(data.map((d) => d[EAST]))].sort((a, b) => a - b);
const yArr = [...new Set(data.map((d) => d[NORTH]))].sort((a, b) => a - b);
const X_MIN = xArr[0], X_MAX = xArr[xArr.length - 1];
const Y_MIN = yArr[0], Y_MAX = yArr[yArr.length - 1];

const xIndex = new Map(xArr.map((v, i) => [v, i]));
const yIndex = new Map(yArr.map((v, j) => [v, j]));
const zGrid = xArr.map(() => yArr.map(() => NaN));
for (const d of data) zGrid[xIndex.get(d[EAST])][yIndex.get(d[NORTH])] = d[RAIN] ?? NaN;

const zValues = data.map((d) => d[RAIN]).filter((v) => Number.isFinite(v));
const Z_MIN = Math.min(...zValues), Z_MAX = Math.max(...zValues);
// Round band step (1, 2, 2.5, 3, 5 or 10 times a power of ten): 3 mm/hr for this field
const rawStep = (Z_MAX - Z_MIN) / TARGET_LEVELS;
const stepMag = 10 ** Math.floor(Math.log10(rawStep));
const LEVEL_STEP = stepMag * [1, 2, 2.5, 3, 5, 10].find((m) => m * stepMag >= rawStep);
const Z_LO = Math.floor(Z_MIN / LEVEL_STEP) * LEVEL_STEP;
const Z_HI = Math.ceil(Z_MAX / LEVEL_STEP) * LEVEL_STEP;
const NUM_LEVELS = Math.round((Z_HI - Z_LO) / LEVEL_STEP);

// Catmull-Rom cubic through p1 (t=0) and p2 (t=1)
const cubic = (p0, p1, p2, p3, t) =>
  p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)));

// Refine the sampled grid by cubic interpolation (rows along y first, then x);
// fills and isolines both read this grid, so they coincide.
const refineAxis = (arr) => {
  const out = [];
  for (let i = 0; i < arr.length - 1; i++) {
    for (let s = 0; s < REFINE; s++) out.push(arr[i] + ((arr[i + 1] - arr[i]) * s) / REFINE);
  }
  out.push(arr[arr.length - 1]);
  return out;
};
const clampAt = (arr, m) => arr[Math.max(0, Math.min(arr.length - 1, m))];
const refineCubic = (arr) => {
  const out = [];
  for (let i = 0; i < arr.length - 1; i++) {
    for (let s = 0; s < REFINE; s++) {
      out.push(s === 0 ? arr[i] : cubic(clampAt(arr, i - 1), arr[i], arr[i + 1], clampAt(arr, i + 2), s / REFINE));
    }
  }
  out.push(arr[arr.length - 1]);
  return out;
};
const xR = refineAxis(xArr);
const yR = refineAxis(yArr);
const zAlongY = zGrid.map(refineCubic);
const zR = xR.map(() => []);
for (let jj = 0; jj < yR.length; jj++) {
  refineCubic(zAlongY.map((col) => col[jj])).forEach((v, ii) => { zR[ii][jj] = v; });
}
const N = xR.length, M = yR.length;

function gridFraction(v, vMin, vMax, count) {
  const f = ((v - vMin) / (vMax - vMin)) * (count - 1);
  const i0 = Math.max(0, Math.min(count - 2, Math.floor(f)));
  return { i0, frac: f - i0 };
}

// Bilinear lookup on the refined grid
function interpZ(x, y) {
  const gx = gridFraction(x, X_MIN, X_MAX, N);
  const gy = gridFraction(y, Y_MIN, Y_MAX, M);
  const z00 = zR[gx.i0][gy.i0];
  const z10 = zR[gx.i0 + 1][gy.i0];
  const z01 = zR[gx.i0][gy.i0 + 1];
  const z11 = zR[gx.i0 + 1][gy.i0 + 1];
  const zTop = z00 + (z10 - z00) * gx.frac;
  const zBot = z01 + (z11 - z01) * gx.frac;
  return zTop + (zBot - zTop) * gy.frac;
}

// Imprint sequential ramp for fields (t.seqFields), quantized into level bands
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return null;
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};

function levelOf(z) {
  if (!Number.isFinite(z)) return NaN;
  return Math.max(0, Math.min(NUM_LEVELS - 1, Math.floor((z - Z_LO) / LEVEL_STEP)));
}

function bandRgb(level) {
  return rampAt(t.seqFields, (level + 0.5) / NUM_LEVELS);
}

// --- Marching squares for the band-boundary isolines ------------------------
// For each 4-bit corner code (BL=bit0, BR=bit1, TR=bit2, TL=bit3, 1=above
// threshold), which pairs of edge indices connect as a line segment.
// Edges: 0=bottom (BL-BR), 1=right (BR-TR), 2=top (TL-TR), 3=left (BL-TL)
const SEG = [
  [], [[0, 3]], [[0, 1]], [[3, 1]],
  [[1, 2]], [[0, 3], [1, 2]], [[0, 2]], [[3, 2]],
  [[3, 2]], [[0, 2]], [[0, 1], [2, 3]], [[1, 2]],
  [[3, 1]], [[0, 1]], [[0, 3]], [],
];

// Every band boundary is drawn as a thin isoline at its round level.
const isoThresholds = [];
for (let lvl = 1; lvl < NUM_LEVELS; lvl++) isoThresholds.push(Z_LO + lvl * LEVEL_STEP);

// Isoline segments in data coordinates; a NaN point breaks the line between
// segments, so one scatter dataset carries every band boundary.
const edgeXY = (e, i, j, z00, z10, z11, z01, thresh) => {
  const f = (a, b, za, zb) => a + ((thresh - za) / (zb - za)) * (b - a);
  switch (e) {
    case 0: return { x: f(xR[i], xR[i + 1], z00, z10), y: yR[j] };
    case 1: return { x: xR[i + 1], y: f(yR[j], yR[j + 1], z10, z11) };
    case 2: return { x: f(xR[i], xR[i + 1], z01, z11), y: yR[j + 1] };
    default: return { x: xR[i], y: f(yR[j], yR[j + 1], z00, z01) };
  }
};
const isoPoints = [];
for (const thresh of isoThresholds) {
  for (let i = 0; i < N - 1; i++) {
    for (let j = 0; j < M - 1; j++) {
      const z00 = zR[i][j], z10 = zR[i + 1][j];
      const z11 = zR[i + 1][j + 1], z01 = zR[i][j + 1];
      const code =
        (z00 >= thresh ? 1 : 0) | (z10 >= thresh ? 2 : 0) |
        (z11 >= thresh ? 4 : 0) | (z01 >= thresh ? 8 : 0);
      for (const [e0, e1] of SEG[code]) {
        isoPoints.push(edgeXY(e0, i, j, z00, z10, z11, z01, thresh), edgeXY(e1, i, j, z00, z10, z11, z01, thresh), { x: NaN, y: NaN });
      }
    }
  }
}

// Colorbar labels sit at every band edge
const cbTicks = Array.from({ length: NUM_LEVELS + 1 }, (_, k) => Z_LO + k * LEVEL_STEP);
const [RAIN_NAME, RAIN_UNIT = ""] = RAIN.replace(/\)$/, "").split(" (");

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Draws the colorbar; the bands themselves are chart datasets.
const contourPlugin = {
  id: "contourFill",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const ca = chart.chartArea;
    const areaH = ca.bottom - ca.top;
    ctx.save();

    // --- Colorbar ------------------------------------------------------------
    const barX = ca.right + 26;
    const barW = 26;
    const barH = areaH;

    // Stepped bands matching the plot's own level quantization, so the
    // colorbar reads as the same discrete bands rather than a smooth ramp.
    for (let level = 0; level < NUM_LEVELS; level++) {
      const [r, g, b] = bandRgb(level);
      ctx.fillStyle = `rgb(${r}, ${g}, ${b})`;
      ctx.fillRect(barX, ca.bottom - ((level + 1) / NUM_LEVELS) * barH, barW, barH / NUM_LEVELS);
    }
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 0.75;
    ctx.globalAlpha = 0.5;
    for (let level = 1; level < NUM_LEVELS; level++) {
      const boundaryY = ca.bottom - (level / NUM_LEVELS) * barH;
      ctx.beginPath();
      ctx.moveTo(barX, boundaryY);
      ctx.lineTo(barX + barW, boundaryY);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, ca.top, barW, barH);

    ctx.fillStyle = t.ink;
    ctx.font = "bold 15px sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(RAIN_NAME, barX - 4, ca.top - 30);
    if (RAIN_UNIT) ctx.fillText("(" + RAIN_UNIT + ")", barX - 4, ca.top - 10);

    ctx.strokeStyle = t.inkSoft;
    ctx.fillStyle = t.inkSoft;
    ctx.font = "15px sans-serif";
    for (const v of cbTicks) {
      const ty = ca.bottom - ((v - Z_LO) / (Z_HI - Z_LO)) * barH;
      ctx.beginPath();
      ctx.moveTo(barX + barW, ty);
      ctx.lineTo(barX + barW + 5, ty);
      ctx.stroke();
      ctx.fillText(String(v), barX + barW + 8, ty + 5);
    }
    ctx.restore();
  },
};

// --- Title (fontsize scales down when the title runs past the ~67-char
// mandated-title baseline — see prompts/plot-generator.md) ------------------
const TITLE = "Storm System Precipitation · contour-filled · javascript · chartjs · anyplot.ai";
const TITLE_DEFAULT_SIZE = 22;
const TITLE_FLOOR = 15;
const titleFontSize = Math.max(TITLE_FLOOR, Math.round(TITLE_DEFAULT_SIZE * Math.min(1, 67 / TITLE.length)));

// One scatter dataset per level: a square marker per grid cell, so the chart's
// own datasets carry the bands (cell size is fixed after layout, below).
const bandLabel = (level) => `${Z_LO + level * LEVEL_STEP}\u2013${Z_LO + (level + 1) * LEVEL_STEP} ${RAIN_UNIT}`;
const bandSets = Array.from({ length: NUM_LEVELS }, (_, level) => ({
  label: bandLabel(level),
  data: [],
  order: 1,
  pointStyle: "rect",
  pointRadius: 1,
  pointHoverRadius: 1,
  borderWidth: 0,
  backgroundColor: `rgb(${bandRgb(level).join(",")})`,
}));

// --- Chart -------------------------------------------------------------------
// A scatter chart carries the isolines as a line dataset on a real linear x/y
// system; the contourFill plugin paints the band raster beneath them.
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Band boundaries",
        data: isoPoints,
        order: 0,
        showLine: true,
        pointRadius: 0,
        pointHoverRadius: 0,
        borderColor: t.ink + "4D",
        borderWidth: 0.75,
        spanGaps: false,
      },
      ...bandSets,
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 130, top: 10, bottom: 10 } },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: titleFontSize },
        padding: { top: 12, bottom: 16 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.datasetIndex > 0,
        callbacks: {
          title: (items) => items[0].dataset.label,
          label: (item) => `${EAST.split(" (")[0]} ${item.parsed.x.toFixed(1)} km, ${NORTH.split(" (")[0]} ${item.parsed.y.toFixed(1)} km`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: X_MIN,
        max: X_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: EAST, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: Y_MIN,
        max: Y_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: NORTH, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [contourPlugin],
});

// Fill the band datasets on a grid of square cells sized from the laid-out
// chart area (about CELL css px per side).
const area = chart.chartArea;
const CELL = 2.5;
const gridW = Math.round((area.right - area.left) / CELL);
const gridH = Math.round((area.bottom - area.top) / CELL);
const cellR = (area.right - area.left) / gridW / 2 + 1;
for (let py = 0; py < gridH; py++) {
  const y = Y_MAX - ((py + 0.5) / gridH) * (Y_MAX - Y_MIN);
  for (let px = 0; px < gridW; px++) {
    const x = X_MIN + ((px + 0.5) / gridW) * (X_MAX - X_MIN);
    const level = levelOf(interpZ(x, y));
    if (Number.isFinite(level)) bandSets[level].data.push({ x, y });
  }
}
for (const set of bandSets) set.pointRadius = set.pointHoverRadius = cellR;

chart.update("none");

window.__anyplotReady = true;
