// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-23

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LONGITUDE = "Longitude"; // role: longitude
const LATITUDE = "Latitude"; // role: latitude
const VALUE = "Severity"; // role: value

// Constants
const COLS = 96; // density grid columns
const ROWS = 54; // density grid rows
const BANDWIDTH_DIV = 22; // kernel bandwidth = extent / this
const DENSITY_FLOOR = 0.05; // cells below this share of the peak stay empty

// Data: replace this block with your own records, one object per row,
// for example the incident reports exported from a city portal
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  const hotspots = [
    { lon: -122.409, lat: 37.785, weight: 0.36, sLon: 0.0055, sLat: 0.0042 }, // downtown core
    { lon: -122.399, lat: 37.795, weight: 0.22, sLon: 0.0045, sLat: 0.0035 }, // financial district
    { lon: -122.425, lat: 37.777, weight: 0.24, sLon: 0.0065, sLat: 0.0045 }, // tenderloin
    { lon: -122.398, lat: 37.772, weight: 0.18, sLon: 0.0055, sLat: 0.004 }, // transit hub
  ];
  const rows = [];
  for (let i = 0; i < 1200; i++) {
    const r = rand();
    let acc = 0;
    let h = hotspots[hotspots.length - 1];
    for (const c of hotspots) {
      acc += c.weight;
      if (r <= acc) {
        h = c;
        break;
      }
    }
    rows.push({
      [LONGITUDE]: h.lon + gaussian() * h.sLon,
      [LATITUDE]: h.lat + gaussian() * h.sLat,
      [VALUE]: 0.6 + rand() * 0.4,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const lons = data.map((d) => d[LONGITUDE]);
const lats = data.map((d) => d[LATITUDE]);
const lonSpan = Math.max(...lons) - Math.min(...lons);
const latSpan = Math.max(...lats) - Math.min(...lats);
const LON_MIN = Math.min(...lons) - lonSpan * 0.18;
const LON_MAX = Math.max(...lons) + lonSpan * 0.18;
const LAT_MIN = Math.min(...lats) - latSpan * 0.18;
const LAT_MAX = Math.max(...lats) + latSpan * 0.18;

// Kernel density estimate on a regular grid
const bwLon = (LON_MAX - LON_MIN) / BANDWIDTH_DIV;
const bwLat = (LAT_MAX - LAT_MIN) / BANDWIDTH_DIV;
const cells = [];
let maxDensity = 0;
for (let cy = 0; cy < ROWS; cy++) {
  for (let cx = 0; cx < COLS; cx++) {
    const lon = LON_MIN + (cx + 0.5) * ((LON_MAX - LON_MIN) / COLS);
    const lat = LAT_MIN + (cy + 0.5) * ((LAT_MAX - LAT_MIN) / ROWS);
    let density = 0;
    for (const p of data) {
      const dx = (p[LONGITUDE] - lon) / bwLon;
      const dy = (p[LATITUDE] - lat) / bwLat;
      density += (p[VALUE] ?? 1) * Math.exp(-0.5 * (dx * dx + dy * dy));
    }
    if (density > maxDensity) maxDensity = density;
    cells.push({ x: lon, y: lat, d: density });
  }
}
const points = cells.map((c) => ({ x: c.x, y: c.y, d: c.d / maxDensity })).filter((c) => c.d > DENSITY_FLOOR);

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
function densityColor(f, alpha) {
  const [r, g, b] = rampAt(t.seqFields, f);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Schematic street map around the hot spots: [lon, lat] polylines.
const STREETS = [
  { name: "Market St", at: 0.3, path: [[-122.3935, 37.7945], [-122.435, 37.7625]] },
  { name: "Mission St", at: 0.42, path: [[-122.3935, 37.7905], [-122.435, 37.7585]] },
  { name: "Geary St", at: 0.28, path: [[-122.435, 37.7875], [-122.399, 37.7875]] },
  { name: "Van Ness Ave", at: 0.62, path: [[-122.4215, 37.768], [-122.4215, 37.812]] },
  { name: "Columbus Ave", at: 0.5, path: [[-122.4035, 37.7955], [-122.415, 37.8055]] },
];
// Bay shoreline, east of the downtown hot spots; the water lies to its right.
const SHORE = [
  [-122.372, 37.73],
  [-122.38, 37.745],
  [-122.386, 37.758],
  [-122.386, 37.77],
  [-122.3875, 37.781],
  [-122.389, 37.79],
  [-122.392, 37.797],
  [-122.402, 37.806],
  [-122.41, 37.815],
];

const basemapPlugin = {
  id: "basemap",
  beforeDatasetsDraw(chart) {
    const {
      ctx,
      scales: { x, y },
      chartArea: ca,
    } = chart;
    const px = ([lon, lat]) => [x.getPixelForValue(lon), y.getPixelForValue(lat)];
    ctx.save();
    ctx.beginPath();
    ctx.rect(ca.left, ca.top, ca.right - ca.left, ca.bottom - ca.top);
    ctx.clip();

    // water
    const shore = SHORE.map(px);
    ctx.beginPath();
    shore.forEach(([sx, sy], i) => (i === 0 ? ctx.moveTo(sx, sy) : ctx.lineTo(sx, sy)));
    ctx.lineTo(ca.right + 5, shore[shore.length - 1][1]);
    ctx.lineTo(ca.right + 5, shore[0][1]);
    ctx.closePath();
    ctx.fillStyle = hexToRgba(t.palette[2], 0.16);
    ctx.fill();
    ctx.strokeStyle = hexToRgba(t.ink, 0.45);
    ctx.lineWidth = 2;
    ctx.beginPath();
    shore.forEach(([sx, sy], i) => (i === 0 ? ctx.moveTo(sx, sy) : ctx.lineTo(sx, sy)));
    ctx.stroke();

    // streets
    ctx.lineCap = "round";
    ctx.strokeStyle = hexToRgba(t.ink, 0.38);
    ctx.lineWidth = 2.5;
    for (const s of STREETS) {
      const [a, b] = s.path.map(px);
      ctx.beginPath();
      ctx.moveTo(...a);
      ctx.lineTo(...b);
      ctx.stroke();
    }

    // labels
    ctx.font = "italic 14px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillStyle = hexToRgba(t.inkSoft, 0.95);
    for (const s of STREETS) {
      const [a, b] = s.path.map(px);
      let ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
      if (ang > Math.PI / 2 || ang < -Math.PI / 2) ang += Math.PI;
      ctx.save();
      ctx.translate(a[0] + (b[0] - a[0]) * s.at, a[1] + (b[1] - a[1]) * s.at);
      ctx.rotate(ang);
      ctx.fillText(s.name, 0, -5);
      ctx.restore();
    }
    ctx.textBaseline = "middle";
    ctx.font = "italic 16px sans-serif";
    const [wx, wy] = px([-122.3785, 37.7905]);
    ctx.fillText("San Francisco Bay", wx, wy);
    ctx.restore();
  },
};

// Density colorbar drawn beside the plot area
const colorbarPlugin = {
  id: "colorbar",
  afterDraw(chart) {
    const { ctx, chartArea: ca } = chart;
    const barX = ca.right + 24;
    const barW = 22;
    const barH = ca.bottom - ca.top;

    ctx.save();
    const grad = ctx.createLinearGradient(0, ca.bottom, 0, ca.top);
    for (const [pos, hex] of t.seqFields) grad.addColorStop(pos, hex);
    ctx.fillStyle = grad;
    ctx.fillRect(barX, ca.top, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, ca.top, barW, barH);

    ctx.fillStyle = t.ink;
    ctx.font = "bold 15px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Density", barX + barW / 2, ca.top - 14);

    const TICK_INSET = 10;
    ctx.font = "13px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.strokeStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const { f, label } of [
      { f: 1, label: "High" },
      { f: 0.5, label: "Medium" },
      { f: 0, label: "Low" },
    ]) {
      const ty = ca.bottom - TICK_INSET - f * (barH - 2 * TICK_INSET);
      ctx.beginPath();
      ctx.moveTo(barX + barW, ty);
      ctx.lineTo(barX + barW + 5, ty);
      ctx.stroke();
      ctx.fillText(label, barX + barW + 8, ty);
    }
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Square cells sized to the grid pitch in pixels, so neighbours touch and the
// layer reads as one continuous surface (also after zooming). Chart.js reads a
// bubble's radius from its parsed value, so it is set once the layout is known.
const cellsPlugin = {
  id: "cellSize",
  afterLayout(chart) {
    const { x, y } = chart.scales;
    const pitchX = Math.abs(x.getPixelForValue(LON_MIN + (LON_MAX - LON_MIN) / COLS) - x.getPixelForValue(LON_MIN));
    const pitchY = Math.abs(y.getPixelForValue(LAT_MIN + (LAT_MAX - LAT_MIN) / ROWS) - y.getPixelForValue(LAT_MIN));
    const radius = (Math.max(pitchX, pitchY) * 1.0) / Math.SQRT2;
    for (const parsed of chart.getDatasetMeta(0)._parsed) parsed._custom = radius;
  },
};

const chart = new Chart(canvas, {
  type: "bubble",
  data: {
    datasets: [
      {
        label: "Incident density",
        data: points.map((p) => ({ x: p.x, y: p.y })),
        pointStyle: "rect",
        backgroundColor: points.map((p) => densityColor(p.d, 0.3 + 0.55 * Math.sqrt(p.d))),
        borderWidth: 0,
      },
    ],
  },
  plugins: [cellsPlugin, basemapPlugin, colorbarPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 110, top: 32, bottom: 4 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-geographic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        min: LON_MIN,
        max: LON_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${Number(v).toFixed(2)}°` },
        grid: { color: t.grid },
        title: { display: true, text: LONGITUDE, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: LAT_MIN,
        max: LAT_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${Number(v).toFixed(3)}°` },
        grid: { color: t.grid },
        title: { display: true, text: LATITUDE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});

// Zoom & pan: native wheel/drag on the linear scales (chartjs-plugin-zoom is
// not installed in this runtime).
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
