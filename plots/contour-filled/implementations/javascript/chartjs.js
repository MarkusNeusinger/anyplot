// anyplot.ai
// contour-filled: Filled Contour Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape

// Chart.js has no native contour/isoband chart type (that lives in unpinned
// community plugins, out of scope). Instead this samples the field on a
// regular grid, then rasterizes bilinearly interpolated, level-quantized bands
// via Chart.js's own draw-hook `plugins` API onto a real linear x/y system.

// Constants
const NUM_LEVELS = 14;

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
const N = xArr.length, M = yArr.length;
const X_MIN = xArr[0], X_MAX = xArr[N - 1];
const Y_MIN = yArr[0], Y_MAX = yArr[M - 1];

const xIndex = new Map(xArr.map((v, i) => [v, i]));
const yIndex = new Map(yArr.map((v, j) => [v, j]));
const zGrid = xArr.map(() => yArr.map(() => NaN));
for (const d of data) zGrid[xIndex.get(d[EAST])][yIndex.get(d[NORTH])] = d[RAIN] ?? NaN;

const zValues = data.map((d) => d[RAIN]).filter((v) => Number.isFinite(v));
const Z_MIN = Math.min(...zValues), Z_MAX = Math.max(...zValues);
const LEVEL_STEP = (Z_MAX - Z_MIN) / NUM_LEVELS;

function gridFraction(v, vMin, vMax, count) {
  const f = ((v - vMin) / (vMax - vMin)) * (count - 1);
  const i0 = Math.max(0, Math.min(count - 2, Math.floor(f)));
  return { i0, frac: f - i0 };
}

// Bilinear interpolation over the sampled grid
function interpZ(x, y) {
  const gx = gridFraction(x, X_MIN, X_MAX, N);
  const gy = gridFraction(y, Y_MIN, Y_MAX, M);
  const z00 = zGrid[gx.i0][gy.i0];
  const z10 = zGrid[gx.i0 + 1][gy.i0];
  const z01 = zGrid[gx.i0][gy.i0 + 1];
  const z11 = zGrid[gx.i0 + 1][gy.i0 + 1];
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
  return Math.max(0, Math.min(NUM_LEVELS - 1, Math.floor((z - Z_MIN) / LEVEL_STEP)));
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

// Precise levels for identification — every band boundary drawn as a thin
// isoline lets a viewer read off exact contour crossings within a band.
const isoThresholds = [];
for (let lvl = 1; lvl < NUM_LEVELS; lvl++) isoThresholds.push(Z_MIN + lvl * LEVEL_STEP);

// Isoline segments in data coordinates; a NaN point breaks the line between
// segments, so one scatter dataset carries every band boundary.
const edgeXY = (e, i, j, z00, z10, z11, z01, thresh) => {
  const f = (a, b, za, zb) => a + ((thresh - za) / (zb - za)) * (b - a);
  switch (e) {
    case 0: return { x: f(xArr[i], xArr[i + 1], z00, z10), y: yArr[j] };
    case 1: return { x: xArr[i + 1], y: f(yArr[j], yArr[j + 1], z10, z11) };
    case 2: return { x: f(xArr[i], xArr[i + 1], z01, z11), y: yArr[j + 1] };
    default: return { x: xArr[i], y: f(yArr[j], yArr[j + 1], z00, z01) };
  }
};
const isoPoints = [];
for (const thresh of isoThresholds) {
  for (let i = 0; i < N - 1; i++) {
    for (let j = 0; j < M - 1; j++) {
      const z00 = zGrid[i][j], z10 = zGrid[i + 1][j];
      const z11 = zGrid[i + 1][j + 1], z01 = zGrid[i][j + 1];
      const code =
        (z00 >= thresh ? 1 : 0) | (z10 >= thresh ? 2 : 0) |
        (z11 >= thresh ? 4 : 0) | (z01 >= thresh ? 8 : 0);
      for (const [e0, e1] of SEG[code]) {
        isoPoints.push(edgeXY(e0, i, j, z00, z10, z11, z01, thresh), edgeXY(e1, i, j, z00, z10, z11, z01, thresh), { x: NaN, y: NaN });
      }
    }
  }
}

// Colorbar ticks every 5 mm/hr inside the data range
const TICK_STEP = 5;
const cbTicks = [];
for (let v = Math.ceil(Z_MIN / TICK_STEP) * TICK_STEP; v <= Z_MAX; v += TICK_STEP) cbTicks.push(v);
const [RAIN_NAME, RAIN_UNIT] = RAIN.split(" (");

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

let bandCanvas = null;

// Draws the level-banded raster under the isoline dataset, and the colorbar.
const contourPlugin = {
  id: "contourFill",
  beforeDatasetsDraw(chart) {
    const ca = chart.chartArea;
    if (!bandCanvas) return;
    chart.ctx.drawImage(bandCanvas, ca.left, ca.top, ca.right - ca.left, ca.bottom - ca.top);
  },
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
    // colorbar reads as the same 14 discrete bands rather than a smooth ramp.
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
    ctx.fillText("(" + RAIN_UNIT, barX - 4, ca.top - 10);

    ctx.strokeStyle = t.inkSoft;
    ctx.fillStyle = t.inkSoft;
    ctx.font = "15px sans-serif";
    for (const v of cbTicks) {
      const ty = ca.bottom - ((v - Z_MIN) / (Z_MAX - Z_MIN)) * barH;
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

// --- Chart -------------------------------------------------------------------
// A scatter chart carries the isolines as a line dataset on a real linear x/y
// system; the contourFill plugin paints the band raster beneath them.
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [{
      label: "Band boundaries",
      data: isoPoints,
      showLine: true,
      pointRadius: 0,
      borderColor: t.ink + "4D",
      borderWidth: 0.75,
      spanGaps: false,
    }],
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

// Band raster at a resolution matched to the chart area's aspect ratio, built
// now that layout has settled and chartArea is known.
const area = chart.chartArea;
const areaAspect = (area.right - area.left) / (area.bottom - area.top);
const PIXEL_BUDGET = 520000;
const gridH = Math.round(Math.sqrt(PIXEL_BUDGET / areaAspect));
const gridW = Math.round(gridH * areaAspect);
bandCanvas = document.createElement("canvas");
bandCanvas.width = gridW;
bandCanvas.height = gridH;
const bandCtx = bandCanvas.getContext("2d");
const bandImg = bandCtx.createImageData(gridW, gridH);
for (let py = 0; py < gridH; py++) {
  const y = Y_MAX - (py / (gridH - 1)) * (Y_MAX - Y_MIN);
  for (let px = 0; px < gridW; px++) {
    const rgb = bandRgb(levelOf(interpZ(X_MIN + (px / (gridW - 1)) * (X_MAX - X_MIN), y)));
    if (!rgb) continue;
    bandImg.data.set([...rgb, 255], (py * gridW + px) * 4);
  }
}
bandCtx.putImageData(bandImg, 0, 0);

chart.update("none");

window.__anyplotReady = true;
