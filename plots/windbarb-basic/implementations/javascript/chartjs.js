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

// --- Wind barb rendering plugin ----------------------------------------------
const STAFF_LEN = 76; // px, station to barb tip
const BARB_LEN = 20; // px, feather length
const BARB_SPACING = 15; // px, spacing between feathers along the staff
const PENNANT_WIDTH = 16; // px, base width of a 50kt pennant along the staff
const CALM_RADIUS = 6; // px, open circle for calm winds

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

const windBarbPlugin = {
  id: "windBarbPlugin",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const meta = chart.getDatasetMeta(0);
    const pts = chart.data.datasets[0].data;

    ctx.save();
    ctx.strokeStyle = t.palette[0];
    ctx.fillStyle = t.palette[0];
    ctx.lineWidth = 2.5;
    ctx.lineCap = "round";

    pts.forEach((point, i) => {
      const cx = meta.data[i].x;
      const cy = meta.data[i].y;
      const speed = Math.sqrt(point.u * point.u + point.v * point.v);

      // Calm winds: open circle, no staff (spec: < 2.5 knots).
      if (speed < 2.5) {
        ctx.beginPath();
        ctx.arc(cx, cy, CALM_RADIUS, 0, 2 * Math.PI);
        ctx.stroke();
        return;
      }

      // Staff points FROM the direction the wind blows (opposite of the
      // (u, v) motion vector). Canvas y grows downward, so a northward (+v)
      // component maps to a negative screen dy.
      const staffDir = { x: -point.u / speed, y: point.v / speed };
      const tip = { x: cx + staffDir.x * STAFF_LEN, y: cy + staffDir.y * STAFF_LEN };

      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(tip.x, tip.y);
      ctx.stroke();

      // Feathers lean outward, away from the station (120° from the staff base), consistently on one side.
      const barbDir = rotate(staffDir, 60);
      const attach = (dist) => ({
        x: cx + staffDir.x * dist,
        y: cy + staffDir.y * dist,
      });

      const { pennants, fullBarbs, halfBarb } = decomposeKnots(speed);
      let dist = STAFF_LEN;

      for (let p = 0; p < pennants; p += 1) {
        const base1 = attach(dist);
        const base2 = attach(dist - PENNANT_WIDTH);
        const mid = { x: (base1.x + base2.x) / 2, y: (base1.y + base2.y) / 2 };
        const apex = { x: mid.x + barbDir.x * BARB_LEN, y: mid.y + barbDir.y * BARB_LEN };
        ctx.beginPath();
        ctx.moveTo(base1.x, base1.y);
        ctx.lineTo(base2.x, base2.y);
        ctx.lineTo(apex.x, apex.y);
        ctx.closePath();
        ctx.fill();
        dist -= PENNANT_WIDTH;
      }

      for (let b = 0; b < fullBarbs; b += 1) {
        const p0 = attach(dist);
        const p1 = { x: p0.x + barbDir.x * BARB_LEN, y: p0.y + barbDir.y * BARB_LEN };
        ctx.beginPath();
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
        ctx.stroke();
        dist -= BARB_SPACING;
      }

      if (halfBarb) {
        const p0 = attach(dist);
        const p1 = { x: p0.x + barbDir.x * BARB_LEN * 0.5, y: p0.y + barbDir.y * BARB_LEN * 0.5 };
        ctx.beginPath();
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
        ctx.stroke();
      }
    });

    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Surface stations",
        data: points,
        pointRadius: 0,
        showLine: false,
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
  plugins: [windBarbPlugin],
});
