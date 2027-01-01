// anyplot.ai
// hexbin-map-geographic: Hexagonal Binning Map
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// --- Deterministic PRNG (fixed-seed LCG + Box-Muller) -----------------------
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// --- Base map: central California coast ------------------------------------
// [lat, lon] north -> south. Source: Natural Earth 1:10m land (public domain, naturalearthdata.com),
// the mainland ring between 38.9°N and 34.0°N, simplified (Douglas-Peucker, 0.004°) to 448 points.
const COASTLINE = [
  [38.872, -123.663], [38.85, -123.648], [38.806, -123.594], [38.795, -123.566], [38.783, -123.559], [38.772, -123.538],
  [38.747, -123.523], [38.736, -123.492], [38.687, -123.434], [38.678, -123.432], [38.667, -123.414], [38.601, -123.366],
  [38.587, -123.342], [38.567, -123.337], [38.529, -123.273], [38.511, -123.253], [38.479, -123.171], [38.449, -123.129],
  [38.36, -123.071], [38.346, -123.068], [38.322, -123.076], [38.296, -123.062], [38.298, -123.053], [38.312, -123.046],
  [38.313, -123.03], [38.295, -123.002], [38.266, -122.975], [38.237, -122.969], [38.231, -122.954], [38.217, -122.951],
  [38.215, -122.936], [38.155, -122.888], [38.096, -122.832], [38.072, -122.826], [38.11, -122.869], [38.218, -122.965],
  [38.243, -122.996], [38.23, -122.993], [38.199, -122.965], [38.183, -122.965], [38.164, -122.95], [38.144, -122.95],
  [38.049, -122.991], [38.001, -123.016], [37.994, -123.027], [37.992, -122.963], [37.998, -122.98], [38.003, -122.984],
  [38.015, -122.979], [38.025, -122.963], [38.031, -122.936], [38.045, -122.947], [38.061, -122.948], [38.071, -122.935],
  [38.065, -122.92], [38.059, -122.932], [38.05, -122.933], [38.035, -122.921], [37.998, -122.821], [37.976, -122.796],
  [37.948, -122.78], [37.92, -122.734], [37.903, -122.728], [37.892, -122.7], [37.899, -122.697], [37.907, -122.672],
  [37.899, -122.645], [37.877, -122.621], [37.873, -122.601], [37.856, -122.574], [37.816, -122.528], [37.824, -122.512],
  [37.82, -122.503], [37.825, -122.478], [37.832, -122.47], [37.86, -122.478], [37.872, -122.499], [37.878, -122.495],
  [37.894, -122.499], [37.887, -122.476], [37.867, -122.47], [37.862, -122.459], [37.871, -122.459], [37.882, -122.439],
  [37.894, -122.449], [37.905, -122.474], [37.916, -122.476], [37.925, -122.503], [37.94, -122.504], [37.935, -122.492],
  [37.942, -122.48], [37.959, -122.494], [37.97, -122.493], [37.983, -122.469], [37.98, -122.451], [37.985, -122.445],
  [37.998, -122.454], [38.017, -122.506], [38.077, -122.482], [38.105, -122.487], [38.114, -122.502], [38.123, -122.434],
  [38.134, -122.411], [38.153, -122.397], [38.108, -122.301], [38.069, -122.261], [38.065, -122.184], [38.043, -122.158],
  [38.042, -122.13], [38.06, -122.121], [38.101, -122.075], [38.113, -122.066], [38.122, -122.069], [38.134, -122.055],
  [38.137, -122.0], [38.111, -121.986], [38.099, -122.015], [38.075, -121.971], [38.079, -121.908], [38.058, -121.929],
  [38.053, -121.898], [38.073, -121.846], [38.063, -121.803], [38.088, -121.747], [38.122, -121.705], [38.148, -121.689],
  [38.147, -121.683], [38.124, -121.688], [38.093, -121.717], [38.061, -121.78], [38.043, -121.785], [38.036, -121.779],
  [38.029, -121.742], [38.051, -121.699], [38.062, -121.689], [38.093, -121.68], [38.099, -121.665], [38.093, -121.645],
  [38.106, -121.627], [38.106, -121.604], [38.097, -121.571], [38.081, -121.565], [38.064, -121.549], [38.065, -121.536],
  [38.054, -121.526], [38.045, -121.487], [38.021, -121.459], [37.996, -121.445], [38.023, -121.48], [38.066, -121.569],
  [38.062, -121.578], [38.029, -121.584], [38.018, -121.605], [38.021, -121.613], [38.044, -121.632], [38.062, -121.621],
  [38.063, -121.585], [38.074, -121.577], [38.092, -121.582], [38.099, -121.607], [38.095, -121.624], [38.089, -121.625],
  [38.084, -121.671], [38.048, -121.682], [38.032, -121.721], [38.026, -121.723], [38.025, -121.695], [38.017, -121.681],
  [38.009, -121.69], [38.019, -121.751], [38.015, -121.779], [38.023, -121.837], [38.041, -121.888], [38.056, -122.004],
  [38.048, -122.082], [38.024, -122.148], [38.028, -122.169], [38.048, -122.186], [38.058, -122.227], [38.055, -122.25],
  [38.039, -122.276], [38.025, -122.277], [38.011, -122.299], [38.004, -122.336], [38.012, -122.366], [38.004, -122.37],
  [37.988, -122.36], [37.97, -122.395], [37.956, -122.398], [37.964, -122.43], [37.932, -122.41], [37.92, -122.388],
  [37.908, -122.391], [37.904, -122.365], [37.908, -122.329], [37.87, -122.308], [37.868, -122.318], [37.861, -122.316],
  [37.863, -122.304], [37.831, -122.296], [37.821, -122.328], [37.817, -122.317], [37.807, -122.341], [37.804, -122.325],
  [37.782, -122.332], [37.776, -122.31], [37.78, -122.297], [37.772, -122.3], [37.763, -122.284], [37.755, -122.239],
  [37.758, -122.217], [37.743, -122.212], [37.748, -122.249], [37.743, -122.262], [37.723, -122.252], [37.699, -122.214],
  [37.711, -122.207], [37.664, -122.163], [37.579, -122.146], [37.543, -122.117], [37.518, -122.109], [37.504, -122.093],
  [37.504, -122.069], [37.498, -122.058], [37.484, -122.051], [37.471, -122.052], [37.463, -122.032], [37.451, -122.039],
  [37.449, -122.081], [37.455, -122.1], [37.498, -122.134], [37.497, -122.148], [37.517, -122.207], [37.535, -122.199],
  [37.547, -122.24], [37.568, -122.251], [37.577, -122.299], [37.584, -122.316], [37.59, -122.317], [37.593, -122.359],
  [37.604, -122.374], [37.613, -122.371], [37.608, -122.359], [37.614, -122.354], [37.627, -122.364], [37.631, -122.384],
  [37.655, -122.375], [37.677, -122.38], [37.677, -122.388], [37.71, -122.392], [37.707, -122.379], [37.717, -122.376],
  [37.715, -122.362], [37.73, -122.355], [37.756, -122.379], [37.791, -122.388], [37.803, -122.398], [37.81, -122.409],
  [37.805, -122.463], [37.811, -122.476], [37.791, -122.486], [37.781, -122.515], [37.665, -122.495], [37.601, -122.503],
  [37.593, -122.522], [37.561, -122.515], [37.531, -122.52], [37.493, -122.499], [37.501, -122.494], [37.503, -122.479],
  [37.497, -122.463], [37.477, -122.449], [37.438, -122.444], [37.364, -122.409], [37.36, -122.4], [37.269, -122.41],
  [37.252, -122.418], [37.195, -122.404], [37.182, -122.396], [37.174, -122.369], [37.15, -122.36], [37.135, -122.338],
  [37.119, -122.339], [37.111, -122.298], [37.059, -122.254], [37.04, -122.228], [37.024, -122.222], [36.966, -122.135],
  [36.956, -122.106], [36.948, -122.047], [36.951, -122.025], [36.963, -122.021], [36.955, -121.974], [36.978, -121.937],
  [36.969, -121.906], [36.927, -121.86], [36.806, -121.79], [36.75, -121.803], [36.738, -121.784], [36.739, -121.77],
  [36.73, -121.761], [36.722, -121.764], [36.738, -121.805], [36.683, -121.814], [36.636, -121.838], [36.607, -121.87],
  [36.602, -121.887], [36.621, -121.902], [36.639, -121.938], [36.61, -121.95], [36.611, -121.96], [36.585, -121.967],
  [36.584, -121.981], [36.569, -121.97], [36.56, -121.954], [36.565, -121.946], [36.559, -121.94], [36.561, -121.935],
  [36.555, -121.933], [36.544, -121.936], [36.524, -121.928], [36.523, -121.955], [36.518, -121.957], [36.512, -121.942],
  [36.486, -121.945], [36.385, -121.904], [36.362, -121.904], [36.339, -121.894], [36.304, -121.9], [36.3, -121.881],
  [36.279, -121.852], [36.239, -121.825], [36.226, -121.781], [36.163, -121.678], [36.113, -121.63], [36.084, -121.618],
  [36.064, -121.595], [36.051, -121.593], [36.02, -121.567], [36.003, -121.507], [35.982, -121.49], [35.914, -121.472],
  [35.904, -121.463], [35.887, -121.463], [35.855, -121.413], [35.821, -121.387], [35.787, -121.337], [35.765, -121.323],
  [35.714, -121.315], [35.681, -121.288], [35.665, -121.288], [35.648, -121.216], [35.632, -121.195], [35.642, -121.187],
  [35.637, -121.169], [35.605, -121.143], [35.601, -121.131], [35.55, -121.102], [35.461, -121.005], [35.457, -120.963],
  [35.446, -120.946], [35.448, -120.908], [35.433, -120.887], [35.405, -120.871], [35.371, -120.867], [35.374, -120.86],
  [35.367, -120.852], [35.336, -120.831], [35.322, -120.856], [35.348, -120.854], [35.362, -120.862], [35.33, -120.868],
  [35.274, -120.896], [35.25, -120.898], [35.224, -120.877], [35.203, -120.85], [35.179, -120.791], [35.16, -120.766],
  [35.163, -120.755], [35.177, -120.75], [35.174, -120.706], [35.153, -120.679], [35.15, -120.659], [35.139, -120.645],
  [35.074, -120.631], [35.035, -120.634], [34.908, -120.673], [34.899, -120.668], [34.901, -120.655], [34.895, -120.645],
  [34.879, -120.64], [34.858, -120.616], [34.819, -120.619], [34.759, -120.64], [34.705, -120.603], [34.679, -120.606],
  [34.586, -120.648], [34.563, -120.637], [34.553, -120.622], [34.554, -120.578], [34.521, -120.51], [34.45, -120.473],
  [34.443, -120.454], [34.451, -120.444], [34.468, -120.293], [34.473, -120.133], [34.459, -120.091], [34.461, -120.01],
  [34.436, -119.957], [34.433, -119.922], [34.419, -119.89], [34.407, -119.879], [34.409, -119.855], [34.404, -119.844],
  [34.413, -119.841], [34.416, -119.832], [34.417, -119.788], [34.397, -119.733], [34.395, -119.708], [34.414, -119.678],
  [34.421, -119.617], [34.412, -119.576], [34.415, -119.563], [34.387, -119.517], [34.384, -119.495], [34.373, -119.478],
  [34.374, -119.46], [34.355, -119.443], [34.353, -119.43], [34.318, -119.391], [34.32, -119.371], [34.29, -119.339],
  [34.272, -119.304], [34.275, -119.29], [34.269, -119.281], [34.233, -119.259], [34.217, -119.26], [34.146, -119.217],
  [34.152, -119.208], [34.144, -119.204], [34.101, -119.129], [34.094, -119.106], [34.099, -119.101], [34.106, -119.12],
  [34.1, -119.09], [34.086, -119.061], [34.084, -119.038], [34.066, -119.008],
];

// the land is everything east of the coastline: the coast closed along 118°W
const LAND = [...COASTLINE.map(([lat, lon]) => [lon, lat]), [-118, COASTLINE[COASTLINE.length - 1][0]], [-118, COASTLINE[0][0]]];

// ray casting: is the point inside the land polygon?
function isLand(lat, lon) {
  let inside = false;
  for (let i = 0, j = LAND.length - 1; i < LAND.length; j = i++) {
    const [xi, yi] = LAND[i];
    const [xj, yj] = LAND[j];
    if (yi > lat !== yj > lat && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

// the two towns the map names: [name, lat, lon, label offset in px]
const TOWNS = [
  ["San Francisco", 37.7749, -122.4194, 14],
  ["Monterey", 36.6002, -121.8947, 78], // clears the cell east of the town
];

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
    { lat: 37.85, lon: -123.55, weight: 340 }, // Cordell Bank / Farallones
    { lat: 36.78, lon: -122.25, weight: 390 }, // Monterey Bay submarine canyon
    { lat: 35.35, lon: -121.35, weight: 250 }, // offshore Big Sur / Cambria
    { lat: 34.3, lon: -120.8, weight: 210 }, // Point Conception approach
  ];
  const points = [];
  for (const spot of hotspots) {
    for (let i = 0; i < spot.weight; i++) {
      points.push({ lat: gaussian(spot.lat, 0.24), lon: gaussian(spot.lon, 0.24) });
    }
  }
  for (let i = 0; i < 60; i++) {
    points.push({
      lat: box.latMin + rand() * (box.latMax - box.latMin),
      lon: box.lonMin + rand() * (box.lonMax - box.lonMin),
    });
  }
  return points
    .filter((p) => p.lat >= box.latMin && p.lat <= box.latMax && p.lon >= box.lonMin && p.lon <= box.lonMax)
    .filter((p) => !isLand(p.lat, p.lon))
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
// longitude is scaled by cos(latitude) so one unit is the same ground distance east-west and north-south;
// hexagons that are regular in these units look regular on the map
const COS_LAT = Math.cos((((LAT_MIN + LAT_MAX) / 2) * Math.PI) / 180);
const HEX_SIZE = ((LON_MAX - LON_MIN) * COS_LAT) / (HEX_COLUMNS * Math.sqrt(3)); // circumradius, degrees of latitude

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
  const { q, r } = toHex((d[LON] - LON_MIN) * COS_LAT, d[LAT] - LAT_MIN);
  const key = `${q},${r}`;
  if (!bins.has(key)) bins.set(key, { q, r, count: 0, podSum: 0 });
  const bin = bins.get(key);
  bin.count += 1;
  bin.podSum += d[VALUE];
}

const hexBins = Array.from(bins.values()).map((bin) => {
  const center = hexCenter(bin.q, bin.r);
  return {
    x: center.x / COS_LAT + LON_MIN,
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
// translucent across the whole ramp (0.85 falling to 0.75) so the land tint and the grid show through every cell
const seqColor = (ratio) => `rgba(${rampRgb(t.seqFields, ratio).join(", ")}, ${0.85 - 0.1 * ratio})`;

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
// peak callout ink: the dark page color on a light cell, the light page color on a dark one (cell judged as drawn: top stop at 0.75 alpha over the page)
const hexRgb = (hex) => [0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16));
const [pr, pg, pb] = rampRgb(t.seqFields, 1).map((c, k) => 0.75 * c + 0.25 * hexRgb(t.pageBg)[k]);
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
    const wPx = ((x.right - x.left) / (x.max - x.min)) * Math.sqrt(3) * (HEX_SIZE / COS_LAT);
    const hPx = ((y.bottom - y.top) / (y.max - y.min)) * 2 * HEX_SIZE;
    const dataset = chart.data.datasets[1];
    dataset.pointStyle = hexBins.map((b) => hexIcon(seqColor(b.count / maxCount), wPx, hPx));
    dataset.pointRadius = wPx / 2;
    dataset.pointHoverRadius = wPx / 2;
  },
};

// --- Custom plugin: land fill east of the coast, under the cells ------------
const [ir, ig, ib] = hexRgb(t.ink);
const landPlugin = {
  id: "landFill",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const px = ([lat, lon]) => [scales.x.getPixelForValue(lon), scales.y.getPixelForValue(lat)];
    const shore = COASTLINE.map(px);
    const [, southY] = shore[shore.length - 1];
    const [, northY] = shore[0];
    ctx.save();
    ctx.beginPath();
    ctx.rect(chartArea.left, chartArea.top, chartArea.right - chartArea.left, chartArea.bottom - chartArea.top);
    ctx.clip();
    ctx.beginPath();
    shore.forEach(([sx, sy], i) => (i === 0 ? ctx.moveTo(sx, sy) : ctx.lineTo(sx, sy)));
    ctx.lineTo(chartArea.right + 50, southY);
    ctx.lineTo(chartArea.right + 50, northY);
    ctx.closePath();
    ctx.fillStyle = `rgba(${ir}, ${ig}, ${ib}, 0.09)`;
    ctx.fill();
    ctx.restore();
  },
};

// --- Custom plugin: town names beside their markers --------------------------
const townLabelPlugin = {
  id: "townLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "bold 18px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    ctx.lineWidth = 5;
    for (const [name, lat, lon, dx] of TOWNS) {
      const tx = scales.x.getPixelForValue(lon) + dx;
      const ty = scales.y.getPixelForValue(lat);
      ctx.strokeStyle = t.pageBg;
      ctx.strokeText(name, tx, ty);
      ctx.fillStyle = t.ink;
      ctx.fillText(name, tx, ty);
    }
    ctx.restore();
  },
};

// --- Custom plugin: equal scale on both axes ---------------------------------
// one degree of latitude spans the same pixels as 1/cos(lat) degrees of longitude, so the
// plot area is narrowed (or shortened) to that proportion once, right after the chart is created
// (done outside a plugin hook: an update inside a layout hook moves the legend's click boxes)

// --- Chart -------------------------------------------------------------------
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Coastline",
        type: "line",
        data: COASTLINE.map(([lat, lon]) => ({ x: lon, y: lat })),
        showLine: true,
        borderColor: t.inkSoft,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 0,
        tension: 0,
        order: 1,
      },
      {
        label: "Sighting density",
        data: hexBins,
        pointStyle: "rectRot",
        pointRadius: 0,
        order: 2,
      },
      {
        label: "Towns",
        data: TOWNS.map(([name, lat, lon]) => ({ x: lon, y: lat, name })),
        backgroundColor: t.ink,
        borderColor: t.pageBg,
        borderWidth: 2,
        pointRadius: 6,
        pointHoverRadius: 6,
        order: 0,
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
            if (d.name) return `${d.name}: ${d.y.toFixed(2)}°N, ${Math.abs(d.x).toFixed(2)}°W`;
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
        min: Math.min(...hexBins.map((b) => b.x)) - HEX_SIZE / COS_LAT,
        max: Math.max(...hexBins.map((b) => b.x)) + HEX_SIZE / COS_LAT,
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
  plugins: [landPlugin, hexSizePlugin, colorbarPlugin, peakLabelPlugin, townLabelPlugin],
});

// --- Equal scale on both axes ------------------------------------------------
{
  const { chartArea, scales } = chart;
  const w = chartArea.right - chartArea.left;
  const h = chartArea.bottom - chartArea.top;
  const wanted = (((scales.x.max - scales.x.min) * COS_LAT) / (scales.y.max - scales.y.min)) * h;
  const pad = chart.options.layout.padding;
  if (wanted < w) {
    const side = (w - wanted) / 2;
    chart.options.layout.padding = { ...pad, left: pad.left + side, right: pad.right + side };
  } else {
    const wantedH = w / (((scales.x.max - scales.x.min) * COS_LAT) / (scales.y.max - scales.y.min));
    const side = (h - wantedH) / 2;
    chart.options.layout.padding = { ...pad, top: pad.top + side, bottom: pad.bottom + side };
  }
  chart.update("none");
}
