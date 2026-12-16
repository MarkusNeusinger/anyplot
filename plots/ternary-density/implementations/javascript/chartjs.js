// anyplot.ai
// ternary-density: Ternary Density Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SAND = "Sand"; // role: component_a
const SILT = "Silt"; // role: component_b
const CLAY = "Clay"; // role: component_c

// Constants
const PAD = 100; // symmetric layout padding (CSS px) that keeps the chart area square
const MOUNT = 1200; // square mount side in CSS px (prompts/library/chartjs.md)
const DIVISIONS = 280; // density grid resolution along each axis
const BANDWIDTH = 0.05; // Gaussian kernel width in triangle units
const DENSITY_FLOOR = 0.004; // cells below this share of the peak stay empty
const FADE_END = 0.2; // share of the peak below which cells blend into the page, so the rim has no visible cut
const GRID_LEVELS = [0.2, 0.4, 0.6, 0.8];

// Data: sediment composition (sand / silt / clay), three facies, 1200 samples
let seed = 42;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const randn = () => Math.sqrt(-2 * Math.log(Math.max(lcg(), 1e-9))) * Math.cos(2 * Math.PI * lcg());
const facies = [
  { center: [70, 22, 8], spread: 6, weight: 0.4 }, // sandy shoreface
  { center: [25, 60, 15], spread: 7, weight: 0.35 }, // silty mid-shelf
  { center: [10, 30, 60], spread: 8, weight: 0.25 }, // clay-rich basin
];
const data = Array.from({ length: 1200 }, () => {
  const r = lcg();
  let acc = 0;
  const f = facies.find((x) => r <= (acc += x.weight)) ?? facies[facies.length - 1];
  const [a, b, c] = f.center.map((m) => Math.max(m + f.spread * randn(), 1));
  const total = a + b + c;
  return { [SAND]: (100 * a) / total, [SILT]: (100 * b) / total, [CLAY]: (100 * c) / total };
});

// Plot: barycentric -> Cartesian on an equilateral triangle (Sand left, Silt right, Clay top)
const H = Math.sqrt(3) / 2;
const bary2xy = (a, b, c) => ({ x: b + 0.5 * c, y: c * H });
const samples = data.map((d) => {
  const total = d[SAND] + d[SILT] + d[CLAY];
  return bary2xy(d[SAND] / total, d[SILT] / total, d[CLAY] / total);
});

// Kernel density estimate over a square lattice, kept where it lies inside the triangle
const cells = [];
let maxDensity = 0;
for (let iy = 0; iy <= DIVISIONS; iy++) {
  const gy = (iy / DIVISIONS) * H;
  for (let ix = 0; ix <= DIVISIONS; ix++) {
    const gx = ix / DIVISIONS;
    const gc = gy / H;
    const gb = gx - 0.5 * gc;
    if (1 - gb - gc < -0.01 || gb < -0.01 || gc < -0.01) continue;
    let density = 0;
    for (const s of samples) {
      const dx = gx - s.x;
      const dy = gy - s.y;
      density += Math.exp(-(dx * dx + dy * dy) / (2 * BANDWIDTH * BANDWIDTH));
    }
    maxDensity = Math.max(maxDensity, density);
    cells.push({ x: gx, y: gy, density });
  }
}

// Color at v (0..1) along the theme's [position, hex] stops (Imprint fields ramp)
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
// Opaque square cells that tile the lattice, so the surface reads as continuous
const cellPx = (MOUNT - 2 * PAD) / DIVISIONS;
const heatPoints = cells
  .filter((c) => c.density / maxDensity >= DENSITY_FLOOR)
  .map((c) => {
    const v = c.density / maxDensity;
    // Low densities fade into the page color, so the rim dissolves instead of stepping
    const color = rampAt([[0, t.pageBg], [1, rampAt(t.seqFields, v)]], Math.min(1, v / FADE_END));
    return { x: c.x, y: c.y, r: cellPx * 0.85, color };
  });

// Ternary grid and edge ticks: each edge carries one component
const gridSegments = [];
const edgeTicks = [];
for (const k of GRID_LEVELS) {
  gridSegments.push([bary2xy(k, 1 - k, 0), bary2xy(k, 0, 1 - k)]); // constant sand
  gridSegments.push([bary2xy(1 - k, k, 0), bary2xy(0, k, 1 - k)]); // constant silt
  gridSegments.push([bary2xy(1 - k, 0, k), bary2xy(0, 1 - k, k)]); // constant clay
  const pct = `${Math.round(k * 100)}%`;
  edgeTicks.push({ p: bary2xy(k, 0, 1 - k), text: pct, nx: -H, ny: -0.5, align: "right" }); // sand, left edge
  edgeTicks.push({ p: bary2xy(1 - k, k, 0), text: pct, nx: 0, ny: 1, align: "center" }); // silt, bottom edge
  edgeTicks.push({ p: bary2xy(0, 1 - k, k), text: pct, nx: H, ny: -0.5, align: "left" }); // clay, right edge
}
const triangle = [bary2xy(1, 0, 0), bary2xy(0, 1, 0), bary2xy(0, 0, 1)];

// Pad the y-range so the square chart area keeps the triangle equilateral
const marginY = (1 - H) / 2;

const traceTriangle = (ctx, px, py) => {
  ctx.beginPath();
  triangle.forEach((p, i) => (i === 0 ? ctx.moveTo(px(p.x), py(p.y)) : ctx.lineTo(px(p.x), py(p.y))));
  ctx.closePath();
};
const strokeGrid = (ctx, px, py, color, width) => {
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  for (const [p0, p1] of gridSegments) {
    ctx.beginPath();
    ctx.moveTo(px(p0.x), py(p0.y));
    ctx.lineTo(px(p1.x), py(p1.y));
    ctx.stroke();
  }
};

const ternaryChrome = {
  id: "ternaryChrome",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (x) => scales.x.getPixelForValue(x);
    const py = (y) => scales.y.getPixelForValue(y);
    ctx.save();
    strokeGrid(ctx, px, py, t.grid, 1.5);
    ctx.restore();
    // Clip the density layer to the simplex; released in afterDatasetsDraw
    ctx.save();
    traceTriangle(ctx, px, py);
    ctx.clip();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (x) => scales.x.getPixelForValue(x);
    const py = (y) => scales.y.getPixelForValue(y);
    // Grid again on top of the density, clipped to the triangle, so it stays visible over the peaks
    ctx.globalAlpha = 0.55;
    strokeGrid(ctx, px, py, t.inkSoft, 1.5);
    ctx.globalAlpha = 1;
    ctx.restore();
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
    ctx.save();

    // Title
    ctx.fillStyle = t.ink;
    ctx.font = "600 26px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("ternary-density · javascript · chartjs · anyplot.ai", chart.width / 2, PAD / 2);

    // Vertex labels
    ctx.font = "600 22px sans-serif";
    ctx.textBaseline = "middle";
    ctx.textAlign = "right";
    ctx.fillText(SAND, px(0) - 14, py(0) + 6);
    ctx.textAlign = "left";
    ctx.fillText(SILT, px(1) + 14, py(0) + 6);
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillText(CLAY, px(0.5), py(H) - 14);

    // Percentage ticks along the edges
    ctx.font = "500 16px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "middle";
    for (const k of edgeTicks) {
      ctx.textAlign = k.align;
      ctx.fillText(k.text, px(k.p.x) + k.nx * 14, py(k.p.y) + k.ny * 14 + (k.ny === 1 ? 8 : 0));
    }

    // Edge titles: the component read along each edge
    ctx.font = "600 18px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const edgeTitle = (text, mid, nx, ny, angle) => {
      ctx.save();
      ctx.translate(px(mid.x) + nx * 62, py(mid.y) + ny * 62);
      ctx.rotate(angle);
      ctx.fillText(text, 0, 0);
      ctx.restore();
    };
    edgeTitle(`${SILT} (%)`, bary2xy(0.5, 0.5, 0), 0, 1, 0);
    edgeTitle(`${CLAY} (%)`, bary2xy(0, 0.5, 0.5), H, -0.5, Math.PI / 3);
    edgeTitle(`${SAND} (%)`, bary2xy(0.5, 0, 0.5), -H, -0.5, -Math.PI / 3);

    // Colorbar (density legend) in the bottom margin
    const barW = chartArea.right - chartArea.left;
    const barX = chartArea.left;
    const barY = chart.height - PAD * 0.58;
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

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bubble",
  data: {
    datasets: [
      {
        data: heatPoints,
        backgroundColor: heatPoints.map((p) => p.color),
        pointStyle: "rect",
        borderWidth: 0,
        hoverRadius: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: PAD },
    plugins: { title: { display: false }, legend: { display: false }, tooltip: { enabled: false } },
    scales: {
      x: { type: "linear", min: 0, max: 1, display: false },
      y: { type: "linear", min: -marginY, max: H + marginY, display: false },
    },
  },
  plugins: [ternaryChrome],
});
