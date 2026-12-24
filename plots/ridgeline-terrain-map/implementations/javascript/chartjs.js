// anyplot.ai
// ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0]; // Imprint palette position 1 — one line color for every profile

// Constants
const RIDGE_RISE = 14; // the highest point rises this many profile spacings above its baseline

// Columns: set these to your data's column names
const X_KM = "Distance east (km)"; // role: x_km
const Y_KM = "Distance north (km)"; // role: y_km
const ELEVATION = "Elevation (m)"; // role: elevation_m

// Data: replace this block with your own records, one object per row
// An invented island with a flat-topped hillfort ringed by a rampart, a central range and a crater lake
const data = (() => {
  let seed = 20261224;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const waves = Array.from({ length: 7 }, (_, k) => ({
    fx: (0.25 + rand() * 0.4) * (k + 1),
    fy: (0.2 + rand() * 0.35) * (k + 1),
    phase: rand() * 2 * Math.PI,
    amp: 75 / (k + 1),
  }));
  const peaks = [
    { x: 20, y: 22, s: 2.4, h: 1250 },
    { x: 24, y: 23.5, s: 1.8, h: 980 },
    { x: 16, y: 20.5, s: 2.0, h: 820 },
    { x: 28.5, y: 24, s: 2.2, h: 760 },
    { x: 11, y: 15, s: 2.6, h: 520 },
    { x: 37, y: 20, s: 2.4, h: 640 },
    { x: 41, y: 14, s: 1.8, h: 380 },
    { x: 18, y: 9, s: 2.2, h: 420 },
  ];
  const fort = { x: 32, y: 10.5, s: 1.6, h: 520, top: 360, ring: 1.1 };
  const lake = { x: 25, y: 14.5, rx: 2.6, ry: 1.3, level: 120 };
  const records = [];
  for (let row = 0; row < 64; row++) {
    const y = 2 + row * 0.5;
    for (let col = 0; col < 260; col++) {
      const x = col * 0.2;
      const coast = 1 - ((x - 25) / 23) ** 2 - ((y - 17.5) / 13.5) ** 2;
      let h = 160 * coast;
      for (const p of peaks) h += p.h * Math.exp(-((x - p.x) ** 2 + (y - p.y) ** 2) / (2 * p.s ** 2));
      for (const w of waves) h += w.amp * Math.sin(w.fx * x + w.fy * y + w.phase);
      const fd = Math.hypot(x - fort.x, y - fort.y);
      h += Math.min(fort.h * Math.exp(-(fd ** 2) / (2 * fort.s ** 2)), fort.top);
      h += 60 * Math.exp(-((fd - fort.ring) ** 2) / 0.04);
      h -= 250 * Math.exp(-((x - lake.x) ** 2 / lake.rx ** 2 + (y - lake.y) ** 2 / lake.ry ** 2));
      const lakeDist = Math.hypot((x - lake.x) / lake.rx, (y - lake.y) / lake.ry);
      // The lake lies in a hollow: the shore is never below the water, and the land climbs away from it
      if (lakeDist > 1 && lakeDist < 1.7) h = Math.max(h, lake.level + 70 * (lakeDist - 1));
      const elevation = lakeDist <= 1 ? lake.level : coast > 0 && h > 0 ? Math.round(h) : null;
      records.push({ [X_KM]: Math.round(x * 10) / 10, [Y_KM]: y, [ELEVATION]: elevation });
    }
  }
  return records;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[X_KM] != null && d[Y_KM] != null);
const norths = [...new Set(rows.map((d) => d[Y_KM]))].sort((a, b) => a - b);
const spacing = norths.length > 1 ? (norths[norths.length - 1] - norths[0]) / (norths.length - 1) : 1;
const elevations = rows.map((d) => d[ELEVATION]).filter((v) => v != null);
const topElevation = elevations.reduce((a, b) => Math.max(a, b), 0) || 1;
const lift = (RIDGE_RISE * spacing) / (topElevation || 1); // page km per metre of height, one scale for all
const xs = rows.map((d) => d[X_KM]);
const extent = (values) => values.reduce(([lo, hi], v) => [Math.min(lo, v), Math.max(hi, v)], [Infinity, -Infinity]);
const [west, east] = extent(xs);

// Southern profiles come first: Chart.js paints the first dataset last, so a nearer ridge covers the ones behind
const datasets = norths.map((north) => ({
  label: `${Y_KM}: ${north}`,
  data: rows
    .filter((d) => d[Y_KM] === north)
    .sort((a, b) => a[X_KM] - b[X_KM])
    .map((d) => ({ x: d[X_KM], y: d[ELEVATION] == null ? null : north + d[ELEVATION] * lift })),
  borderColor: BRAND,
  borderWidth: 1.6,
  backgroundColor: t.pageBg,
  fill: { value: north },
  pointRadius: 0,
  pointHoverRadius: 0,
  spanGaps: false,
  tension: 0,
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Hillfort Isle · ridgeline-terrain-map · javascript · chartjs · anyplot.ai";
const notes = (ratio) => [
  "Invented landscape: an island computed from Gaussian peaks and smooth noise, not a real place",
  `Vertical exaggeration ${ratio}× (page length of 1 km of height ÷ page length of 1 km west to east)`,
];

const chart = new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 40, right: 40, top: 8, bottom: 8 } },
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: Math.round(22 * Math.min(1, 67 / title.length)) }, padding: { top: 6, bottom: 6 } },
      subtitle: { display: true, position: "bottom", text: notes("…"), color: t.inkSoft, font: { size: 15 }, padding: { top: 10 } },
      legend: { display: false },
      tooltip: { callbacks: { label: (c) => `${X_KM}: ${c.parsed.x}` } },
    },
    scales: {
      x: { type: "linear", display: false, min: west, max: east },
      y: {
        type: "linear",
        display: false,
        min: norths[0] - spacing,
        max: extent(datasets.flatMap((s) => s.data.map((p) => p.y ?? s.fill.value)))[1] + spacing,
      },
    },
  },
});

// The exaggeration depends on the laid-out chart area, so it is measured on the drawn scales
const sx = chart.scales.x;
const sy = chart.scales.y;
const pxPerKmEast = sx.getPixelForValue(1) - sx.getPixelForValue(0);
const pxPerKmHeight = (sy.getPixelForValue(0) - sy.getPixelForValue(1)) * lift * 1000;
chart.options.plugins.subtitle.text = notes((pxPerKmHeight / pxPerKmEast).toFixed(1));
chart.update();
