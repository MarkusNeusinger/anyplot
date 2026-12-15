// anyplot.ai
// ice-basic: Individual Conditional Expectation (ICE) Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const TIER_LABELS = ["Lower-quality houses (ICE)", "Mid-quality houses (ICE)", "Higher-quality houses (ICE)"];
const PDP_LABEL = "Average effect (PDP)";

// Columns: set these to your data's column names
const OBSERVATION = "House"; // role: observation_id
const SQFT = "Square Footage"; // role: feature_value
const PRICE = "Predicted Sale Price"; // role: prediction
const QUALITY = "Build quality index (0-1)"; // role: extra

// Data: replace this block with your own records, one object per house and grid value
// House price predictions from a GradientBoostingRegressor as square footage
// varies, for 70 individual houses. Each house has its own latent "quality"
// level that governs how quickly the size effect on price saturates.
let seed = 42;
function lcg() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const N_OBSERVATIONS = 70;
const N_GRID_POINTS = 60;
const SQFT_MIN = 800;
const SQFT_MAX = 3600;
const houses = Array.from({ length: N_OBSERVATIONS }, () => ({
  basePrice: 140000 + lcg() * 60000,
  quality: lcg(),
  amplitude: 220000 + lcg() * 120000,
}));
const data = houses.flatMap((house, id) =>
  Array.from({ length: N_GRID_POINTS }, (_, i) => {
    const sqft = SQFT_MIN + (i / (N_GRID_POINTS - 1)) * (SQFT_MAX - SQFT_MIN);
    const decay = 0.0025 - house.quality * 0.0016; // higher quality -> slower saturation
    const sizeEffect = house.amplitude * (1 - Math.exp(-decay * (sqft - SQFT_MIN)));
    return { [OBSERVATION]: id + 1, [SQFT]: sqft, [PRICE]: house.basePrice + sizeEffect, [QUALITY]: house.quality };
  }),
);

// Plot: reads only data and the constants above
const hexToRgba = (hex, alpha) => {
  const value = parseInt(hex.slice(1), 16);
  return `rgba(${(value >> 16) & 255}, ${(value >> 8) & 255}, ${value & 255}, ${alpha})`;
};

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// One curve per observation, in order of appearance
const curves = new Map();
data.forEach((d) => {
  if (!curves.has(d[OBSERVATION])) curves.set(d[OBSERVATION], []);
  curves.get(d[OBSERVATION]).push(d);
});
const grid = [...new Set(data.map((d) => d[SQFT]))];
const xMin = Math.min(...grid);
const xMax = Math.max(...grid);

// Color-code the bundle by build quality terciles; grouping by tier keeps the
// first dataset (and legend swatch) in the brand green
const tierOf = (quality) => (quality < 1 / 3 ? 0 : quality < 2 / 3 ? 1 : 2);
const tiers = TIER_LABELS.map((_, k) => [...curves.values()].filter((rows) => tierOf(rows[0][QUALITY]) === k));

// Quality tiers are ordered: three steps of the sequential marks ramp, low to high
const tierColors = TIER_LABELS.map((_, k) => rampAt(t.seqMarks, k / (TIER_LABELS.length - 1)));

const iceDatasets = tiers.flatMap((rowsOfTier, k) =>
  rowsOfTier.map((rows, j) => ({
    label: j === 0 ? TIER_LABELS[k] : "",
    data: rows.map((d) => ({ x: d[SQFT], y: d[PRICE] })),
    borderColor: hexToRgba(tierColors[k], 0.22),
    borderWidth: 1.5,
    pointRadius: 0,
    fill: false,
    tension: 0.3,
  })),
);

const pdpDataset = {
  label: PDP_LABEL,
  data: grid.map((sqft) => {
    const rows = data.filter((d) => d[SQFT] === sqft);
    return { x: sqft, y: rows.reduce((sum, d) => sum + d[PRICE], 0) / rows.length };
  }),
  borderColor: t.ink,
  borderWidth: 4,
  pointRadius: 0,
  fill: false,
  tension: 0.3,
};

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [...iceDatasets, pdpDataset],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "ice-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "line",
          filter: (item) => item.text !== "",
          // legend glyphs of the translucent tier lines are drawn opaque so they key the colors
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) => {
              const k = TIER_LABELS.indexOf(item.text);
              return k < 0 ? item : { ...item, strokeStyle: tierColors[k], lineWidth: 3 };
            }),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: SQFT, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `$${(value / 1000).toFixed(0)}k`,
        },
        grid: { color: t.grid },
        title: { display: true, text: PRICE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
