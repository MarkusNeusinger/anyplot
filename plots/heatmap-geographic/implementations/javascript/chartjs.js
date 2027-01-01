// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-23

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LATITUDE = "Latitude (° N)"; // role: latitude
const LONGITUDE = "Longitude (° E)"; // role: longitude
const SEVERITY = "Severity"; // role: value

// Constants: the mapped window, 1 km equal east-west and north-south
const CENTER_LAT = 42.135;
const CENTER_LON = -101.9;
const WIDTH_KM = 13;
const HEIGHT_KM = 7;
const KM_PER_DEG_LAT = 111.2;
const KM_PER_DEG_LON = KM_PER_DEG_LAT * Math.cos((CENTER_LAT * Math.PI) / 180);
const CELL_KM = 0.05; // one scatter point per cell of this size
const BANDWIDTH_KM = 0.3; // smoothing of the density
const SPREAD_KM = 0.5; // spread of each hot spot
const MIN_OPACITY = 0.01; // no cell below this opacity

// Invented town Orrinvale, positions in km east (x) and north (y) of the window center
const RIVER = [[-6.8, -2.3], [-4.5, -2.7], [-2.2, -3.0], [0.2, -2.8], [2.5, -3.1], [4.8, -2.8], [6.8, -3.3]];
const RIVER_HALF_WIDTH_KM = 0.1;
const RING_ROAD = Array.from({ length: 73 }, (_, i) => [
  4.6 * Math.cos((i * 2 * Math.PI) / 72),
  2.3 * Math.sin((i * 2 * Math.PI) / 72),
]);
const STREETS = [
  [[-6.5, 0.4], [-3, 1.0], [-1.2, 1.3], [1.5, 1.0], [3.2, 0.9], [6.5, 1.4]],
  [[-1.0, 3.5], [-1.3, 1.7], [-0.9, -1.0], [0.4, -2.85]],
  [[3.0, 3.5], [3.2, 1.3], [3.5, -1.0], [3.8, -2.95]],
  [[-5.0, 3.5], [-5.0, 0.2], [-4.6, -2.6]],
  [[-6.5, -1.2], [-2.5, -1.6], [0.6, -1.8], [4.0, -1.2], [6.5, -1.8]],
  [[-2.4, 1.0], [0.0, 1.1]],
  [[-2.2, 2.2], [-0.2, 2.4]],
  [[-1.9, 0.5], [-1.7, 2.7]],
  [[2.2, 2.0], [4.4, 1.9]],
  [[2.4, 0.2], [4.6, 0.0]],
];
const HOT_SPOTS = [
  { name: "Old Town", x: -1.2, y: 1.7, share: 0.42, labelAt: [-1.2, 2.75] },
  { name: "Station Quarter", x: 3.2, y: 1.3, share: 0.24, labelAt: [3.2, 2.35] },
  { name: "Riverside", x: 0.6, y: -1.8, share: 0.2, labelAt: [0.6, -0.85] },
  { name: "University Hill", x: -5.0, y: 0.2, share: 0.14, labelAt: [-5.0, 1.15] },
];

const lonOfKm = (x) => CENTER_LON + x / KM_PER_DEG_LON;
const latOfKm = (y) => CENTER_LAT + y / KM_PER_DEG_LAT;

// Deterministic 32-bit LCG; every product stays below 2^53
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Distance from point p to the polyline, in km
function distanceToLine(p, line) {
  let best = Infinity;
  for (let i = 1; i < line.length; i++) {
    const [ax, ay] = line[i - 1];
    const [bx, by] = line[i];
    const len2 = (bx - ax) ** 2 + (by - ay) ** 2;
    const u = Math.min(1, Math.max(0, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / len2));
    best = Math.min(best, Math.hypot(p[0] - (ax + u * (bx - ax)), p[1] - (ay + u * (by - ay))));
  }
  return best;
}

// Data: replace this block with your own records, one object per row
// (for example latitude, longitude and a weight per incident)
const data = [];
const rand = makeLcg(42);
const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
while (data.length < 900) {
  const pick = rand();
  let acc = 0;
  const spot = HOT_SPOTS.find((h) => pick <= (acc += h.share)) ?? HOT_SPOTS[HOT_SPOTS.length - 1];
  const p = [spot.x + gaussian() * SPREAD_KM, spot.y + gaussian() * SPREAD_KM];
  if (Math.abs(p[0]) > WIDTH_KM / 2 || Math.abs(p[1]) > HEIGHT_KM / 2) continue;
  if (distanceToLine(p, RIVER) < RIVER_HALF_WIDTH_KM) continue; // nothing happens in the river
  data.push({
    [LATITUDE]: +latOfKm(p[1]).toFixed(5),
    [LONGITUDE]: +lonOfKm(p[0]).toFixed(5),
    [SEVERITY]: +(0.6 + 0.4 * rand()).toFixed(3),
  });
}

// Plot: kernel density on a 0.05 km grid, one scatter point per cell
const incidents = data.map((d) => ({
  x: (d[LONGITUDE] - CENTER_LON) * KM_PER_DEG_LON,
  y: (d[LATITUDE] - CENTER_LAT) * KM_PER_DEG_LAT,
  w: d[SEVERITY],
}));
const NX = Math.round(WIDTH_KM / CELL_KM);
const NY = Math.round(HEIGHT_KM / CELL_KM);
const norm = 1 / (2 * Math.PI * BANDWIDTH_KM ** 2);
const cutoff2 = (4 * BANDWIDTH_KM) ** 2;
const grid = [];
let maxDensity = 0;
for (let i = 0; i < NX; i++) {
  for (let j = 0; j < NY; j++) {
    const x = -WIDTH_KM / 2 + (i + 0.5) * CELL_KM;
    const y = -HEIGHT_KM / 2 + (j + 0.5) * CELL_KM;
    let density = 0;
    for (const p of incidents) {
      const r2 = (p.x - x) ** 2 + (p.y - y) ** 2;
      if (r2 < cutoff2) density += p.w * Math.exp(-r2 / (2 * BANDWIDTH_KM ** 2));
    }
    density *= norm;
    maxDensity = Math.max(maxDensity, density);
    grid.push({ x, y, density });
  }
}

// Imprint sequential ramp (fields stops), mixed with the page color by an opacity rising from zero
const rgbOf = (hex) => [0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16));
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const [a, b] = [rgbOf(c0), rgbOf(c1)];
  return a.map((c, k) => c + (b[k] - c) * f);
};
const opacityOf = (f) => Math.min(1, f) ** 0.6;
const mixedColor = (f) => {
  const a = opacityOf(f);
  const page = rgbOf(t.pageBg);
  const [r, g, b] = rampAt(t.seqFields, f).map((c, k) => Math.round(page[k] * (1 - a) + c * a));
  return `rgb(${r}, ${g}, ${b})`;
};

// Columns run west to east, because with parsing off Chart.js expects points sorted by x
const cells = grid
  .map((c) => ({ ...c, f: c.density / maxDensity }))
  .filter((c) => opacityOf(c.f) >= MIN_OPACITY)
  .map((c) => ({ x: lonOfKm(c.x), y: latOfKm(c.y), density: c.density, f: c.f }));

// Side of a cell on screen from the present scale: radius = cell width in px / sqrt(2) + 0.5
const cellRadius = (ctx) => {
  const sx = ctx.chart.scales.x;
  const cellPx = Math.abs(sx.getPixelForValue(CENTER_LON + CELL_KM / KM_PER_DEG_LON) - sx.getPixelForValue(CENTER_LON));
  return cellPx / Math.SQRT2 + 0.5;
};

// Basemap of river, ring road and streets, drawn above the cells and moving with the map
const basemapPlugin = {
  id: "basemap",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea: ca } = chart;
    const px = ([kx, ky]) => [scales.x.getPixelForValue(lonOfKm(kx)), scales.y.getPixelForValue(latOfKm(ky))];
    const kmPx = Math.abs(scales.x.getPixelForValue(lonOfKm(1)) - scales.x.getPixelForValue(lonOfKm(0)));
    const trace = (line) => {
      ctx.beginPath();
      line.map(px).forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
    };
    ctx.save();
    ctx.beginPath();
    ctx.rect(ca.left, ca.top, ca.width, ca.height);
    ctx.clip();
    ctx.lineJoin = "round";
    ctx.lineCap = "round";

    ctx.strokeStyle = t.inkSoft;
    ctx.globalAlpha = 0.45;
    ctx.lineWidth = 1.5;
    STREETS.forEach((s) => {
      trace(s);
      ctx.stroke();
    });
    ctx.lineWidth = 4;
    trace(RING_ROAD);
    ctx.stroke();

    ctx.globalAlpha = 0.65;
    ctx.strokeStyle = t.palette[2];
    ctx.lineWidth = 2 * RIVER_HALF_WIDTH_KM * kmPx;
    trace(RIVER);
    ctx.stroke();

    ctx.globalAlpha = 1;
    ctx.font = "bold 17px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineWidth = 5;
    ctx.strokeStyle = t.pageBg;
    ctx.fillStyle = t.ink;
    HOT_SPOTS.forEach((h) => {
      const [x, y] = px(h.labelAt);
      ctx.strokeText(h.name, x, y);
      ctx.fillText(h.name, x, y);
    });
    ctx.restore();
  },
};

// Color bar: the same mixed colors the cells use, from Low to High
const colorbarPlugin = {
  id: "colorbar",
  afterDraw(chart) {
    const { ctx, chartArea: ca } = chart;
    const barX = ca.right + 24;
    const barW = 22;
    ctx.save();
    const grad = ctx.createLinearGradient(0, ca.bottom, 0, ca.top);
    for (let k = 0; k <= 48; k++) grad.addColorStop(k / 48, mixedColor(k / 48));
    ctx.fillStyle = grad;
    ctx.fillRect(barX, ca.top, barW, ca.height);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, ca.top, barW, ca.height);

    ctx.fillStyle = t.ink;
    ctx.font = "bold 15px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Incident density", barX + barW / 2, ca.top - 14);

    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("High", barX + barW + 8, ca.top + 8);
    ctx.fillText("Low", barX + barW + 8, ca.bottom - 8);
    ctx.restore();
  },
};

// Axis numbers only at round, evenly spaced values (0.02° of longitude, 0.01° of latitude)
const roundTicks = (step) => (scale) => {
  let s = step;
  const at = (d) => {
    const ticks = [];
    for (let k = Math.ceil(scale.min / d - 1e-9); k * d <= scale.max + 1e-9; k++) ticks.push({ value: +(k * d).toFixed(6) });
    return ticks;
  };
  while (at(s).length < 3) s /= 2;
  scale.ticks = at(s);
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Incident density",
        data: cells,
        parsing: false,
        normalized: true,
        pointStyle: "rect",
        pointRadius: cellRadius,
        pointHoverRadius: cellRadius,
        pointBorderWidth: 0,
        pointHoverBorderWidth: 0,
        borderWidth: 0,
        pointBackgroundColor: cells.map((c) => mixedColor(c.f)),
        pointHoverBackgroundColor: cells.map((c) => mixedColor(c.f)),
      },
    ],
  },
  plugins: [basemapPlugin, colorbarPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 110, top: 32, bottom: 4 } },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "Incidents in Orrinvale, an invented town · heatmap-geographic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        displayColors: false,
        titleFont: { size: 15 },
        bodyFont: { size: 14 },
        callbacks: {
          title: (items) => `${items[0].raw.y.toFixed(2)}° N, ${Math.abs(items[0].raw.x).toFixed(2)}° W`,
          label: (item) => `Incident density: ${item.raw.density.toFixed(1)} incidents/km² (severity-weighted)`,
        },
      },
    },
    scales: {
      x: {
        min: lonOfKm(-WIDTH_KM / 2),
        max: lonOfKm(WIDTH_KM / 2),
        afterBuildTicks: roundTicks(0.02),
        ticks: { includeBounds: false, color: t.inkSoft, font: { size: 14 }, callback: (v) => `${Math.abs(v).toFixed(2)}° W` },
        grid: { display: false },
        title: { display: true, text: "Longitude", color: t.ink, font: { size: 16 } },
      },
      y: {
        min: latOfKm(-HEIGHT_KM / 2),
        max: latOfKm(HEIGHT_KM / 2),
        afterBuildTicks: roundTicks(0.01),
        ticks: { includeBounds: false, color: t.inkSoft, font: { size: 14 }, callback: (v) => `${v.toFixed(2)}° N` },
        grid: { display: false },
        title: { display: true, text: "Latitude", color: t.ink, font: { size: 16 } },
      },
    },
  },
});

// Make 1 km equally long both ways: pad the plot area to the 13 by 7 km proportions, filling the canvas
const { chartArea: area } = chart;
const wantRatio = WIDTH_KM / HEIGHT_KM;
const padding = { ...chart.options.layout.padding };
if (area.width / area.height > wantRatio) {
  const extra = (area.width - area.height * wantRatio) / 2;
  padding.left = extra;
  padding.right += extra;
} else {
  const extra = (area.height - area.width / wantRatio) / 2;
  padding.top += extra;
  padding.bottom += extra;
}
chart.options.layout.padding = padding;
chart.update("none");

// --- Zoom & pan (native wheel/drag, no external plugin) ---------------------
// Both axes move by the same share, so 1 km stays equal both ways.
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
  xScale.options.min += dLon;
  xScale.options.max += dLon;
  yScale.options.min += dLat;
  yScale.options.max += dLat;
  lastX = evt.offsetX;
  lastY = evt.offsetY;
  chart.update("none");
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
    const zoomFactor = evt.deltaY < 0 ? 0.9 : 1.1;
    const cursorLon = xScale.getValueForPixel(evt.offsetX);
    const cursorLat = yScale.getValueForPixel(evt.offsetY);
    xScale.options.min = cursorLon + (xScale.min - cursorLon) * zoomFactor;
    xScale.options.max = cursorLon + (xScale.max - cursorLon) * zoomFactor;
    yScale.options.min = cursorLat + (yScale.min - cursorLat) * zoomFactor;
    yScale.options.max = cursorLat + (yScale.max - cursorLat) * zoomFactor;
    chart.update("none");
  },
  { passive: false },
);
