// anyplot.ai
// hexbin-map-geographic: Hexagonal Binning Map
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// --- Deterministic PRNG (fixed-seed LCG + Box-Muller) -----------------------
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// --- Base map: simplified Central California coastline ----------------------
// [lat, lon] north -> south, deliberately simplified for map context (not navigational)
const COASTLINE = [
  [38.3, -123.05],
  [37.99, -122.98],
  [37.77, -122.51],
  [37.2, -122.4],
  [36.97, -122.03],
  [36.6, -121.9],
  [36.27, -121.85],
  [35.66, -121.28],
  [35.15, -120.72],
  [34.65, -120.47],
  [34.42, -119.85],
];

function coastLonAtLat(lat) {
  // north of the first vertex there is no coastline drawn: NaN keeps every comparison false
  if (lat > COASTLINE[0][0]) return NaN;
  for (let i = 0; i < COASTLINE.length - 1; i++) {
    const [latA, lonA] = COASTLINE[i];
    const [latB, lonB] = COASTLINE[i + 1];
    if (lat <= latA && lat >= latB) {
      const f = (latA - lat) / (latA - latB);
      return lonA + (lonB - lonA) * f;
    }
  }
  return COASTLINE[COASTLINE.length - 1][1];
}

// Columns: set these to your data's column names
const LAT = "Latitude (°N)"; // role: lat
const LON = "Longitude (°W)"; // role: lon
const VALUE = "Pod size (individuals)"; // role: value

// Constants
const HEX_COLUMNS = 12; // hexagons across the map width: the detail vs. aggregation knob

// Data: gray whale sightings offshore, clustered near known feeding grounds
const data = (() => {
  const rand = makeLcg(42);
  const gaussian = (mean, std) => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const box = { latMin: 34.0, latMax: 38.5, lonMin: -124.6, lonMax: -119.6 };
  const hotspots = [
    { lat: 37.85, lon: -123.55, weight: 260 }, // Cordell Bank / Farallones
    { lat: 36.78, lon: -122.25, weight: 300 }, // Monterey Bay submarine canyon
    { lat: 35.35, lon: -121.35, weight: 190 }, // offshore Big Sur / Cambria
    { lat: 34.55, lon: -120.55, weight: 160 }, // Point Conception approach
  ];
  const points = [];
  for (const spot of hotspots) {
    for (let i = 0; i < spot.weight; i++) {
      points.push({ lat: gaussian(spot.lat, 0.24), lon: gaussian(spot.lon, 0.24) });
    }
  }
  for (let i = 0; i < 45; i++) {
    points.push({
      lat: box.latMin + rand() * (box.latMax - box.latMin),
      lon: box.lonMin + rand() * (box.lonMax - box.lonMin),
    });
  }
  return points
    .filter((p) => p.lat >= box.latMin && p.lat <= box.latMax && p.lon >= box.lonMin && p.lon <= box.lonMax)
    .filter((p) => p.lon <= coastLonAtLat(p.lat) - 0.05)
    .map((p) => ({ [LAT]: p.lat, [LON]: p.lon, [VALUE]: 1 + Math.floor(rand() * 6) }));
})();

// Plot: reads only data and the constants above
// --- Map extent: the points and the base map ---------------------------------
const lats = [...data.map((d) => d[LAT]), ...COASTLINE.map(([lat]) => lat)];
const lons = [...data.map((d) => d[LON]), ...COASTLINE.map(([, lon]) => lon)];
const LAT_MIN = Math.min(...lats);
const LON_MIN = Math.min(...lons);
const LON_MAX = Math.max(...lons);
const LAT_MAX = Math.max(...lats);

// --- Hexagonal binning (pointy-top axial grid) ------------------------------
const HEX_SIZE = (LON_MAX - LON_MIN) / (HEX_COLUMNS * Math.sqrt(3)); // circumradius, degrees

function toHex(x, y) {
  const q = ((Math.sqrt(3) / 3) * x - (1 / 3) * y) / HEX_SIZE;
  const r = ((2 / 3) * y) / HEX_SIZE;
  const cy = -q - r;
  let rx = Math.round(q);
  let ry = Math.round(cy);
  let rz = Math.round(r);
  const dx = Math.abs(rx - q);
  const dy = Math.abs(ry - cy);
  const dz = Math.abs(rz - r);
  if (dx > dy && dx > dz) rx = -ry - rz;
  else if (dy > dz) ry = -rx - rz;
  else rz = -rx - ry;
  return { q: rx, r: rz };
}
function hexCenter(q, r) {
  return {
    x: HEX_SIZE * (Math.sqrt(3) * q + (Math.sqrt(3) / 2) * r),
    y: HEX_SIZE * 1.5 * r,
  };
}

const bins = new Map();
for (const d of data) {
  const { q, r } = toHex(d[LON] - LON_MIN, d[LAT] - LAT_MIN);
  const key = `${q},${r}`;
  if (!bins.has(key)) bins.set(key, { q, r, count: 0, podSum: 0 });
  const bin = bins.get(key);
  bin.count += 1;
  bin.podSum += d[VALUE];
}

const hexBins = Array.from(bins.values()).map((bin) => {
  const center = hexCenter(bin.q, bin.r);
  return {
    x: center.x + LON_MIN,
    y: center.y + LAT_MIN,
    count: bin.count,
    podSum: bin.podSum,
    podMean: bin.podSum / bin.count,
  };
});

const maxCount = Math.max(...hexBins.map((b) => b.count));

// --- Color: imprint_seq fields ramp (cells fill the map) ---------------------
// the [r, g, b] at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampRgb = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
// opaque at the low end, falling to 0.7 at the high end so the coastline shows through dense cells
const seqColor = (ratio) => `rgba(${rampRgb(t.seqFields, ratio).join(", ")}, ${1 - 0.3 * ratio})`;

// --- Hexagon marker icons (pointy-top, sized from the cell's data extent) ---
// the icon is drawn at its canvas size, so each bin's canvas is w x h pixels of one cell
function hexIcon(color, w, h) {
  const iconCanvas = document.createElement("canvas");
  iconCanvas.width = Math.ceil(w) + 2;
  iconCanvas.height = Math.ceil(h) + 2;
  const ctx = iconCanvas.getContext("2d");
  const cx = iconCanvas.width / 2;
  const cy = iconCanvas.height / 2;
  const corners = [
    [0, -h / 2],
    [w / 2, -h / 4],
    [w / 2, h / 4],
    [0, h / 2],
    [-w / 2, h / 4],
    [-w / 2, -h / 4],
  ];
  ctx.beginPath();
  corners.forEach(([dx, dy], i) => {
    if (i === 0) ctx.moveTo(cx + dx, cy + dy);
    else ctx.lineTo(cx + dx, cy + dy);
  });
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();
  ctx.lineWidth = 1.75;
  ctx.lineJoin = "round";
  ctx.strokeStyle = t.pageBg;
  ctx.stroke();
  return iconCanvas;
}

const peakBin = hexBins.find((b) => b.count === maxCount);
// peak callout ink: the dark page color on a light cell, the light page color on a dark one (cell judged as drawn: top stop at 0.7 alpha over the page)
const hexRgb = (hex) => [0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16));
const [pr, pg, pb] = rampRgb(t.seqFields, 1).map((c, k) => 0.7 * c + 0.3 * hexRgb(t.pageBg)[k]);
const peakInk = 0.299 * pr + 0.587 * pg + 0.114 * pb > 128 ? "#1A1A17" : "#FAF8F1";

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugin: sequential color-scale legend ---------------------------
const colorbarPlugin = {
  id: "imprintColorbar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barW = 26;
    const barH = 190;
    const x = chartArea.right - barW - 90;
    const y = chartArea.top + 60;

    ctx.save();
    const gradient = ctx.createLinearGradient(0, y, 0, y + barH);
    for (let i = 0; i <= 10; i++) gradient.addColorStop(i / 10, seqColor(1 - i / 10));
    ctx.fillStyle = gradient;
    ctx.fillRect(x, y, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(x, y, barW, barH);

    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const step = [1, 2, 5, 10, 20, 50, 100].find((v) => maxCount / v <= 5);
    for (let v = 0; v <= maxCount; v += step) {
      const ty = y + barH * (1 - v / maxCount);
      ctx.fillText(String(v), x + barW + 8, ty);
      ctx.beginPath();
      ctx.moveTo(x + barW, ty);
      ctx.lineTo(x + barW + 5, ty);
      ctx.stroke();
    }

    ctx.save();
    ctx.translate(x - 12, y + barH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillText("Sightings per hex (count)", 0, 0);
    ctx.restore();
    ctx.restore();
  },
};

// --- Custom plugin: numeric callout on the single highest-density cell -----
const peakLabelPlugin = {
  id: "peakLabel",
  afterDraw(chart) {
    const { ctx, scales } = chart;
    const px = scales.x.getPixelForValue(peakBin.x);
    const py = scales.y.getPixelForValue(peakBin.y);

    ctx.save();
    ctx.fillStyle = peakInk;
    ctx.font = "bold 16px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(String(peakBin.count), px, py);
    ctx.restore();
  },
};

// --- Custom plugin: size each hexagon from the cell's data extent ------------
// runs after every layout, so neighbouring cells meet at any canvas size
const hexSizePlugin = {
  id: "hexSize",
  beforeDatasetsUpdate(chart) {
    const { x, y } = chart.scales;
    const wPx = ((x.right - x.left) / (x.max - x.min)) * Math.sqrt(3) * HEX_SIZE;
    const hPx = ((y.bottom - y.top) / (y.max - y.min)) * 2 * HEX_SIZE;
    const dataset = chart.data.datasets[1];
    dataset.pointStyle = hexBins.map((b) => hexIcon(seqColor(b.count / maxCount), wPx, hPx));
    dataset.pointRadius = wPx / 2;
    dataset.pointHoverRadius = wPx / 2;
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Coastline",
        type: "line",
        data: COASTLINE.map(([lat, lon]) => ({ x: lon, y: lat })),
        showLine: true,
        borderColor: t.inkSoft,
        borderWidth: 2.5,
        pointRadius: 0,
        tension: 0.3,
        order: 1,
      },
      {
        label: "Sighting density",
        data: hexBins,
        pointStyle: "rectRot",
        pointRadius: 0,
        order: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 16, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "hexbin-map-geographic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          usePointStyle: true,
          color: t.ink,
          font: { size: 16 },
          generateLabels: (chart) => {
            const coastline = chart.data.datasets[0];
            return [
              {
                text: coastline.label,
                strokeStyle: coastline.borderColor,
                lineWidth: coastline.borderWidth,
                fillStyle: "transparent",
                fontColor: t.ink,
                pointStyle: "line",
                datasetIndex: 0,
              },
            ];
          },
        },
      },
      tooltip: {
        callbacks: {
          title: () => "Hex cell",
          label: (ctx) => {
            const d = ctx.raw;
            if (d.count === undefined) {
              return `${d.y.toFixed(2)}°N, ${Math.abs(d.x).toFixed(2)}°W`;
            }
            return [
              `Sightings: ${d.count}`,
              `Individuals (sum): ${d.podSum}`,
              `Pod size (mean): ${d.podMean.toFixed(1)}`,
              `Center: ${d.y.toFixed(2)}°N, ${Math.abs(d.x).toFixed(2)}°W`,
            ];
          },
        },
      },
    },
    scales: {
      x: {
        min: Math.min(...hexBins.map((b) => b.x)) - HEX_SIZE,
        max: Math.max(...hexBins.map((b) => b.x), LON_MAX) + HEX_SIZE,
        title: { display: true, text: LON, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => Math.abs(v).toFixed(1) },
        grid: { color: t.grid },
      },
      y: {
        min: Math.min(...hexBins.map((b) => b.y)) - 1.4 * HEX_SIZE,
        max: Math.max(...hexBins.map((b) => b.y)) + 1.4 * HEX_SIZE,
        title: { display: true, text: LAT, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
  plugins: [hexSizePlugin, colorbarPlugin, peakLabelPlugin],
});
