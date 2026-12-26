// anyplot.ai
// scatter-3d: 3D Scatter Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EAST = "East (m)"; // role: x
const NORTH = "North (m)"; // role: y
const ALTITUDE = "Altitude (m)"; // role: z
const PM25 = "PM2.5 (µg/m³)"; // role: color

// Data: drone samples of a smoke plume, replace this block with your own records
const data = (() => {
  // Deterministic seeded LCG (no Math.random, reproducible across renders)
  let seed = 7;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 0x100000000;
  };
  const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  const clip = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const rows = [];
  for (let i = 0; i < 160; i++) {
    // Progress along the plume: it rises, widens and thins out as it drifts north-east
    const s = (i + rand()) / 160;
    const east = clip(70 + 680 * s + gaussian() * (12 + 50 * s), 10, 790);
    const north = clip(45 + 480 * s + gaussian() * (10 + 42 * s), 10, 590);
    const altitude = clip(6 + 105 * Math.pow(s, 0.9) + gaussian() * (2 + 8 * s), 1, 119);
    const pm25 = 60 - 50 * s + gaussian() * 6;
    rows.push({ [EAST]: east, [NORTH]: north, [ALTITUDE]: altitude, [PM25]: pm25 });
  }
  // Stretch the concentration onto 5..60 and keep one decimal
  const lo = Math.min(...rows.map((r) => r[PM25]));
  const hi = Math.max(...rows.map((r) => r[PM25]));
  return rows.map((r) => ({
    [EAST]: Math.round(r[EAST]),
    [NORTH]: Math.round(r[NORTH]),
    [ALTITUDE]: Math.round(r[ALTITUDE] * 10) / 10,
    [PM25]: Math.round((5 + (55 * (r[PM25] - lo)) / (hi - lo)) * 10) / 10,
  }));
})();

// Plot: reads only data and the constants above
const ALT_STRETCH = 3; // one scale for the height: 3x the horizontal scale
const AZIMUTH = (25 * Math.PI) / 180; // viewing direction, east runs right and north runs away
const ELEVATION = (24 * Math.PI) / 180; // seen from above

const rows = data.filter((d) => [EAST, NORTH, ALTITUDE, PM25].every((k) => Number.isFinite(d[k])));
const column = (key) => rows.map((d) => d[key]);

// Round axis limits and ticks (a step of 1, 2, 2.5, 4, 5 or 10 times a power of ten)
const niceAxis = (values, count) => {
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const raw = (hi - lo) / count || 1;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 4, 5, 10].map((m) => m * mag).find((m) => m >= raw);
  const first = Math.floor(lo / step + 1e-9);
  const last = Math.ceil(hi / step - 1e-9);
  const ticks = Array.from({ length: last - first + 1 }, (_, k) => +((first + k) * step).toPrecision(8));
  return { lo: ticks[0], hi: ticks[ticks.length - 1], ticks };
};
const E = niceAxis(column(EAST), 4);
const N = niceAxis(column(NORTH), 4);
const A = niceAxis(column(ALTITUDE), 4);
const pmValues = column(PM25);
const PM_MIN = Math.min(...pmValues);
const PM_MAX = Math.max(...pmValues);
const pmTicks = [
  PM_MIN,
  ...Array.from({ length: Math.ceil(PM_MAX / 10) + 1 }, (_, k) => k * 10).filter(
    (v) => v > PM_MIN + 0.05 * (PM_MAX - PM_MIN) && v < PM_MAX - 0.05 * (PM_MAX - PM_MIN)
  ),
  PM_MAX,
];

// Oblique projection: x = screen right, y = screen up, depth = distance from the viewer
const project = (e, n, a) => ({
  x: e * Math.cos(AZIMUTH) + n * Math.sin(AZIMUTH),
  y: ALT_STRETCH * a * Math.cos(ELEVATION) + (n * Math.cos(AZIMUTH) - e * Math.sin(AZIMUTH)) * Math.sin(ELEVATION),
});
const depth = (e, n) => n * Math.cos(AZIMUTH) - e * Math.sin(AZIMUTH);

// Fit the projected box into the chart area with equal pixels per unit on both screen axes
const SIZE = window.ANYPLOT_SIZE || { width: 1600, height: 900 };
const PAD = { top: 50, right: 215, bottom: 76, left: 112 };
const corners = [E.lo, E.hi].flatMap((e) => [N.lo, N.hi].flatMap((n) => [A.lo, A.hi].map((a) => project(e, n, a))));
const xs = corners.map((p) => p.x);
const ys = corners.map((p) => p.y);
const boxW = Math.max(...xs) - Math.min(...xs);
const boxH = Math.max(...ys) - Math.min(...ys);
const areaW = SIZE.width - PAD.left - PAD.right;
const areaH = SIZE.height - PAD.top - PAD.bottom - 44; // 44: title block
const unit = Math.min(areaW / boxW, areaH / boxH);
const midX = (Math.max(...xs) + Math.min(...xs)) / 2;
const midY = (Math.max(...ys) + Math.min(...ys)) / 2;

// Imprint sequential ramp (marks stops) for the color variable
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const withAlpha = (hex, alpha) => {
  const ch = (k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  return `rgba(${ch(0)}, ${ch(1)}, ${ch(2)}, ${alpha})`;
};

// Faint grid on the floor and the two far walls (the far corner is west-north)
const gridLine = (p, q) => ({
  type: "line",
  data: [project(...p), project(...q)],
  borderColor: t.grid,
  borderWidth: 1,
  pointRadius: 0,
  fill: false,
  tension: 0,
  order: 5,
});
const gridDatasets = [
  ...E.ticks.map((e) => gridLine([e, N.lo, A.lo], [e, N.hi, A.lo])),
  ...N.ticks.map((n) => gridLine([E.lo, n, A.lo], [E.hi, n, A.lo])),
  ...N.ticks.map((n) => gridLine([E.lo, n, A.lo], [E.lo, n, A.hi])),
  ...A.ticks.map((a) => gridLine([E.lo, N.lo, a], [E.lo, N.hi, a])),
  ...E.ticks.map((e) => gridLine([e, N.hi, A.lo], [e, N.hi, A.hi])),
  ...A.ticks.map((a) => gridLine([E.lo, N.hi, a], [E.hi, N.hi, a])),
];

// Axis lines along the three near edges
const axisLine = (p, q) => ({
  type: "line",
  data: [project(...p), project(...q)],
  borderColor: t.inkSoft,
  borderWidth: 2.5,
  pointRadius: 0,
  fill: false,
  tension: 0,
  order: 4,
});
const axisDatasets = [
  axisLine([E.lo, N.lo, A.lo], [E.hi, N.lo, A.lo]),
  axisLine([E.hi, N.lo, A.lo], [E.hi, N.hi, A.lo]),
  axisLine([E.lo, N.lo, A.lo], [E.lo, N.lo, A.hi]),
];

// Far points first, so near points are drawn on top
const sorted = [...rows].sort((a, b) => depth(b[EAST], b[NORTH]) - depth(a[EAST], a[NORTH]));
const MARKER = 7;
const shadowDataset = {
  type: "scatter",
  label: "Floor shadow",
  data: sorted.map((d) => project(d[EAST], d[NORTH], A.lo)),
  pointRadius: MARKER - 1,
  pointHoverRadius: MARKER - 1,
  backgroundColor: withAlpha(t.ink, 0.16),
  borderWidth: 0,
  order: 3,
};
const pointsDataset = {
  type: "scatter",
  label: "Drone samples",
  data: sorted.map((d) => ({ ...project(d[EAST], d[NORTH], d[ALTITUDE]), raw: d })),
  pointRadius: MARKER,
  pointHoverRadius: MARKER,
  backgroundColor: sorted.map((d) => rampAt(t.seqMarks, (d[PM25] - PM_MIN) / (PM_MAX - PM_MIN || 1))),
  borderColor: t.pageBg,
  borderWidth: 1.5,
  order: 0,
};

// Tick marks, tick labels and axis titles
const axisLabelPlugin = {
  id: "axisLabels3d",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (e, n, a) => {
      const p = project(e, n, a);
      return [scales.x.getPixelForValue(p.x), scales.y.getPixelForValue(p.y)];
    };
    const fmt = (v) => String(+v.toPrecision(6));
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;

    E.ticks.forEach((e) => {
      const [x, y] = px(e, N.lo, A.lo);
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x, y + 7);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(fmt(e), x, y + 21);
    });
    N.ticks.forEach((n) => {
      const [x, y] = px(E.hi, n, A.lo);
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + 7, y);
      ctx.stroke();
      ctx.textAlign = "left";
      ctx.fillText(fmt(n), x + 13, y);
    });
    A.ticks.forEach((a) => {
      const [x, y] = px(E.lo, N.lo, a);
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x - 7, y);
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(fmt(a), x - 13, y);
    });

    ctx.fillStyle = t.ink;
    ctx.font = "600 17px sans-serif";
    const [ex, ey] = px((E.lo + E.hi) / 2, N.lo, A.lo);
    ctx.textAlign = "center";
    ctx.fillText(EAST, ex, ey + 50);
    const [nx, ny] = px(E.hi, (N.lo + N.hi) / 2, A.lo);
    ctx.textAlign = "left";
    ctx.fillText(NORTH, nx + 58, ny);
    const [ax, ay] = px(E.lo, N.lo, (A.lo + A.hi) / 2);
    ctx.translate(ax - 66, ay);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillText(`${ALTITUDE}, stretched ${ALT_STRETCH}×`, 0, 0);
    ctx.restore();
  },
};

// Color bar for the PM2.5 values, with round ticks and both end values
const colorbarPlugin = {
  id: "colorbar",
  afterDraw(chart) {
    const { ctx, scales } = chart;
    const barWidth = 24;
    const barX = scales.x.getPixelForValue(midX + boxW / 2) + 96;
    const barTop = scales.y.getPixelForValue(midY + boxH / 2) + 20;
    const barBottom = scales.y.getPixelForValue(midY - boxH / 2) - 20;
    const barHeight = barBottom - barTop;

    ctx.save();
    const gradient = ctx.createLinearGradient(0, barTop, 0, barBottom);
    t.seqMarks.forEach(([p, hex]) => gradient.addColorStop(1 - p, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barTop, barWidth, barHeight);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barTop, barWidth, barHeight);

    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    pmTicks.forEach((v) => {
      const y = barBottom - ((v - PM_MIN) / (PM_MAX - PM_MIN || 1)) * barHeight;
      ctx.beginPath();
      ctx.moveTo(barX + barWidth, y);
      ctx.lineTo(barX + barWidth + 6, y);
      ctx.stroke();
      ctx.fillText(String(+v.toPrecision(6)), barX + barWidth + 11, y);
    });

    ctx.translate(barX + barWidth + 66, barTop + barHeight / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.font = "600 17px sans-serif";
    ctx.fillText(PM25, 0, 0);
    ctx.restore();
  },
};

// Mount + chart
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const TITLE = "Smoke Plume · scatter-3d · javascript · chartjs · anyplot.ai";
const TITLE_FONT = TITLE.length > 67 ? Math.max(15, Math.round(22 * (67 / TITLE.length))) : 22;

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...gridDatasets, ...axisDatasets, shadowDataset, pointsDataset] },
  plugins: [axisLabelPlugin, colorbarPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 0, right: PAD.right, bottom: PAD.bottom, left: PAD.left } },
    interaction: { mode: "nearest", intersect: true },
    scales: {
      x: { display: false, grid: { display: false }, min: midX - areaW / unit / 2, max: midX + areaW / unit / 2 },
      y: { display: false, grid: { display: false }, min: midY - areaH / unit / 2, max: midY + areaH / unit / 2 },
    },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: TITLE_FONT, weight: "500" },
        padding: { top: 10, bottom: 8 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.dataset.label === "Drone samples",
        callbacks: {
          title: () => "",
          label: (ctx) => {
            const raw = ctx.raw.raw;
            return [
              `${EAST}: ${raw[EAST].toFixed(0)}`,
              `${NORTH}: ${raw[NORTH].toFixed(0)}`,
              `${ALTITUDE}: ${raw[ALTITUDE].toFixed(1)}`,
              `${PM25}: ${raw[PM25].toFixed(1)}`,
            ];
          },
        },
      },
    },
  },
});
