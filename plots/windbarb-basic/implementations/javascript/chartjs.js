// anyplot.ai
// windbarb-basic: Wind Barb Plot for Meteorological Data
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31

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

// --- Barb geometry (screen pixels) -------------------------------------------
const STAFF_LEN = 76; // px, station to barb tip
const BARB_LEN = 20; // px, feather length
const BARB_SPACING = 15; // px, spacing between feathers along the staff
const PENNANT_WIDTH = 16; // px, base width of a 50kt pennant along the staff
const PENNANT_FILL_STEPS = 24; // lines that fill a pennant solid
const CALM_RADIUS = 6; // px, open circle for calm winds
const STROKE = 2.5; // px, staff and feather width

const rotate = (v, deg) => {
  const a = (deg * Math.PI) / 180;
  const cos = Math.cos(a);
  const sin = Math.sin(a);
  return { x: v.x * cos - v.y * sin, y: v.x * sin + v.y * cos };
};

const decomposeKnots = (speed) => {
  let remaining = Math.round(speed / 5) * 5;
  const pennants = Math.floor(remaining / 50);
  remaining -= pennants * 50;
  const fullBarbs = Math.floor(remaining / 10);
  remaining -= fullBarbs * 10;
  const halfBarb = remaining >= 5 ? 1 : 0;
  return { pennants, fullBarbs, halfBarb };
};

// Pixel offsets from the station for one barb, as polylines (staff, feathers, pennant fill)
const barbPaths = (point) => {
  const speed = Math.sqrt(point.u * point.u + point.v * point.v);
  // Staff points FROM the direction the wind blows (opposite of the (u, v)
  // motion vector); screen y grows downward, so +v maps to a positive dy.
  const staffDir = { x: -point.u / speed, y: point.v / speed };
  const barbDir = rotate(staffDir, 60); // feathers lean outward, away from the station
  const at = (dist, lean = 0) => ({
    x: staffDir.x * dist + barbDir.x * lean,
    y: staffDir.y * dist + barbDir.y * lean,
  });
  const paths = [[at(0), at(STAFF_LEN)]];
  const { pennants, fullBarbs, halfBarb } = decomposeKnots(speed);
  let dist = STAFF_LEN;
  for (let p = 0; p < pennants; p += 1) {
    const mid = dist - PENNANT_WIDTH / 2;
    // the pennant is filled by lines parallel to its base, from the base to the apex
    for (let k = 0; k <= PENNANT_FILL_STEPS; k += 1) {
      const f = k / PENNANT_FILL_STEPS;
      const half = (PENNANT_WIDTH / 2) * (1 - f);
      const lean = at(mid, BARB_LEN * f);
      paths.push([
        { x: lean.x + staffDir.x * half, y: lean.y + staffDir.y * half },
        { x: lean.x - staffDir.x * half, y: lean.y - staffDir.y * half },
      ]);
    }
    dist -= PENNANT_WIDTH;
  }
  for (let b = 0; b < fullBarbs; b += 1) {
    paths.push([at(dist), at(dist, BARB_LEN)]);
    dist -= BARB_SPACING;
  }
  if (halfBarb) paths.push([at(dist), at(dist, BARB_LEN * 0.5)]);
  return paths;
};

// --- Chart ---------------------------------------------------------------
const gap = { x: null, y: null };
const calm = points.filter((p) => Math.hypot(p.u, p.v) < 2.5); // spec: calm below 2.5 kt
const windy = points.filter((p) => Math.hypot(p.u, p.v) >= 2.5);
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Wind barbs",
        data: [],
        showLine: true,
        spanGaps: false,
        pointRadius: 0,
        pointHoverRadius: 0,
        borderColor: t.palette[0],
        borderWidth: STROKE,
        borderCapStyle: "round",
        borderJoinStyle: "round",
      },
      {
        label: "Calm",
        data: calm,
        pointStyle: "circle",
        pointRadius: CALM_RADIUS,
        pointHoverRadius: CALM_RADIUS,
        backgroundColor: "transparent",
        borderColor: t.palette[0],
        borderWidth: STROKE,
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

// Barb geometry is in pixels, so convert it to data units with the laid-out scales
const pxLon = (lonMax - lonMin) / (chart.scales.x.right - chart.scales.x.left);
const pxLat = (latMax - latMin) / (chart.scales.y.bottom - chart.scales.y.top);
chart.data.datasets[0].data = windy.flatMap((p) =>
  barbPaths(p).flatMap((path) => [
    ...path.map((o) => ({ x: p.x + o.x * pxLon, y: p.y - o.y * pxLat })),
    gap,
  ]),
);
chart.update();
