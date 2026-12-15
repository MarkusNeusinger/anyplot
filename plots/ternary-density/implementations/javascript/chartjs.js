// anyplot.ai
// ternary-density: Ternary Density Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const PAD = 100; // symmetric layout padding (CSS px) that keeps the chart area square

// --- Helpers -----------------------------------------------------------------
// Seeded generator (LCG) so every render draws the same samples
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Barycentric -> Cartesian (equilateral triangle)
// Vertices: first component at (0,0), second at (1,0), third at (0.5, H)
const H = Math.sqrt(3) / 2;
function bary2xy(a, b, c) {
  return { x: b + 0.5 * c, y: c * H };
}

// Color at v (0..1) along [position, hex] stops, blended linearly in sRGB
function rampAt(stops, v, alpha) {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  const rgb = [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
  return `rgba(${rgb.join(", ")}, ${alpha})`;
}

// Columns: set these to your data's column names
const SAND = "Sand (%)"; // role: component_a
const SILT = "Silt (%)"; // role: component_b
const CLAY = "Clay (%)"; // role: component_c

// Data: sediment composition (sand / silt / clay) from 3 facies, one object per sample
const data = (() => {
  const facies = [
    { center: [0.7, 0.22, 0.08], spread: 0.06, weight: 0.4 }, // sandy shoreface
    { center: [0.25, 0.6, 0.15], spread: 0.07, weight: 0.35 }, // silty mid-shelf
    { center: [0.1, 0.3, 0.6], spread: 0.08, weight: 0.25 }, // clay-rich basin
  ];
  const lcg = makeLcg(42);
  const randn = () => Math.sqrt(-2 * Math.log(Math.max(lcg(), 1e-9))) * Math.cos(2 * Math.PI * lcg());
  const rows = [];
  for (let i = 0; i < 1200; i++) {
    const r = lcg();
    let acc = 0;
    const f = facies.find((k) => r <= (acc += k.weight)) ?? facies[facies.length - 1];
    const parts = f.center.map((c) => Math.max(c + f.spread * randn(), 0.01));
    const total = parts[0] + parts[1] + parts[2];
    rows.push({ [SAND]: (100 * parts[0]) / total, [SILT]: (100 * parts[1]) / total, [CLAY]: (100 * parts[2]) / total });
  }
  return rows;
})();

// Plot: components are normalised to shares, then projected into the triangle
const samples = data.map((d) => {
  const total = d[SAND] + d[SILT] + d[CLAY];
  return bary2xy(d[SAND] / total, d[SILT] / total, d[CLAY] / total);
});

// --- Kernel density estimate over a triangular grid --------------------------
const DIVISIONS = 70;
const BANDWIDTH = 0.05;
const cellX = [];
const cellY = [];
const cellDensity = [];
let maxDensity = 0;

for (let iy = 0; iy <= DIVISIONS; iy++) {
  const gy = (iy / DIVISIONS) * H;
  for (let ix = 0; ix <= DIVISIONS; ix++) {
    const gx = ix / DIVISIONS;
    // Skip grid points outside the triangle (barycentric feasibility check)
    const gc = gy / H;
    const gb = gx - 0.5 * gc;
    const ga = 1 - gb - gc;
    if (ga < -0.01 || gb < -0.01 || gc < -0.01) continue;

    let density = 0;
    for (let s = 0; s < samples.length; s++) {
      const dx = gx - samples[s].x;
      const dy = gy - samples[s].y;
      density += Math.exp(-(dx * dx + dy * dy) / (2 * BANDWIDTH * BANDWIDTH));
    }
    density /= samples.length;
    if (density > maxDensity) maxDensity = density;
    cellX.push(gx);
    cellY.push(gy);
    cellDensity.push(density);
  }
}

const DENSITY_FLOOR = 0.03;
const heatPoints = [];
// Mount is a fixed 1200 CSS-px square (see prompts/library/chartjs.md); with
// symmetric layout padding this gives an exact chart-area side of MOUNT - 2*PAD.
const CHART_AREA_PX = 1200 - 2 * PAD;
const cellSpacingPx = CHART_AREA_PX / DIVISIONS;
const cellRadius = cellSpacingPx * 1.35; // heavy overlap smooths the grid into a continuous surface
for (let i = 0; i < cellDensity.length; i++) {
  const ratio = cellDensity[i] / maxDensity;
  if (ratio < DENSITY_FLOOR) continue;
  const alpha = 0.12 + 0.78 * ratio;
  heatPoints.push({
    x: cellX[i],
    y: cellY[i],
    r: cellRadius,
    color: rampAt(t.seqFields, ratio, alpha),
  });
}

// --- Ternary grid geometry (drawn beneath the density layer) ----------------
const gridLevels = [0.2, 0.4, 0.6, 0.8];
const gridSegments = [];
for (const k of gridLevels) {
  gridSegments.push([bary2xy(k, 1 - k, 0), bary2xy(k, 0, 1 - k)]); // constant sand
  gridSegments.push([bary2xy(1 - k, k, 0), bary2xy(0, k, 1 - k)]); // constant silt
  gridSegments.push([bary2xy(1 - k, 0, k), bary2xy(0, 1 - k, k)]); // constant clay
}
const triangleOutline = [bary2xy(1, 0, 0), bary2xy(0, 1, 0), bary2xy(0, 0, 1), bary2xy(1, 0, 0)];

// --- Domain: pad the y-range so x-range and y-range are equal ---------------
// Guarantees an undistorted equilateral triangle once the chart area is square.
const marginY = (1 - H) / 2;
const xMin = 0;
const xMax = 1;
const yMin = -marginY;
const yMax = H + marginY;

// --- Custom plugin: ternary grid, vertex labels, title, colorbar ------------
function traceTriangle(ctx, px, py) {
  ctx.beginPath();
  triangleOutline.forEach((p, i) => {
    const [px_, py_] = [px(p.x), py(p.y)];
    if (i === 0) ctx.moveTo(px_, py_);
    else ctx.lineTo(px_, py_);
  });
  ctx.closePath();
}

const ternaryChrome = {
  id: "ternaryChrome",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (x) => scales.x.getPixelForValue(x);
    const py = (y) => scales.y.getPixelForValue(y);

    ctx.save();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1.5;
    for (const [p0, p1] of gridSegments) {
      ctx.beginPath();
      ctx.moveTo(px(p0.x), py(p0.y));
      ctx.lineTo(px(p1.x), py(p1.y));
      ctx.stroke();
    }

    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2.5;
    traceTriangle(ctx, px, py);
    ctx.stroke();
    ctx.restore();

    // Clip the upcoming density-bubble dataset to the simplex so heavily
    // overlapping bubbles near the edges never paint outside the valid
    // compositional triangle. Restored (and the outline re-stroked on top)
    // in afterDatasetsDraw once the bubble layer is done.
    ctx.save();
    traceTriangle(ctx, px, py);
    ctx.clip();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (x) => scales.x.getPixelForValue(x);
    const py = (y) => scales.y.getPixelForValue(y);

    ctx.restore(); // drop the clip applied in beforeDatasetsDraw

    // Re-stroke the outline on top of the (now clipped) density layer so the
    // boundary stays crisp instead of being softened by adjacent bubbles.
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2.5;
    traceTriangle(ctx, px, py);
    ctx.stroke();
    ctx.restore();
  },
  afterDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    const px = (x) => scales.x.getPixelForValue(x);
    const py = (y) => scales.y.getPixelForValue(y);

    // Title
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "600 26px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("ternary-density · javascript · chartjs · anyplot.ai", chart.width / 2, PAD / 2);

    // Vertex labels
    ctx.font = "600 20px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "bottom";
    ctx.fillText("Sand", px(0), py(0) + PAD * 0.72);
    ctx.fillText("Silt", px(1), py(0) + PAD * 0.72);
    ctx.textBaseline = "top";
    ctx.fillText("Clay", px(0.5), py(H) - PAD * 0.78);

    // Colorbar (density legend) in the bottom margin
    const barW = chartArea.right - chartArea.left;
    const barX = chartArea.left;
    const barY = chart.height - PAD * 0.42;
    const barH = 18;
    const gradient = ctx.createLinearGradient(barX, 0, barX + barW, 0);
    t.seqFields.forEach(([p, hex]) => gradient.addColorStop(p, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barY, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barY, barW, barH);

    ctx.font = "600 16px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "top";
    ctx.textAlign = "left";
    ctx.fillText("Low density", barX, barY + barH + 6);
    ctx.textAlign = "right";
    ctx.fillText("High density", barX + barW, barY + barH + 6);
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart --------------------------------------------------------------------
new Chart(canvas, {
  type: "bubble",
  data: {
    datasets: [
      {
        data: heatPoints,
        backgroundColor: heatPoints.map((p) => p.color),
        borderWidth: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: PAD },
    plugins: {
      title: { display: false },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", min: xMin, max: xMax, display: false },
      y: { type: "linear", min: yMin, max: yMax, display: false },
    },
  },
  plugins: [ternaryChrome],
});
