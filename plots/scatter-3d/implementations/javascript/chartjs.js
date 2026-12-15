// anyplot.ai
// scatter-3d: 3D Scatter Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (°C)"; // role: x
const ALTITUDE = "Altitude (m)"; // role: y
const HUMIDITY = "Humidity (%)"; // role: z
const PM25 = "PM2.5 (µg/m³)"; // role: color

// Data: air-quality sensor readings, replace this block with your own records
const data = (() => {
  // Deterministic seeded LCG (no Math.random, reproducible across renders)
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 0x100000000;
  };
  const gaussian = (mean, std) => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const clip = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const rows = [];
  for (let i = 0; i < 160; i++) {
    const temperature = clip(gaussian(20, 7), 5, 35);
    const humidity = clip(75 - 0.9 * (temperature - 20) + gaussian(0, 9), 20, 95);
    const altitude = rand() * 2000;
    const pm25 = clip(52 - altitude * 0.021 + (temperature - 20) * 0.35 + gaussian(0, 5), 2, 80);
    rows.push({ [TEMPERATURE]: temperature, [ALTITUDE]: altitude, [HUMIDITY]: humidity, [PM25]: pm25 });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const extent = (key) => {
  const v = data.map((d) => d[key]).filter((x) => x != null);
  return [Math.min(...v), Math.max(...v)];
};
const [TEMP_MIN, TEMP_MAX] = extent(TEMPERATURE);
const [ALT_MIN, ALT_MAX] = extent(ALTITUDE);
const [HUM_MIN, HUM_MAX] = extent(HUMIDITY);
const [PM_MIN, PM_MAX] = extent(PM25);

// --- Isometric 3D -> 2D projection ------------------------------------------
// x = temperature (floor axis), z = humidity (floor axis), y = altitude (vertical).
// Chart.js has no native 3D scale, so the cube is projected with a standard
// 30-degree isometric transform and rendered on Chart.js's own linear x/y axes.
// WORLD_SCALE is enlarged (10 -> 13) so the fixed-pixel chrome (bubble radii,
// axis overshoot, label offsets) consumes a smaller share of the canvas,
// raising the cube's effective fill of the 3200x1800 render.
const WORLD_SCALE = 13;
const AXIS_OVERSHOOT = WORLD_SCALE + 1;
const COS30 = Math.cos(Math.PI / 6);
const SIN30 = Math.sin(Math.PI / 6);
const toWorld = (r) => ({
  wx: ((r[TEMPERATURE] - TEMP_MIN) / (TEMP_MAX - TEMP_MIN)) * WORLD_SCALE,
  wy: ((r[ALTITUDE] - ALT_MIN) / (ALT_MAX - ALT_MIN)) * WORLD_SCALE,
  wz: ((r[HUMIDITY] - HUM_MIN) / (HUM_MAX - HUM_MIN)) * WORLD_SCALE,
});
const project = (wx, wy, wz) => ({ x: (wx - wz) * COS30, y: wy - (wx + wz) * SIN30 });

// --- Imprint sequential ramp (marks stops) for the color variable ---------
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  const mix = [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
  return `rgba(${mix[0]}, ${mix[1]}, ${mix[2]}, ${BUBBLE_ALPHA})`;
};
const BUBBLE_ALPHA = 0.8;

// --- Floor grid (subtle depth cue on the temperature/humidity plane) -------
const GRID_DIVS = [0, WORLD_SCALE * 0.25, WORLD_SCALE * 0.5, WORLD_SCALE * 0.75, WORLD_SCALE];
const gridDatasets = GRID_DIVS.flatMap((v) => [
  { type: "line", data: [project(0, 0, v), project(WORLD_SCALE, 0, v)], borderColor: t.grid, borderWidth: 1, pointRadius: 0, fill: false, tension: 0 },
  { type: "line", data: [project(v, 0, 0), project(v, 0, WORLD_SCALE)], borderColor: t.grid, borderWidth: 1, pointRadius: 0, fill: false, tension: 0 },
]);

// --- Axis spines, overshoot beyond the data range to leave room for labels -
const axisDatasets = [
  { type: "line", data: [project(0, 0, 0), project(AXIS_OVERSHOOT, 0, 0)], borderColor: t.inkSoft, borderWidth: 2, pointRadius: 0, fill: false, tension: 0 },
  { type: "line", data: [project(0, 0, 0), project(0, 0, AXIS_OVERSHOOT)], borderColor: t.inkSoft, borderWidth: 2, pointRadius: 0, fill: false, tension: 0 },
  { type: "line", data: [project(0, 0, 0), project(0, AXIS_OVERSHOOT, 0)], borderColor: t.inkSoft, borderWidth: 2, pointRadius: 0, fill: false, tension: 0 },
];

// --- Data points, painter's-algorithm sorted back-to-front ------------------
// Alpha (~0.8) on the bubble fill reduces overplotting in the densest cluster
// while keeping the border for separation between overlapping bubbles.
const points = data
  .map((r) => {
    const { wx, wy, wz } = toWorld(r);
    const { x, y } = project(wx, wy, wz);
    const frac = (r[PM25] - PM_MIN) / (PM_MAX - PM_MIN);
    return { x, y, r: 4 + frac * 10, depth: wx + wz, color: rampAt(t.seqMarks, frac), raw: r };
  })
  .sort((a, b) => a.depth - b.depth);

const pointsDataset = {
  type: "bubble",
  label: "Sensor readings",
  data: points,
  backgroundColor: points.map((p) => p.color),
  borderColor: t.pageBg,
  borderWidth: 1,
};

// --- Custom plugins (canvas-native, no external libraries) -----------------
const axisLabelPlugin = {
  id: "axisLabels3d",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const toPx = (wx, wy, wz) => {
      const p = project(wx, wy, wz);
      return { px: scales.x.getPixelForValue(p.x), py: scales.y.getPixelForValue(p.y) };
    };
    const label = (main, x, y, align) => {
      ctx.textAlign = align;
      ctx.font = "600 15px sans-serif";
      ctx.fillStyle = t.ink;
      ctx.fillText(main, x, y);
    };
    const TICKS = 4;
    const ticks = (lo, hi, at, dx, dy, align, fmt) => {
      ctx.textAlign = align;
      ctx.font = "14px sans-serif";
      ctx.fillStyle = t.inkSoft;
      for (let k = 1; k < TICKS; k++) {
        const f = k / (TICKS - 1);
        const p = at(f * WORLD_SCALE);
        ctx.fillText(fmt(lo + f * (hi - lo)), p.px + dx, p.py + dy);
      }
    };

    ctx.save();
    ctx.textBaseline = "middle";

    // Extra pixel clearance (vs. the other two labels) because PM2.5 -- and
    // therefore bubble size -- rises with temperature, so the largest bubbles
    // sit closest to this edge of the cube.
    const tempTip = toPx(AXIS_OVERSHOOT, 0, 0);
    label(TEMPERATURE, tempTip.px + 34, tempTip.py, "left");
    ticks(TEMP_MIN, TEMP_MAX, (w) => toPx(w, 0, 0), 16, 22, "center", (v) => v.toFixed(0));

    const humTip = toPx(0, 0, AXIS_OVERSHOOT);
    label(HUMIDITY, humTip.px - 10, humTip.py, "right");
    ticks(HUM_MIN, HUM_MAX, (w) => toPx(0, 0, w), -16, 22, "center", (v) => v.toFixed(0));

    const altTip = toPx(0, AXIS_OVERSHOOT, 0);
    label(ALTITUDE, altTip.px, altTip.py - 22, "center");
    ticks(ALT_MIN, ALT_MAX, (w) => toPx(0, w, 0), -12, 0, "right", (v) => v.toFixed(0));

    ctx.restore();
  },
};

const colorbarPlugin = {
  id: "colorbar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barWidth = 16;
    const barX = chartArea.right + 44;
    const barTop = chartArea.top + 6;
    const barHeight = chartArea.height - 12;

    ctx.save();
    const gradient = ctx.createLinearGradient(0, barTop, 0, barTop + barHeight);
    t.seqMarks.forEach(([p, hex]) => gradient.addColorStop(1 - p, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barTop, barWidth, barHeight);
    ctx.strokeStyle = t.grid;
    ctx.strokeRect(barX, barTop, barWidth, barHeight);

    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (let k = 0; k < 4; k++) {
      const f = k / 3;
      ctx.fillText((PM_MIN + f * (PM_MAX - PM_MIN)).toFixed(0), barX + barWidth + 6, barTop + barHeight * (1 - f));
    }

    ctx.translate(barX + barWidth + 56, barTop + barHeight / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.font = "600 13px sans-serif";
    ctx.fillText(PM25, 0, 0);
    ctx.restore();
  },
};

// --- Mount + chart -----------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const TITLE = "scatter-3d · javascript · chartjs · anyplot.ai";
const TITLE_FONT = TITLE.length > 67 ? Math.max(15, Math.round(22 * (67 / TITLE.length))) : 22;

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...gridDatasets, ...axisDatasets, pointsDataset] },
  plugins: [axisLabelPlugin, colorbarPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 160, bottom: 24, left: 130 } },
    interaction: { mode: "nearest", intersect: true },
    scales: {
      x: { display: false, grid: { display: false } },
      y: { display: false, grid: { display: false } },
    },
    plugins: {
      title: { display: true, text: TITLE, color: t.ink, font: { size: TITLE_FONT, weight: "500" } },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.dataset.type === "bubble",
        callbacks: {
          title: () => "",
          label: (ctx) => {
            const raw = ctx.raw.raw;
            return [
              `${TEMPERATURE}: ${raw[TEMPERATURE].toFixed(1)}`,
              `${HUMIDITY}: ${raw[HUMIDITY].toFixed(0)}`,
              `${ALTITUDE}: ${raw[ALTITUDE].toFixed(0)}`,
              `${PM25}: ${raw[PM25].toFixed(1)}`,
            ];
          },
        },
      },
    },
  },
});
