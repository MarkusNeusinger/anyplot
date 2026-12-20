// anyplot.ai
// map-projections: World Map with Different Projections
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-20
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// --- Orthographic projection, centered on Africa/Europe so the horizon
// naturally clips the far side of the globe. --------------------------------
const LON0 = 20; // degrees E, view center
const LAT0 = 5; // degrees N, view center
const LAMBDA0 = (LON0 * Math.PI) / 180;
const PHI0 = (LAT0 * Math.PI) / 180;

function project(lonDeg, latDeg) {
  const lon = (lonDeg * Math.PI) / 180;
  const lat = (latDeg * Math.PI) / 180;
  const cosC = Math.sin(PHI0) * Math.sin(lat) + Math.cos(PHI0) * Math.cos(lat) * Math.cos(lon - LAMBDA0);
  if (cosC <= 0.02) return null; // past the horizon — far side of the globe
  return {
    x: Math.cos(lat) * Math.sin(lon - LAMBDA0),
    y: Math.cos(PHI0) * Math.sin(lat) - Math.sin(PHI0) * Math.cos(lat) * Math.cos(lon - LAMBDA0),
    cosC,
  };
}

// Densify a lon/lat polyline before projecting so the horizon clip reads as a
// smooth curve instead of jumping straight between the last two raw vertices.
function densify(points, steps) {
  const out = [];
  for (let i = 0; i < points.length - 1; i++) {
    const [lon0, lat0] = points[i];
    const [lon1, lat1] = points[i + 1];
    for (let s = 0; s < steps; s++) {
      const f = s / steps;
      out.push([lon0 + (lon1 - lon0) * f, lat0 + (lat1 - lat0) * f]);
    }
  }
  out.push(points[points.length - 1]);
  return out;
}

function projectLine(lonLatPairs) {
  return lonLatPairs.map(([lon, lat]) => {
    const p = project(lon, lat);
    return p ? { x: p.x, y: p.y } : { x: null, y: null };
  });
}

function hexToRgba(hex, alpha) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
}

// --- Graticule: meridians every 30°, parallels every 30° --------------------
const graticuleLines = [];
for (let lon = -180; lon < 180; lon += 30) {
  const pts = [];
  for (let lat = -88; lat <= 88; lat += 2) pts.push([lon, lat]);
  graticuleLines.push(projectLine(pts));
}
for (const lat of [-60, -30, 30, 60]) {
  const pts = [];
  for (let lon = -180; lon <= 180; lon += 2) pts.push([lon, lat]);
  graticuleLines.push(projectLine(pts));
}
const equatorPts = [];
for (let lon = -180; lon <= 180; lon += 2) equatorPts.push([lon, 0]);
const equator = projectLine(equatorPts);

// --- Globe outline: the horizon circle (edge of the visible hemisphere) ----
const globeOutline = [];
for (let a = 0; a <= 360; a += 2) {
  const rad = (a * Math.PI) / 180;
  globeOutline.push({ x: Math.cos(rad), y: Math.sin(rad) });
}

// --- Hand-digitised coastlines (coarse, 1-3 degree vertices; no GeoJSON
// plugin ships with Chart.js, see prompts/library/chartjs.md). ---------------
const AFRICA = [
  [-17, 21], [-16, 14.5], [-13, 9], [-8, 4.5], [-3, 5], [2, 6], [5, 5.5], [9, 4], [9.5, 1],
  [12, -5], [13, -10], [12, -17], [14.5, -22.5], [17, -30], [18.5, -34.3], [22, -34],
  [26, -34], [31, -30], [33, -25.5], [35, -24], [35.5, -20], [40.5, -15], [40, -10],
  [39.5, -5], [41, -1.5], [43, 1], [48, 5], [51, 11.5], [44, 10.5], [43, 12.5], [39, 15.5],
  [37, 19], [35, 24], [33, 28], [32.5, 30], [29, 31], [25, 31.7], [20, 32], [20, 30.5],
  [15, 32], [11, 33], [10, 37], [3, 36.8], [-2, 35.2], [-5.5, 35.8], [-9.5, 31], [-13, 28],
  [-17, 21],
];
// Europe and Asia as one landmass: Atlantic coast, Scandinavia via the Baltic
// shore, the Arctic coast, India, Arabia and the Mediterranean back to Iberia.
const EURASIA = [
  [-9, 37], [-9, 43], [-2, 43.5], [-1, 46], [-4.5, 48.5], [-1.5, 49.5], [2, 51], [4, 52],
  [8, 54], [8.5, 57], [10.5, 57.5], [10, 54], [14, 54], [19, 54.5], [21, 57], [24, 58],
  [28, 59.8], [30, 60], [24, 60], [22, 60.5], [21.5, 63], [25, 65], [22, 65.8], [17.5, 62],
  [18.5, 60], [16.5, 56.2], [13, 55.5], [11, 59], [5, 59], [5, 62], [10, 64], [14, 67.5],
  [20, 69.5], [26, 71], [32, 70], [40, 67], [34, 66], [41, 66], [44, 68], [54, 68],
  [60, 69], [68, 69], [73, 72], [80, 73], [90, 76], [100, 77], [113, 74], [130, 71],
  [140, 60], [125, 25], [105, 10], [98, 16], [92, 22], [88, 22], [87, 21], [80, 15],
  [78, 8], [73, 17], [72, 21], [67, 24.5], [62, 25], [57, 25.5], [56.5, 27], [50, 30],
  [48, 30], [50, 26], [52, 24], [56, 26], [59, 22], [52, 16], [43, 13], [39, 21], [35, 28],
  [34.3, 31.3], [35, 33], [36, 36], [32, 36.3], [28, 36.7], [26.5, 38.5], [26, 40.5],
  [24, 40], [23, 38], [22, 37], [21, 39], [19.5, 41.5], [16, 43.5], [13.5, 45.5],
  [12.3, 44.8], [16, 41], [18.5, 40.2], [16, 38], [15.5, 40], [12, 41.5], [10, 44], [8, 44],
  [6, 43], [3, 43], [3, 42], [0, 40], [-0.5, 38.5], [-2, 36.8], [-5, 36], [-6, 36.5],
  [-9, 37],
];
const SOUTH_AMERICA = [
  [-77, 8], [-70, 10], [-60, 8], [-50, 0], [-35, -8], [-40, -20], [-48, -25], [-57, -35],
  [-62, -40], [-65, -50], [-68, -55], [-72, -52], [-73, -42], [-71, -30], [-70, -18],
  [-81, -5], [-80, 2], [-77, 8],
];
const MADAGASCAR = [[44, -25], [47, -25], [50, -15], [49.5, -12], [47, -15], [44, -17], [44, -25]];
const GREAT_BRITAIN = [
  [-5, 50], [1.5, 51], [1.7, 53], [-2, 55.5], [-2, 57.5], [-3.5, 58.6], [-5.5, 58.5],
  [-6, 56.5], [-5, 54.8], [-3, 54], [-4.5, 53], [-4.8, 51.8], [-3, 51.3], [-5, 50],
];
const IRELAND = [[-10, 52], [-6, 52.2], [-6, 54.5], [-8, 55], [-10, 54], [-10, 52]];
const SICILY = [[12.5, 38], [15.5, 38.2], [15, 37], [12.5, 38]];
const GREENLAND = [
  [-73, 78], [-60, 82], [-30, 83.5], [-20, 80], [-20, 72], [-30, 68], [-43, 60], [-50, 64],
  [-55, 70], [-73, 78],
];
// Inland seas drawn over the land fill.
const BLACK_SEA = [
  [28, 41.5], [28, 44], [30, 46], [33, 46], [35, 45], [37.5, 47], [38, 45], [41.5, 42],
  [41.5, 41.5], [36, 41.5], [32, 42], [28, 41.5],
];
const CASPIAN_SEA = [
  [47, 45], [50, 46], [53, 45], [53, 41], [54, 37], [50, 37], [49, 40], [47, 43], [47, 45],
];
// Country borders as open polylines, through the same projection.
const BORDERS = [
  [[25, 31.6], [25, 22], [37, 22]], // Egypt
  [[25, 22], [24, 20], [24, 19.5], [15, 23.5], [11.5, 24], [9.5, 30], [11, 33.1]], // Libya
  [[-1.8, 35], [-1.5, 32], [-8.7, 28.7], [-8.7, 27.7], [-5, 25.5], [4, 19], [11.5, 24]], // Algeria
  [[4, 19], [4, 16], [1.2, 15], [-5, 15.5], [-12, 14.7]], // Mali, Niger
  [[15, 23.5], [15, 20], [13.5, 14], [14.5, 12.5], [14, 10]], // Chad, Niger
  [[24, 19.5], [22, 13], [24, 9], [34, 9], [34, 8.5], [36, 14], [37, 18], [36.5, 22]], // Sudan
  [[34, 4.5], [39, 3.5], [41, 3.9], [41, -1.5]], // Kenya
  [[34, -1], [37.5, -3], [39.2, -4.7]], // Tanzania
  [[41, 4], [44, 5], [48, 8], [43, 11]], // Ethiopia, Somalia
  [[13, -5], [18, -5], [22, -8], [30, -8], [30, -3], [29, 0], [31, 3], [27, 5], [24, 5], [17, 4], [14, 2]], // DR Congo
  [[12, -17.3], [20, -17.5], [24, -17.5], [26, -22], [20, -25], [20, -28.5], [17, -28.5]], // Namibia, Botswana
  [[-1.8, 43.4], [3, 42.5]], // France, Spain
  [[-8.8, 42], [-7, 38.3], [-7.4, 37.2]], // Spain, Portugal
  [[8, 49], [6, 49.5], [2.5, 51]], // France, Germany
  [[7, 44], [7, 46], [10.5, 46.7], [13.7, 46.5]], // Alps
  [[14.2, 53.9], [15, 51], [18.8, 49.5], [23, 49.2], [24, 50.4], [23.5, 52], [23.5, 54]], // Poland
  [[28, 56], [31, 56.5], [32, 52], [34, 52], [40, 50], [40, 48], [38, 47]], // Belarus, Ukraine, Russia
  [[28, 60], [30, 61.5], [31, 63], [29, 66], [30, 69.5]], // Finland, Russia
  [[47, 47], [50, 51], [61, 51], [70, 55], [80, 51]], // Kazakhstan
  [[44.5, 39.5], [44, 37.5], [42, 37], [36, 36.5]], // Turkey
  [[44, 37], [46, 33], [48, 30]], // Iran, Iraq
  [[39, 32], [46, 29]], // Saudi Arabia, Iraq
  [[43, 17], [52, 19]], // Saudi Arabia, Yemen
  [[61.5, 25.3], [62, 29.5], [60.8, 31]], // Iran, Pakistan
  [[68, 23.5], [71, 24.5], [72, 27], [75, 32], [75, 35]], // India, Pakistan
  [[75, 35], [79, 32], [88, 28], [92, 28]], // India, China
];

const landRings = [AFRICA, EURASIA, SOUTH_AMERICA, MADAGASCAR, GREAT_BRITAIN, IRELAND, SICILY, GREENLAND].map((ring) => densify(ring, 8));
const lakeRings = [BLACK_SEA, CASPIAN_SEA].map((ring) => densify(ring, 8));
const continents = [...landRings, ...lakeRings].map(projectLine);
const borders = BORDERS.map((line) => projectLine(densify(line, 8)));

// Fill outline: far-side vertices slide onto the horizon circle, so a land
// polygon cut by the limb closes along the globe edge instead of a chord.
function projectToLimb(lonDeg, latDeg) {
  const lon = (lonDeg * Math.PI) / 180;
  const lat = (latDeg * Math.PI) / 180;
  const x = Math.cos(lat) * Math.sin(lon - LAMBDA0);
  const y = Math.cos(PHI0) * Math.sin(lat) - Math.sin(PHI0) * Math.cos(lat) * Math.cos(lon - LAMBDA0);
  const r = Math.hypot(x, y);
  return project(lonDeg, latDeg) ?? { x: x / r, y: y / r };
}
const landFills = landRings.map((ring) => ring.map(([lon, lat]) => projectToLimb(lon, lat)));

const lakeFills = lakeRings.map((ring) => ring.map(([lon, lat]) => projectToLimb(lon, lat)));

// --- Tissot indicatrices: equal small circles on the globe rendered as
// ellipses in the plane, showing exactly how orthographic distorts shape and
// area as points move away from the sub-view point (h = cos c radially,
// k = 1 tangentially — Snyder's orthographic scale factors). -----------------
const TISSOT_LATS = [-60, -30, 0, 30, 60];
const TISSOT_LONS = [-150, -90, -30, 30, 90, 150];
const TISSOT_ANGULAR_RADIUS = 0.09; // exaggerated for visibility, standard Tissot practice
const tissotPoints = [];
for (const lat of TISSOT_LATS) {
  for (const lon of TISSOT_LONS) {
    const p = project(lon, lat);
    if (p && p.cosC > 0.2) tissotPoints.push(p);
  }
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugin: fill land polygons with a neutral tone before any dataset
// (graticule/coastline/globe) draws on top, so land reads distinctly from
// ocean instead of relying on the coastline outline alone. -------------------
const landPlugin = {
  id: "landFill",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = hexToRgba(t.inkSoft, 0.12);
    for (const pts of landFills) {
      ctx.beginPath();
      pts.forEach((p, i) => {
        const px = scales.x.getPixelForValue(p.x);
        const py = scales.y.getPixelForValue(p.y);
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.closePath();
      ctx.fill();
    }
    ctx.fillStyle = t.pageBg;
    for (const pts of lakeFills) {
      ctx.beginPath();
      pts.forEach((p, i) => {
        const px = scales.x.getPixelForValue(p.x);
        const py = scales.y.getPixelForValue(p.y);
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();
  },
};

// --- Custom plugin: draw the Tissot indicatrix ellipses on top of the map --
const tissotPlugin = {
  id: "tissotIndicatrix",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const scale = Math.abs(scales.x.getPixelForValue(1) - scales.x.getPixelForValue(0));
    const ox = scales.x.getPixelForValue(0);
    const oy = scales.y.getPixelForValue(0);
    ctx.save();
    ctx.fillStyle = hexToRgba(t.palette[0], 0.22);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    for (const p of tissotPoints) {
      const px = scales.x.getPixelForValue(p.x);
      const py = scales.y.getPixelForValue(p.y);
      const rotation = Math.atan2(py - oy, px - ox);
      const radial = Math.max(TISSOT_ANGULAR_RADIUS * p.cosC * scale, 1);
      const tangential = TISSOT_ANGULAR_RADIUS * scale;
      ctx.beginPath();
      ctx.ellipse(px, py, radial, tangential, rotation, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...graticuleLines.map((data) => ({
        type: "line",
        data,
        showLine: true,
        pointRadius: 0,
        borderColor: t.grid,
        borderWidth: 1.25,
        tension: 0,
        spanGaps: false,
      })),
      {
        type: "line",
        data: equator,
        showLine: true,
        pointRadius: 0,
        borderColor: t.ink,
        borderWidth: 2,
        borderDash: [9, 5],
        tension: 0,
        spanGaps: false,
      },
      ...borders.map((data) => ({
        type: "line",
        data,
        showLine: true,
        pointRadius: 0,
        borderColor: hexToRgba(t.inkSoft, 0.7),
        borderWidth: 1.5,
        borderDash: [5, 4],
        tension: 0,
        spanGaps: false,
      })),
      ...continents.map((data) => ({
        type: "line",
        data,
        showLine: true,
        pointRadius: 0,
        borderColor: t.inkSoft,
        borderWidth: 3,
        tension: 0,
        spanGaps: false,
      })),
      {
        type: "line",
        data: globeOutline,
        showLine: true,
        pointRadius: 0,
        borderColor: t.ink,
        borderWidth: 3,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    plugins: {
      title: {
        display: true,
        text: "Orthographic Projection · map-projections · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 19 },
        padding: { top: 4, bottom: 16 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", display: false, min: -1.2, max: 1.2 },
      y: { type: "linear", display: false, min: -1.155, max: 1.155 },
    },
  },
  plugins: [landPlugin, tissotPlugin],
});
