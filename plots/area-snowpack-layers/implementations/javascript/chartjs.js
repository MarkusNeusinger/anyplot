// anyplot.ai
// area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Constants: grain types in the order of the international classification, with its codes;
// colors follow its convention as closely as the Imprint palette allows
const GRAIN_STYLE = {
  "new snow": { code: "PP", color: t.palette[0] },
  "rounded grains": { code: "RG", color: t.palette[3] },
  "faceted crystals": { code: "FC", color: t.palette[5] },
  "depth hoar": { code: "DH", color: t.palette[2] },
  "surface hoar": { code: "SH", color: t.palette[1] },
  "melt forms": { code: "MF", color: t.palette[4] },
};
const WEAK_LAYER = "surface hoar";

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const LAYER = "Layer"; // role: layer
const BOTTOM = "Layer bottom (cm)"; // role: layer_bottom_cm
const TOP = "Layer top (cm)"; // role: layer_top_cm
const GRAIN = "Grain type"; // role: grain_type

// Data: replace this block with your own records, one object per row
// A small daily snowpack model of the study plot at Lärchenkopf ski area (1,950 m), winter 2025/26.
// Each layer keeps its mass (kg/m², equal to mm of water) and settles to a higher density;
// its thickness is mass / density, and the layers are stacked from the ground in order of formation.
const data = (() => {
  const start = Date.UTC(2025, 10, 1);
  const days = 212; // 1 Nov 2025 to 31 May 2026
  // [day index from 1 Nov, water equivalent in kg/m², new-snow density in kg/m³, grain type]
  const falls = [
    [9, 18, 95, "new snow"], [22, 26, 90, "new snow"], [33, 20, 100, "new snow"],
    [44, 38, 85, "new snow"], [58, 32, 95, "new snow"], [66, 2.2, 120, "surface hoar"],
    [72, 44, 80, "new snow"], [82, 30, 95, "new snow"], [94, 48, 85, "new snow"],
    [106, 28, 100, "new snow"], [119, 42, 90, "new snow"], [131, 34, 100, "new snow"],
    [143, 24, 110, "new snow"], [158, 20, 120, "new snow"], [172, 14, 130, "new snow"],
  ];
  const meltStart = 140;
  const layers = [];
  const rows = [];
  let formed = 0;
  for (let d = 0; d < days; d++) {
    for (const [day, mass, rho, grain] of falls.filter((f) => f[0] === d)) {
      formed += 1;
      layers.push({ id: formed, mass, rho, grain, age: 0, fcAge: 0 });
    }
    // settling: density rises toward its maximum, faster under a heavier overburden
    let above = 0;
    for (let i = layers.length - 1; i >= 0; i--) {
      const L = layers[i];
      const load = above + L.mass / 2;
      const hoar = L.grain === "surface hoar";
      const rhoMax = L.grain === "melt forms" ? 520 : hoar ? 300 : 450;
      L.rho += (rhoMax - L.rho) * (hoar ? 0.4 : 1) * (0.015 + 0.00025 * load);
      above += L.mass;
      L.age += 1;
    }
    // spring melt removes mass from the top of the stack
    let melt = Math.min(24, Math.max(0, 0.4 * (d - meltStart)));
    while (melt > 0 && layers.length) {
      const L = layers[layers.length - 1];
      const take = Math.min(L.mass, melt);
      L.mass -= take;
      melt -= take;
      if (L.mass < 0.05) layers.pop();
    }
    // metamorphism: rounding with age, faceting near the ground under a shallow early-winter snowpack,
    // and melt forms where the wetting front has reached from the surface
    const height = layers.reduce((s, L) => s + (100 * L.mass) / L.rho, 0);
    const wet = d > meltStart ? 3 * (d - meltStart) : 0;
    let base = 0;
    for (const L of layers) {
      const top = base + (100 * L.mass) / L.rho;
      if (wet > 0 && L.age > 2 && top > height - wet) L.grain = "melt forms";
      else if (L.grain === "faceted crystals" && (L.fcAge += 1) > 28 && base < 8) L.grain = "depth hoar";
      else if (L.grain !== "surface hoar" && L.grain !== "depth hoar" && L.grain !== "melt forms") {
        if (d < 61 && height < 60 && top < 22 && L.age > 3) L.grain = "faceted crystals";
        else if (L.grain === "new snow" && (L.age > 6 || L.rho > 165)) L.grain = "rounded grains";
      }
      base = top;
    }
    // one row per layer on every date with snow; edges rounded once so the stack has no gaps
    let edge = 0;
    for (const L of layers) {
      const bottom = Math.round(edge * 10) / 10;
      edge += (100 * L.mass) / L.rho;
      rows.push({
        [DATE]: new Date(start + d * 86400000).toISOString().slice(0, 10),
        [LAYER]: L.id,
        [BOTTOM]: bottom,
        [TOP]: Math.round(edge * 10) / 10,
        [GRAIN]: L.grain,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[BOTTOM] != null && d[TOP] != null);
const dayOf = (d) => d[DATE].slice(0, 10);
const snowDays = [...new Set(rows.map(dayOf))].sort();

// the date axis spans whole months from the first to the last date with snow, in UTC
const first = new Date(snowDays[0]);
const last = new Date(snowDays[snowDays.length - 1]);
const labels = [];
for (
  let ms = Date.UTC(first.getUTCFullYear(), first.getUTCMonth(), 1);
  ms <= Date.UTC(last.getUTCFullYear(), last.getUTCMonth() + 1, 0);
  ms += 86400000
) {
  labels.push(new Date(ms).toISOString().slice(0, 10));
}
const dayLabel = (iso) => `${+iso.slice(8, 10)} ${MONTHS[+iso.slice(5, 7) - 1]}`;

// grain types in classification order, any other type after them with a free Imprint color
const grainOf = (d) => String(d[GRAIN] ?? "unclassified");
const present = new Set(rows.map(grainOf));
const grains = [
  ...Object.keys(GRAIN_STYLE).filter((g) => present.has(g)),
  ...[...present].filter((g) => !(g in GRAIN_STYLE)),
];
const usedColors = new Set(Object.values(GRAIN_STYLE).map((s) => s.color));
const spareColors = t.palette.filter((c) => !usedColors.has(c));
const styleOf = (g) => GRAIN_STYLE[g] ?? { code: "", color: spareColors[grains.filter((x) => !(x in GRAIN_STYLE)).indexOf(g)] };
const legendName = (g) => `${g.charAt(0).toUpperCase()}${g.slice(1)}${styleOf(g).code ? ` (${styleOf(g).code})` : ""}`;

// snow height: the top of the stack; 0 on a snowless day next to snow, so the outline drops to the ground
const heightByDay = new Map();
for (const d of rows) heightByDay.set(dayOf(d), Math.max(heightByDay.get(dayOf(d)) ?? 0, d[TOP]));
const snowHeight = labels.map((iso, i) =>
  heightByDay.has(iso) ? heightByDay.get(iso) : heightByDay.has(labels[i - 1]) || heightByDay.has(labels[i + 1]) ? 0 : null,
);

// the weak layer to label: the first surface hoar layer that a later layer buries
const hoarLayers = [...new Set(rows.filter((d) => grainOf(d) === WEAK_LAYER).map((d) => d[LAYER]))].sort((a, b) => a - b);
const weak = hoarLayers
  .map((layer) => {
    const own = rows.filter((d) => d[LAYER] === layer && grainOf(d) === WEAK_LAYER).sort((a, b) => dayOf(a).localeCompare(dayOf(b)));
    const buried = own.find((r) => rows.some((d) => dayOf(d) === dayOf(r) && d[BOTTOM] >= r[TOP] && d[LAYER] !== layer));
    if (!buried) return null;
    const after = own.filter((r) => dayOf(r) >= dayOf(buried));
    return { buried, after };
  })
  .find((w) => w);

const heightUnit = (TOP.match(/\(([^)]*)\)\s*$/) || [])[1];
const title = `Lärchenkopf Ski Area 1,950 m, Winter 2025/26 · area-snowpack-layers · javascript · chartjs · anyplot.ai`;

// vertical gridlines stand at the first day of each month, in the middle of that day's column
const monthIdx = labels.map((iso, i) => (iso.endsWith("-01") ? i : -1)).filter((i) => i >= 0);
const monthGrid = {
  id: "monthGrid",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    for (const i of monthIdx) {
      const x = Math.round(scales.x.getPixelForValue(i)) + 0.5;
      ctx.beginPath();
      ctx.moveTo(x, chartArea.top);
      ctx.lineTo(x, chartArea.bottom);
      ctx.stroke();
    }
    ctx.restore();
  },
};

const weakLabel = {
  id: "weakLayerLabel",
  afterDatasetsDraw(chart) {
    if (!weak) return;
    const { ctx, chartArea, scales } = chart;
    const lines = ["Surface hoar,", `buried ${dayLabel(dayOf(weak.buried))}`];
    ctx.save();
    ctx.font = "600 16px sans-serif";
    const w = Math.max(...lines.map((l) => ctx.measureText(l).width));
    const xOf = (iso) => scales.x.getPixelForValue(labels.indexOf(iso));
    const gridX = monthIdx.map((i) => scales.x.getPixelForValue(i));
    const jump = (iso) => {
      const i = labels.indexOf(iso);
      return [-3, -2, -1, 0, 1, 2, 3].map((o) => i + o).some((k) => (heightByDay.get(labels[k]) ?? 0) - (heightByDay.get(labels[k - 1]) ?? 0) > 1.5);
    };
    // a drop point whose label span crosses no gridline and whose column is not next to a snowfall edge
    const place = (r) => {
      const px = xOf(dayOf(r));
      const lx = px - 20;
      if (lx < chartArea.left + 6 || lx + w > chartArea.right - 6) return null;
      if (gridX.some((g) => g > lx - 8 && g < lx + w + 8) || gridX.some((g) => Math.abs(g - px) < 8)) return null;
      const peak = Math.max(...labels.filter((_, i) => scales.x.getPixelForValue(i) >= lx - 20 && scales.x.getPixelForValue(i) <= lx + w + 20).map((s) => heightByDay.get(s) ?? 0));
      const ly = Math.max(chartArea.top + 44, scales.y.getPixelForValue(peak) - 24);
      // ly is the baseline of the second line
      return { px, lx, ly, r, near: jump(dayOf(r)) };
    };
    const options = weak.after.map(place).filter(Boolean);
    const pick = options.find((o) => !o.near) ?? options[0];
    if (!pick) return;
    const { px, lx, ly, r } = pick;
    const py = scales.y.getPixelForValue((r[BOTTOM] + r[TOP]) / 2);
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(px, ly + 6);
    ctx.lineTo(px, py);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(px, py, 3.5, 0, 2 * Math.PI);
    ctx.fillStyle = t.ink;
    ctx.fill();
    ctx.textBaseline = "bottom";
    ctx.fillText(lines[0], lx, ly - 20);
    ctx.fillText(lines[1], lx, ly);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  data: {
    labels,
    datasets: [
      {
        type: "line",
        label: "Snow height",
        data: snowHeight,
        borderColor: t.ink,
        borderWidth: 2.5,
        pointRadius: 0,
        pointHoverRadius: 0,
        pointStyle: "line",
        stepped: "middle",
        spanGaps: false,
        order: 0,
      },
      ...grains.map((g) => ({
        type: "bar",
        label: legendName(g),
        data: rows.filter((d) => grainOf(d) === g).map((d) => ({ x: dayOf(d), y: [d[BOTTOM], d[TOP]], layer: d[LAYER] })),
        backgroundColor: styleOf(g).color,
        borderWidth: 0,
        inflateAmount: 1,
        grouped: false,
        barPercentage: 1,
        categoryPercentage: 1,
        pointStyle: "rect",
        order: g === WEAK_LAYER ? 0.5 : 1,
      })),
    ],
  },
  plugins: [monthGrid, weakLabel],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 28, bottom: 8, left: 12 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: Math.max(15, Math.round(22 * Math.min(1, 67 / title.length))), weight: "600" },
        padding: { top: 6, bottom: 10 },
      },
      legend: {
        position: "top",
        labels: { sort: (a, b) => a.datasetIndex - b.datasetIndex, color: t.ink, font: { size: 15 }, usePointStyle: true, boxWidth: 14, padding: 18 },
      },
      tooltip: {
        callbacks: {
          label: (ctx) =>
            ctx.dataset.type === "line"
              ? `Snow height: ${ctx.parsed.y} ${heightUnit ?? ""}`
              : `${ctx.dataset.label}, layer ${ctx.raw.layer}: ${ctx.raw.y[0]}–${ctx.raw.y[1]} ${heightUnit ?? ""}`,
        },
      },
    },
    scales: {
      x: {
        type: "category",
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          autoSkip: false,
          maxRotation: 0,
          callback: (v, i) => (labels[i].endsWith("-01") ? `${MONTHS[+labels[i].slice(5, 7) - 1]} ${labels[i].slice(0, 4)}` : null),
        },
        grid: { display: false },
        border: { color: t.inkSoft },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: true,
        min: 0,
        grace: "10%",
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
        title: {
          display: true,
          text: heightUnit ? `Height above ground (${heightUnit})` : "Height above ground",
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
