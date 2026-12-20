// anyplot.ai
// map-tile-background: Map with Tile Background
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-20

const t = window.ANYPLOT_TOKENS;
const isLight = window.ANYPLOT_THEME === "light";

// Constants: a stylized Australian outline (lon/lat) that only picks land or sea
// shading for the basemap tiles; it is context, not a data series.
const AUSTRALIA = [
  [122.9, -16.4], [126, -14], [129.5, -14.8], [132, -11.5], [136, -12.2],
  [135.5, -14.7], [137, -16], [139.5, -17.5], [141.7, -15], [141.5, -12.5],
  [142.5, -10.7], [143.8, -14.5], [145.5, -15], [146.3, -19], [149, -21],
  [150.8, -23.5], [153.2, -25.5], [153.6, -28.5], [152.5, -32], [151.2, -34],
  [150, -37.5], [146.5, -39], [144, -38.5], [141, -38.2], [139.7, -36],
  [138, -35.7], [137.5, -33.5], [135.5, -34.7], [134, -32.8], [131, -31.5],
  [126, -32.3], [123.5, -33.9], [120, -34], [117.5, -35.1], [115, -34.3],
  [115, -31], [113.5, -26], [114.2, -22], [117, -20.5], [121, -19], [122.2, -18],
];
const TASMANIA = [[144.7, -40.7], [148.3, -40.9], [148.3, -42.3], [147, -43.6], [145.9, -43.4], [144.7, -41.2]];
const TILE_COLUMNS = 40;

// Columns: set these to your data's column names
const SITE = "Wind farm"; // role: label
const LAT = "Latitude"; // role: lat
const LON = "Longitude"; // role: lon
const CAPACITY = "Capacity (MW)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [SITE]: "Collgar", [LAT]: -31.5, [LON]: 117.6, [CAPACITY]: 206 },
  { [SITE]: "Yandin", [LAT]: -30.2, [LON]: 115.9, [CAPACITY]: 214 },
  { [SITE]: "Hornsdale", [LAT]: -33.1, [LON]: 138.5, [CAPACITY]: 315 },
  { [SITE]: "Macarthur", [LAT]: -38.05, [LON]: 142.1, [CAPACITY]: 420 },
  { [SITE]: "Murra Warra", [LAT]: -36.4, [LON]: 142.0, [CAPACITY]: 429 },
  { [SITE]: "Boco Rock", [LAT]: -36.9, [LON]: 149.3, [CAPACITY]: 113 },
  { [SITE]: "Sapphire", [LAT]: -29.4, [LON]: 151.3, [CAPACITY]: 270 },
  { [SITE]: "Coopers Gap", [LAT]: -26.8, [LON]: 151.3, [CAPACITY]: 453 },
  { [SITE]: "Mt Emerald", [LAT]: -17.1, [LON]: 145.3, [CAPACITY]: 180 },
  { [SITE]: "Musselroe", [LAT]: -40.8, [LON]: 147.9, [CAPACITY]: 168 },
];

// Plot: reads only data and the constants above
const values = data.map((d) => d[CAPACITY]);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);
const radiusFor = (v) => 10 + (maxValue > minValue ? ((v - minValue) / (maxValue - minValue)) * 22 : 0.5 * 22);

// View fitted to the data bounds, with room on the right for the labels
const lons = data.map((d) => d[LON]);
const lats = data.map((d) => d[LAT]);
const lonSpan = Math.max(...lons) - Math.min(...lons);
const latSpan = Math.max(...lats) - Math.min(...lats);
const viewBounds = {
  xMin: Math.min(...lons) - 0.12 * lonSpan,
  xMax: Math.max(...lons) + 0.3 * lonSpan,
  yMin: Math.min(...lats) - 0.1 * latSpan,
  yMax: Math.max(...lats) + 0.1 * latSpan,
};

const pointInPolygon = (lon, lat, polygon) => {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [xi, yi] = polygon[i];
    const [xj, yj] = polygon[j];
    if (yi > lat !== yj > lat && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
const isLand = (lon, lat) => pointInPolygon(lon, lat, AUSTRALIA) || pointInPolygon(lon, lat, TASMANIA);

// Chart.js has no raster tile layer and the offline harness cannot fetch
// provider tiles, so this plugin paints a stylized tile grid through the
// chart's own scales: land and sea tiles shaded differently, plus a coastline.
const tileBasemapPlugin = {
  id: "tileBasemap",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const tileSize = chartArea.width / TILE_COLUMNS;
    const rows = Math.ceil(chartArea.height / tileSize);
    const landFill = isLight ? "rgba(107, 106, 99, 0.14)" : "rgba(168, 167, 159, 0.14)";
    const landFillAlt = isLight ? "rgba(107, 106, 99, 0.17)" : "rgba(168, 167, 159, 0.17)";
    const seaFill = isLight ? "rgba(68, 103, 163, 0.07)" : "rgba(68, 103, 163, 0.10)";
    const seaFillAlt = isLight ? "rgba(68, 103, 163, 0.09)" : "rgba(68, 103, 163, 0.13)";
    const tileSeam = isLight ? "rgba(26, 26, 23, 0.05)" : "rgba(250, 248, 241, 0.05)";
    const coastlineStroke = isLight ? "rgba(26, 26, 23, 0.28)" : "rgba(250, 248, 241, 0.28)";

    ctx.save();
    ctx.beginPath();
    ctx.rect(chartArea.left, chartArea.top, chartArea.width, chartArea.height);
    ctx.clip();
    ctx.strokeStyle = tileSeam;
    ctx.lineWidth = 1;
    for (let row = 0; row < rows; row += 1) {
      for (let col = 0; col < TILE_COLUMNS; col += 1) {
        const x = chartArea.left + col * tileSize;
        const y = chartArea.top + row * tileSize;
        const w = Math.min(tileSize, chartArea.right - x);
        const h = Math.min(tileSize, chartArea.bottom - y);
        if (w <= 0 || h <= 0) continue;
        const land = isLand(scales.x.getValueForPixel(x + w / 2), scales.y.getValueForPixel(y + h / 2));
        const checker = (row + col) % 2 === 0;
        ctx.fillStyle = land ? (checker ? landFillAlt : landFill) : checker ? seaFillAlt : seaFill;
        ctx.fillRect(x, y, w, h);
        ctx.strokeRect(x, y, w, h);
      }
    }

    ctx.strokeStyle = coastlineStroke;
    ctx.lineWidth = 1.5;
    [AUSTRALIA, TASMANIA].forEach((polygon) => {
      ctx.beginPath();
      polygon.forEach(([lon, lat], idx) => {
        const px = scales.x.getPixelForValue(lon);
        const py = scales.y.getPixelForValue(lat);
        if (idx === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.closePath();
      ctx.stroke();
    });
    ctx.restore();
  },
};

// Attribution in the bottom-left corner, as a tile provider's terms would ask
const attributionPlugin = {
  id: "attribution",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("Basemap © anyplot stylized tile grid, generated offline (no live tile provider)", chartArea.left + 8, chartArea.bottom - 8);
    ctx.restore();
  },
};

// Bubble-size key: three reference capacities taken from the data
const sizeKeyPlugin = {
  id: "sizeKey",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    const refs = [minValue, (minValue + maxValue) / 2, maxValue].map((v) => Math.round(v / 10) * 10);
    const gap = 18;
    const widths = refs.map((v) => 2 * radiusFor(v));
    const boxW = widths.reduce((a, b) => a + b, 0) + gap * (refs.length + 1) + 56;
    const boxH = 2 * radiusFor(maxValue) + 64;
    const left = chartArea.left + 12;
    const top = chartArea.top + 12;
    ctx.save();
    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.fillRect(left, top, boxW, boxH);
    ctx.strokeRect(left, top, boxW, boxH);
    ctx.fillStyle = t.ink;
    ctx.font = "15px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText(CAPACITY, left + 14, top + 10);
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    let cx = left + gap + 14;
    const baseY = top + boxH - 12;
    refs.forEach((v, i) => {
      const r = radiusFor(v);
      const x = cx + r;
      ctx.beginPath();
      ctx.arc(x, baseY - 22 - r, r, 0, 2 * Math.PI);
      ctx.fillStyle = t.palette[0];
      ctx.fill();
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.fillStyle = t.inkSoft;
      ctx.font = "13px sans-serif";
      ctx.fillText(String(v), x, baseY);
      cx += widths[i] + gap;
    });
    ctx.restore();
  },
};

const labelPlugin = {
  id: "siteLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "13px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    data.forEach((d) => {
      const x = scales.x.getPixelForValue(d[LON]);
      const y = scales.y.getPixelForValue(d[LAT]);
      ctx.fillText(d[SITE], x + radiusFor(d[CAPACITY]) + 6, y);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Australian Wind Farms · map-tile-background · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

const chart = new Chart(canvas, {
  type: "bubble",
  data: {
    datasets: [
      {
        label: CAPACITY,
        data: data.map((d) => ({ x: d[LON], y: d[LAT], r: radiusFor(d[CAPACITY]) })),
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 1.5,
      },
    ],
  },
  plugins: [tileBasemapPlugin, attributionPlugin, sizeKeyPlugin, labelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 16, right: 24, bottom: 16, left: 16 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize, weight: "500" } },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx) => `${data[ctx.dataIndex][SITE]}: ${data[ctx.dataIndex][CAPACITY]} MW`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: viewBounds.xMin,
        max: viewBounds.xMax,
        title: { display: true, text: "Longitude (°E)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10, callback: (v) => `${Math.round(v)}°` },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        min: viewBounds.yMin,
        max: viewBounds.yMax,
        title: { display: true, text: "Latitude (°N)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10, callback: (v) => `${Math.round(v)}°` },
        grid: { color: t.grid },
      },
    },
  },
});

// Zoom & pan: native wheel/drag handlers on the linear scales (chartjs-plugin-zoom is not installed)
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
