// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-23

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// --- Helpers -----------------------------------------------------------------
// Deterministic PRNG (32-bit LCG, Math.imul avoids float precision loss).
let seed = 42;
function rand() {
  seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function gaussian() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
function hexToRgba(hex, alpha) {
  const ch = (k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  return `rgba(${ch(0)}, ${ch(1)}, ${ch(2)}, ${alpha})`;
}
// The color at v (0..1) along the [position, hex] stops, blended linearly in sRGB.
function rampAt(stops, v) {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
}
// Opacity rises from zero with the density share and saturates below full.
const alphaAt = (share) => 0.92 * (1 - Math.exp(-8 * share));
// Shortest distance from the point (e, n) to a polyline of [e, n] vertices.
function distanceToLine(e, n, line) {
  let best = Infinity;
  for (let i = 1; i < line.length; i++) {
    const [e0, n0] = line[i - 1];
    const [e1, n1] = line[i];
    const len2 = (e1 - e0) ** 2 + (n1 - n0) ** 2;
    const u = Math.min(1, Math.max(0, ((e - e0) * (e1 - e0) + (n - n0) * (n1 - n0)) / len2));
    best = Math.min(best, Math.hypot(e - (e0 + u * (e1 - e0)), n - (n0 + u * (n1 - n0))));
  }
  return best;
}
// Rounds a number for display: two decimals, or three significant digits when small.
function roundForDisplay(v) {
  if (v === 0) return "0";
  return Math.abs(v) >= 0.1 ? String(Math.round(v * 100) / 100) : String(Number(v.toPrecision(3)));
}

// --- Constants: the invented town and its map ---------------------------------
// East/north offsets from the map centre are in kilometres; the map is a local
// equirectangular projection, so 1 km is the same length east-west and north-south.
const CENTER_LAT = 42.135;
const CENTER_LON = -101.9;
const WIDTH_KM = 13;
const HEIGHT_KM = 7;
const KM_PER_DEG_LAT = 111.195;
const KM_PER_DEG_LON = KM_PER_DEG_LAT * Math.cos((CENTER_LAT * Math.PI) / 180);
const LON_MIN = CENTER_LON - WIDTH_KM / 2 / KM_PER_DEG_LON;
const LON_MAX = CENTER_LON + WIDTH_KM / 2 / KM_PER_DEG_LON;
const LAT_MIN = CENTER_LAT - HEIGHT_KM / 2 / KM_PER_DEG_LAT;
const LAT_MAX = CENTER_LAT + HEIGHT_KM / 2 / KM_PER_DEG_LAT;
const lonOf = (east) => CENTER_LON + east / KM_PER_DEG_LON;
const latOf = (north) => CENTER_LAT + north / KM_PER_DEG_LAT;

const INCIDENTS = 900;
const SPREAD_KM = 0.5; // spread of each hot spot
const BANDWIDTH_KM = 0.3; // smoothing of the density layer
const HOTSPOTS = [
  { name: "Old Town (42 %)", share: 0.42, east: -3.3, north: 1.2 },
  { name: "Station Quarter", share: 0.26, east: 1.0, north: 1.5 },
  { name: "Riverside", share: 0.18, east: -1.2, north: -1.7 },
  { name: "University Hill", share: 0.14, east: 3.2, north: -1.6 },
];
const RIVER_WIDTH_KM = 0.3;
const RIVER = Array.from({ length: 131 }, (_, i) => {
  const east = -WIDTH_KM / 2 + i * 0.1;
  return [east, -0.6 + 0.6 * Math.sin(east / 2.2)];
});
const RING_ROAD = Array.from({ length: 121 }, (_, i) => {
  const a = (i / 120) * 2 * Math.PI;
  const r = 1 + 0.05 * Math.sin(3 * a + 0.5);
  return [-0.2 + 5.0 * r * Math.cos(a), 2.6 * r * Math.sin(a)];
});

// Columns: set these to your data's column names
const LATITUDE = "latitude"; // role: y
const LONGITUDE = "longitude"; // role: x
const SEVERITY = "severity"; // role: weight

// Data: replace this block with your own records, one object per row
const data = [];
let cumulative = 0;
let placed = 0;
for (const h of HOTSPOTS) {
  cumulative += h.share;
  const target = Math.round(cumulative * INCIDENTS) - placed;
  for (let k = 0; k < target; ) {
    const east = h.east + gaussian() * SPREAD_KM;
    const north = h.north + gaussian() * SPREAD_KM;
    const inBox = Math.abs(east) <= WIDTH_KM / 2 && Math.abs(north) <= HEIGHT_KM / 2;
    if (!inBox || distanceToLine(east, north, RIVER) < RIVER_WIDTH_KM / 2) continue;
    data.push({ [LATITUDE]: latOf(north), [LONGITUDE]: lonOf(east), [SEVERITY]: 0.6 + rand() * 0.4 });
    k++;
  }
  placed += target;
}

// Plot: reads only data and the constants above
// --- Kernel density estimate on a fine grid (severity-weighted incidents per km²) ---
const CELL_KM = 0.04;
const GRID_W = Math.round(WIDTH_KM / CELL_KM);
const GRID_H = Math.round(HEIGHT_KM / CELL_KM);
const field = new Float32Array(GRID_W * GRID_H); // row 0 is the southern edge
const reach = Math.ceil((4 * BANDWIDTH_KM) / CELL_KM);
const norm = 1 / (2 * Math.PI * BANDWIDTH_KM ** 2);
for (const d of data) {
  const east = (d[LONGITUDE] - CENTER_LON) * KM_PER_DEG_LON;
  const north = (d[LATITUDE] - CENTER_LAT) * KM_PER_DEG_LAT;
  const ci = Math.floor((east + WIDTH_KM / 2) / CELL_KM);
  const cj = Math.floor((north + HEIGHT_KM / 2) / CELL_KM);
  for (let j = Math.max(0, cj - reach); j <= Math.min(GRID_H - 1, cj + reach); j++) {
    for (let i = Math.max(0, ci - reach); i <= Math.min(GRID_W - 1, ci + reach); i++) {
      const dx = (i + 0.5) * CELL_KM - WIDTH_KM / 2 - east;
      const dy = (j + 0.5) * CELL_KM - HEIGHT_KM / 2 - north;
      field[j * GRID_W + i] += d[SEVERITY] * norm * Math.exp(-(dx * dx + dy * dy) / (2 * BANDWIDTH_KM ** 2));
    }
  }
}
let maxDensity = 0;
for (const v of field) if (v > maxDensity) maxDensity = v;

// The density layer as one smooth image; canvas smoothing keeps it gap-free at any zoom.
const layer = document.createElement("canvas");
layer.width = GRID_W;
layer.height = GRID_H;
const layerImage = layer.getContext("2d").createImageData(GRID_W, GRID_H);
for (let j = 0; j < GRID_H; j++) {
  for (let i = 0; i < GRID_W; i++) {
    const share = field[j * GRID_W + i] / maxDensity;
    const [r, g, b] = rampAt(t.seqFields, share);
    const o = ((GRID_H - 1 - j) * GRID_W + i) * 4;
    layerImage.data.set([r, g, b, Math.round(255 * alphaAt(share))], o);
  }
}
layer.getContext("2d").putImageData(layerImage, 0, 0);

// Hover targets: a coarse grid of invisible points that carry the local density.
const HOVER_STEP_KM = 0.25;
const hoverPoints = [];
for (let east = -WIDTH_KM / 2 + HOVER_STEP_KM / 2; east < WIDTH_KM / 2; east += HOVER_STEP_KM) {
  for (let north = -HEIGHT_KM / 2 + HOVER_STEP_KM / 2; north < HEIGHT_KM / 2; north += HOVER_STEP_KM) {
    const i = Math.min(GRID_W - 1, Math.floor((east + WIDTH_KM / 2) / CELL_KM));
    const j = Math.min(GRID_H - 1, Math.floor((north + HEIGHT_KM / 2) / CELL_KM));
    hoverPoints.push({ x: lonOf(east), y: latOf(north), density: field[j * GRID_W + i] });
  }
}

// --- Basemap: streets, river and ring road, drawn in map coordinates ---------
function pathThrough(ctx, x, y, line, close) {
  line.forEach(([e, n], i) => {
    const px = x.getPixelForValue(lonOf(e));
    const py = y.getPixelForValue(latOf(n));
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  });
  if (close) ctx.closePath();
}

const basemapPlugin = {
  id: "basemap",
  beforeDatasetsDraw(chart) {
    const { ctx, scales: { x, y }, chartArea: ca } = chart;
    const pxPerKm = (x.getPixelForValue(lonOf(1)) - x.getPixelForValue(lonOf(0)));
    ctx.save();
    ctx.beginPath();
    ctx.rect(ca.left, ca.top, ca.right - ca.left, ca.bottom - ca.top);
    ctx.clip();
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    // Street grid, turned 14 degrees; every fourth street is an avenue.
    const angle = (14 * Math.PI) / 180;
    for (const turn of [0, Math.PI / 2]) {
      const dir = [Math.cos(angle + turn), Math.sin(angle + turn)];
      const nrm = [-dir[1], dir[0]];
      for (let k = -24; k <= 24; k++) {
        const s = k * 0.5;
        const line = [-20, 20].map((u) => [s * nrm[0] + u * dir[0], s * nrm[1] + u * dir[1]]);
        ctx.beginPath();
        pathThrough(ctx, x, y, line, false);
        ctx.strokeStyle = hexToRgba(t.ink, k % 4 === 0 ? 0.14 : 0.06);
        ctx.lineWidth = k % 4 === 0 ? 1.8 : 1;
        ctx.stroke();
      }
    }

    // River, then the ring road on top of it.
    ctx.beginPath();
    pathThrough(ctx, x, y, RIVER, false);
    ctx.strokeStyle = hexToRgba(t.palette[2], 0.45);
    ctx.lineWidth = RIVER_WIDTH_KM * pxPerKm;
    ctx.stroke();
    ctx.beginPath();
    pathThrough(ctx, x, y, RING_ROAD, true);
    ctx.strokeStyle = hexToRgba(t.ink, 0.5);
    ctx.lineWidth = 0.04 * pxPerKm;
    ctx.stroke();
    ctx.restore();

    // The density layer, scaled smoothly to the current view.
    ctx.save();
    ctx.beginPath();
    ctx.rect(ca.left, ca.top, ca.right - ca.left, ca.bottom - ca.top);
    ctx.clip();
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    const left = x.getPixelForValue(LON_MIN);
    const top = y.getPixelForValue(LAT_MAX);
    ctx.drawImage(layer, left, top, x.getPixelForValue(LON_MAX) - left, y.getPixelForValue(LAT_MIN) - top);
    ctx.restore();
  },
};

// Names of the hot spots, the river and the ring road, plus a 1 km scale bar.
const labelsPlugin = {
  id: "labels",
  afterDatasetsDraw(chart) {
    const { ctx, scales: { x, y }, chartArea: ca } = chart;
    const pxPerKm = x.getPixelForValue(lonOf(1)) - x.getPixelForValue(lonOf(0));
    const place = (text, east, north, font, color) => {
      const px = x.getPixelForValue(lonOf(east));
      const py = y.getPixelForValue(latOf(north));
      ctx.font = font;
      ctx.lineWidth = 5;
      ctx.strokeStyle = hexToRgba(t.pageBg, 0.85);
      ctx.strokeText(text, px, py);
      ctx.fillStyle = color;
      ctx.fillText(text, px, py);
    };
    ctx.save();
    ctx.beginPath();
    ctx.rect(ca.left, ca.top, ca.right - ca.left, ca.bottom - ca.top);
    ctx.clip();
    ctx.lineJoin = "round";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const h of HOTSPOTS) place(h.name, h.east + 0.9, h.north + 0.55, "bold 16px sans-serif", t.ink);
    place("Orr River", RIVER[3][0], RIVER[3][1] + 0.32, "italic 14px sans-serif", t.inkSoft);
    place("Ring Road", 5.0, 0.55, "italic 14px sans-serif", t.inkSoft);

    const barLeft = ca.left + 22;
    const barY = ca.bottom - 26;
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 3;
    ctx.lineCap = "butt";
    ctx.beginPath();
    ctx.moveTo(barLeft, barY);
    ctx.lineTo(barLeft + pxPerKm, barY);
    ctx.stroke();
    ctx.font = "14px sans-serif";
    ctx.textBaseline = "bottom";
    ctx.lineWidth = 5;
    ctx.strokeStyle = hexToRgba(t.pageBg, 0.85);
    ctx.strokeText("1 km", barLeft, barY - 6);
    ctx.fillStyle = t.ink;
    ctx.fillText("1 km", barLeft, barY - 6);
    ctx.restore();
  },
};

// --- Colorbar: the same ramp and opacity as the layer ------------------------
const colorbarPlugin = {
  id: "colorbar",
  afterDraw(chart) {
    const { ctx, chartArea: ca } = chart;
    const barX = ca.right + 24;
    const barW = 22;
    const barH = ca.bottom - ca.top;

    ctx.save();
    const grad = ctx.createLinearGradient(0, ca.bottom, 0, ca.top);
    for (let k = 0; k <= 40; k++) {
      const [r, g, b] = rampAt(t.seqFields, k / 40);
      grad.addColorStop(k / 40, `rgba(${r}, ${g}, ${b}, ${alphaAt(k / 40)})`);
    }
    ctx.fillStyle = grad;
    ctx.fillRect(barX, ca.top, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, ca.top, barW, barH);

    ctx.fillStyle = t.ink;
    ctx.font = "bold 15px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Incident density", barX + barW / 2 + 8, ca.top - 14);

    ctx.font = "13px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("High", barX + barW + 8, ca.top + 8);
    ctx.fillText("Low", barX + barW + 8, ca.bottom - 8);
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Axis ticks: hemisphere letters, with enough decimals for the current zoom.
const degreeTicks = (plus, minus) => (value, index, ticks) => {
  const step = ticks.length > 1 ? Math.abs(ticks[1].value - ticks[0].value) : 0.01;
  const decimals = Math.max(2, Math.ceil(-Math.log10(step) - 1e-9));
  return `${Math.abs(value).toFixed(decimals)}° ${value >= 0 ? plus : minus}`;
};

// --- Chart -------------------------------------------------------------------
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Incident density",
        data: hoverPoints,
        parsing: false,
        pointRadius: 0,
        pointHoverRadius: 7,
        backgroundColor: "transparent",
        pointHoverBackgroundColor: "transparent",
        pointHoverBorderColor: t.ink,
        pointHoverBorderWidth: 2,
      },
    ],
  },
  plugins: [basemapPlugin, labelsPlugin, colorbarPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: false },
    layout: { padding: { right: 110, top: 32, bottom: 4 } },
    plugins: {
      title: {
        display: true,
        text: "Incidents in Orrinvale, an invented town · heatmap-geographic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: {
        displayColors: false,
        callbacks: {
          title: (items) => {
            const { x, y } = items[0].raw;
            return `${roundForDisplay(Math.abs(y))}° ${y >= 0 ? "N" : "S"}, ${roundForDisplay(Math.abs(x))}° ${x >= 0 ? "E" : "W"}`;
          },
          label: (item) =>
            `${item.dataset.label}: ${roundForDisplay(item.raw.density)} incidents/km² (severity-weighted)`,
        },
      },
    },
    scales: {
      x: {
        min: LON_MIN,
        max: LON_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 }, includeBounds: false, callback: degreeTicks("E", "W") },
        grid: { color: t.grid },
        title: { display: true, text: "Longitude", color: t.ink, font: { size: 16 } },
      },
      y: {
        min: LAT_MIN,
        max: LAT_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 }, includeBounds: false, callback: degreeTicks("N", "S") },
        grid: { color: t.grid },
        title: { display: true, text: "Latitude", color: t.ink, font: { size: 16 } },
      },
    },
  },
});

// Make the plot area exactly WIDTH_KM by HEIGHT_KM in proportion, so 1 km is as long
// east-west as north-south; the surplus goes into padding, not into a stretched map.
for (let pass = 0; pass < 3; pass++) {
  const ca = chart.chartArea;
  const surplus = ca.right - ca.left - ((ca.bottom - ca.top) * WIDTH_KM) / HEIGHT_KM;
  if (Math.abs(surplus) < 0.5) break;
  const padding = chart.options.layout.padding;
  if (surplus > 0) padding.right += surplus;
  else padding.top += -surplus * (HEIGHT_KM / WIDTH_KM);
  chart.update("none");
}

// --- Zoom & pan (native wheel/drag, no external plugin) ---------------------
// The view keeps the map's proportions and never leaves the mapped area.
function setView(centerLon, centerLat, fraction) {
  const { x: xScale, y: yScale } = chart.scales;
  const halfLon = ((LON_MAX - LON_MIN) * fraction) / 2;
  const halfLat = ((LAT_MAX - LAT_MIN) * fraction) / 2;
  const cLon = Math.min(LON_MAX - halfLon, Math.max(LON_MIN + halfLon, centerLon));
  const cLat = Math.min(LAT_MAX - halfLat, Math.max(LAT_MIN + halfLat, centerLat));
  xScale.options.min = cLon - halfLon;
  xScale.options.max = cLon + halfLon;
  yScale.options.min = cLat - halfLat;
  yScale.options.max = cLat + halfLat;
  chart.update("none");
}
const viewFraction = () => (chart.scales.x.max - chart.scales.x.min) / (LON_MAX - LON_MIN);

canvas.style.cursor = "grab";
let isPanning = false;
let lastX = 0;
let lastY = 0;
canvas.addEventListener("mousedown", (evt) => {
  isPanning = true;
  lastX = evt.offsetX;
  lastY = evt.offsetY;
  canvas.style.cursor = "grabbing";
});
canvas.addEventListener("mousemove", (evt) => {
  if (!isPanning) return;
  const { x: xScale, y: yScale } = chart.scales;
  const dLon = xScale.getValueForPixel(lastX) - xScale.getValueForPixel(evt.offsetX);
  const dLat = yScale.getValueForPixel(lastY) - yScale.getValueForPixel(evt.offsetY);
  setView((xScale.min + xScale.max) / 2 + dLon, (yScale.min + yScale.max) / 2 + dLat, viewFraction());
  lastX = evt.offsetX;
  lastY = evt.offsetY;
});
["mouseup", "mouseleave"].forEach((evtName) =>
  canvas.addEventListener(evtName, () => {
    isPanning = false;
    canvas.style.cursor = "grab";
  }),
);
canvas.addEventListener(
  "wheel",
  (evt) => {
    evt.preventDefault();
    const { x: xScale, y: yScale } = chart.scales;
    const current = viewFraction();
    const next = Math.min(1, Math.max(0.03, current * (evt.deltaY < 0 ? 0.9 : 1.1)));
    const cursorLon = xScale.getValueForPixel(evt.offsetX);
    const cursorLat = yScale.getValueForPixel(evt.offsetY);
    const ratio = next / current;
    setView(
      cursorLon + ((xScale.min + xScale.max) / 2 - cursorLon) * ratio,
      cursorLat + ((yScale.min + yScale.max) / 2 - cursorLat) * ratio,
      next,
    );
  },
  { passive: false },
);
