// anyplot.ai
// windbarb-basic: Wind Barb Plot for Meteorological Data
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LON = "Longitude";  // role: x
const LAT = "Latitude";  // role: y
const U = "Eastward wind (kt)";  // role: u
const V = "Northward wind (kt)";  // role: v

// Data: synthetic surface-station grid with a cyclonic low-pressure vortex
// (Rankine profile, counterclockwise) centred on one grid point, so the
// field also contains a calm station.
const LONS = [0, 2, 4, 6, 8, 10];
const LATS = [40, 42, 44, 46, 48];
const CENTER = { lon: 4, lat: 44 };
const R_MAX = 3; // radius (deg) of peak tangential wind
const V_MAX = 65; // peak tangential speed (knots), above 50 kt so a pennant appears
const data = LATS.flatMap((lat) =>
  LONS.map((lon) => {
    const dx = lon - CENTER.lon;
    const dy = lat - CENTER.lat;
    const r = Math.sqrt(dx * dx + dy * dy);
    if (r < 1e-9) return { [LON]: lon, [LAT]: lat, [U]: 0, [V]: 0 };
    const speed = r <= R_MAX ? (V_MAX * r) / R_MAX : (V_MAX * R_MAX) / r;
    return { [LON]: lon, [LAT]: lat, [U]: (speed * -dy) / r, [V]: (speed * dx) / r };
  }),
);

// Plot: reads only data and the constants above
const lonMin = Math.floor(Math.min(...data.map((d) => d[LON])) / 2) * 2 - 2;
const lonMax = Math.ceil(Math.max(...data.map((d) => d[LON])) / 2) * 2 + 2;
const latMin = Math.floor(Math.min(...data.map((d) => d[LAT])) / 2) * 2 - 2;
const latMax = Math.ceil(Math.max(...data.map((d) => d[LAT])) / 2) * 2 + 2;
// Grid lines at the axis ends would close the plot into a box
const innerGrid = (min, max) => (c) => (c.tick.value <= min || c.tick.value >= max ? "transparent" : t.grid);
const points = data.map((d) => ({ x: d[LON], y: d[LAT], u: d[U], v: d[V] }));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Barb glyphs: one point image per distinct speed, rotated by Chart.js ----
const STAFF_LEN = 76; // px, station to barb tip
const BARB_LEN = 20; // px, feather length
const BARB_SPACING = 15; // px, spacing between feathers along the staff
const PENNANT_WIDTH = 16; // px, base width of a 50kt pennant along the staff
const CALM_RADIUS = 6; // px, open circle for calm winds
const GLYPH = 2 * (STAFF_LEN + 8); // px, square image with the station at its centre

const decomposeKnots = (speed) => {
  let remaining = Math.round(speed / 5) * 5;
  const pennants = Math.floor(remaining / 50);
  remaining -= pennants * 50;
  const fullBarbs = Math.floor(remaining / 10);
  remaining -= fullBarbs * 10;
  const halfBarb = remaining >= 5 ? 1 : 0;
  return { pennants, fullBarbs, halfBarb };
};

// Staff pointing up (north) from the centre; feathers sweep to one side.
const barbGlyph = (speed) => {
  const g = document.createElement("canvas");
  g.width = GLYPH;
  g.height = GLYPH;
  const ctx = g.getContext("2d");
  ctx.translate(GLYPH / 2, GLYPH / 2);
  ctx.strokeStyle = t.palette[0];
  ctx.fillStyle = t.palette[0];
  ctx.lineWidth = 2.5;
  ctx.lineCap = "round";
  // Calm winds: open circle, no staff (spec: < 2.5 knots).
  if (speed < 2.5) {
    ctx.beginPath();
    ctx.arc(0, 0, CALM_RADIUS, 0, 2 * Math.PI);
    ctx.stroke();
    return g;
  }
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(0, -STAFF_LEN);
  ctx.stroke();
  const side = { x: Math.sin((120 * Math.PI) / 180), y: -Math.cos((120 * Math.PI) / 180) };
  const { pennants, fullBarbs, halfBarb } = decomposeKnots(speed);
  let dist = STAFF_LEN;
  for (let p = 0; p < pennants; p += 1) {
    ctx.beginPath();
    ctx.moveTo(0, -dist);
    ctx.lineTo(0, -(dist - PENNANT_WIDTH));
    ctx.lineTo(side.x * BARB_LEN, -(dist - PENNANT_WIDTH / 2) + side.y * BARB_LEN);
    ctx.closePath();
    ctx.fill();
    dist -= PENNANT_WIDTH;
  }
  for (let b = 0; b < fullBarbs + halfBarb; b += 1) {
    const len = b < fullBarbs ? BARB_LEN : BARB_LEN * 0.5;
    ctx.beginPath();
    ctx.moveTo(0, -dist);
    ctx.lineTo(side.x * len, -dist + side.y * len);
    ctx.stroke();
    dist -= BARB_SPACING;
  }
  return g;
};

// One glyph per distinct rounded speed, shared by every station that has it.
const glyphs = new Map();
const glyphFor = (speed) => {
  const key = speed < 2.5 ? "calm" : Math.round(speed / 5) * 5;
  if (!glyphs.has(key)) glyphs.set(key, barbGlyph(speed));
  return glyphs.get(key);
};
const speeds = points.map((p) => Math.hypot(p.u, p.v));
// Staff points from where the wind blows: clockwise angle from north of (-u, -v).
const rotations = points.map((p) => (Math.atan2(-p.u, -p.v) * 180) / Math.PI);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Surface stations",
        data: points,
        pointStyle: speeds.map(glyphFor),
        pointRotation: rotations,
        pointRadius: GLYPH / 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "windbarb-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        min: lonMin,
        max: lonMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 2, callback: (v) => `${v}°E` },
        grid: { color: innerGrid(lonMin, lonMax) },
        title: { display: true, text: LON, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: latMin,
        max: latMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 2, callback: (v) => `${v}°N` },
        grid: { color: innerGrid(latMin, latMax) },
        title: { display: true, text: LAT, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
