// anyplot.ai
// boxen-basic: Basic Boxen Plot (Letter-Value Plot)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const NUM_LEVELS = 5; // fourths, eighths, sixteenths, 32nds, 64ths
const THICKNESS = [104, 82, 62, 44, 28]; // bar width in px, level 0 (fourths) -> level 4 (64ths)
const ALPHA = [1, 0.8, 0.62, 0.5, 0.4];

// Columns: set these to your data's column names
const SERVICE = "Service Endpoint"; // role: category
const RESPONSE = "Response Time (ms)"; // role: value

// Data: replace this block with your own records, one object per request
const data = (() => {
  // Deterministic PRNG (LCG) + Box-Muller normal sampler
  const makeLcg = (seed) => {
    let state = seed >>> 0;
    return () => {
      state = (Math.imul(1664525, state) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  };
  const randNormal = (rng) => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // 1200 requests per backend service: enough that a boxen plot's extra
  // letter values reveal real tail behavior
  const services = [
    { name: "API Gateway", meanLog: Math.log(90), sigmaLog: 0.35, seed: 11 },
    { name: "Auth Service", meanLog: Math.log(60), sigmaLog: 0.45, seed: 23 },
    { name: "Database", meanLog: Math.log(180), sigmaLog: 0.55, seed: 37 },
    { name: "Cache Layer", meanLog: Math.log(35), sigmaLog: 0.4, seed: 53 },
  ];
  return services.flatMap((svc) => {
    const rng = makeLcg(svc.seed);
    return Array.from({ length: 1200 }, () => ({
      [SERVICE]: svc.name,
      [RESPONSE]: Math.exp(svc.meanLog + svc.sigmaLog * randNormal(rng)),
    }));
  });
})();

// Plot: reads only data and the constants above
const hexToRgba = (hex, alpha) => {
  const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// Opaque shade of a hex color laid over the page color at the given alpha, so a
// level keeps the look of its translucent swatch without letting boxes shine through
const mixOnPage = (hex, alpha, pageHex) => {
  const channel = (h, k) => parseInt(h.slice(k, k + 2), 16);
  const [r, g, b] = [1, 3, 5].map((k) => Math.round(alpha * channel(hex, k) + (1 - alpha) * channel(pageHex, k)));
  return `rgb(${r}, ${g}, ${b})`;
};

// Letter values (Tukey depths) of a sorted sample, from the fourths outward
const letterValues = (sorted, numLevels) => {
  const n = sorted.length;
  const boxes = [];
  let depth = (n + 1) / 2;
  for (let level = 0; level < numLevels; level++) {
    depth = (Math.floor(depth) + 1) / 2;
    const loIdx = Math.max(0, Math.floor(depth) - 1);
    const hiIdx = Math.min(n - 1, n - Math.floor(depth));
    const coverage = Math.round((1 - (2 * depth) / (n + 1)) * 100);
    boxes.push({ lo: sorted[loIdx], hi: sorted[hiIdx], coverage });
  }
  return boxes;
};

const medianOf = (sorted) => {
  const n = sorted.length;
  return n % 2 === 1 ? sorted[(n - 1) / 2] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2;
};

const services = [...new Set(data.map((d) => d[SERVICE]))];
const perService = services.map((name, i) => {
  const values = data
    .filter((d) => d[SERVICE] === name && d[RESPONSE] != null)
    .map((d) => d[RESPONSE])
    .sort((a, b) => a - b);
  const boxes = letterValues(values, NUM_LEVELS);
  const outermost = boxes[NUM_LEVELS - 1];
  const jitterRng = ((s) => () => ((s = (Math.imul(1664525, s) + 1013904223) >>> 0) / 4294967296))((i + 1) * 997);
  const outliers = values
    .filter((v) => v < outermost.lo || v > outermost.hi)
    .map((v) => ({ x: i + 1 + (jitterRng() - 0.5) * 0.32, y: v }));
  return { catX: i + 1, boxes, median: medianOf(values), outliers };
});

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Datasets: outermost (widest range, thinnest bar) drawn first, each
// narrower level drawn on top, ending with the median line and outliers ---
const brand = t.palette[0];

// Chart.js paints the lowest `order` last: wider inner boxes lie in front of
// the narrower outer ones, the median in front of all boxes, outliers in front of all
const MEDIAN_ORDER = -1;
const OUTLIER_ORDER = -2;

const boxDatasets = [];
for (let level = NUM_LEVELS - 1; level >= 0; level--) {
  boxDatasets.push({
    type: "bar",
    label: `~${perService[0].boxes[level].coverage}% of data`,
    order: level,
    data: perService.map((svc) => ({
      x: svc.catX,
      y: [svc.boxes[level].lo, svc.boxes[level].hi],
      lo: svc.boxes[level].lo,
      hi: svc.boxes[level].hi,
    })),
    backgroundColor: mixOnPage(brand, ALPHA[level], t.pageBg),
    borderColor: brand,
    borderWidth: 1.5,
    barThickness: THICKNESS[level],
    grouped: false,
  });
}

const medianDataset = {
  type: "bar",
  label: "Median",
  data: perService.map((svc) => {
    const eps = Math.max(0.4, svc.median * 0.008);
    return { x: svc.catX, y: [svc.median - eps, svc.median + eps], value: svc.median };
  }),
  backgroundColor: t.ink,
  borderWidth: 0,
  barThickness: THICKNESS[0],
  grouped: false,
  order: MEDIAN_ORDER,
};

const outlierDataset = {
  type: "scatter",
  label: "Outliers",
  order: OUTLIER_ORDER,
  data: perService.flatMap((svc) => svc.outliers),
  backgroundColor: hexToRgba(brand, 0.3),
  borderColor: hexToRgba(brand, 0.6),
  borderWidth: 1,
  pointRadius: 4,
  pointHoverRadius: 5,
  showLine: false,
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: { datasets: [...boxDatasets, medianDataset, outlierDataset] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "point", intersect: true },
    plugins: {
      tooltip: {
        // overlapping boxes: show only the one painted in front
        filter: (item, _i, items) => item.dataset.order === Math.min(...items.map((o) => o.dataset.order)),
        callbacks: {
          title: (items) => services[Math.round(items[0].raw.x) - 1],
          label: (item) => {
            const raw = item.raw;
            const round = (v) => Math.round(v);
            if (item.dataset.type === "scatter") return ["Outlier", `${RESPONSE}: ${round(raw.y)}`];
            if (raw.value != null) return ["Median", `${RESPONSE}: ${round(raw.value)}`];
            return [item.dataset.label, `${RESPONSE}: ${round(raw.lo)}–${round(raw.hi)}`];
          },
        },
      },
      title: {
        display: true,
        text: "boxen-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Nested boxes = successive letter values (fourths → 64ths); narrower boxes cover deeper quantiles",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: {
        position: "bottom",
        // keep the legend in dataset order, whatever the paint order
        labels: {
          color: t.ink,
          font: { size: 14 },
          boxWidth: 16,
          boxHeight: 16,
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        offset: false,
        min: 0.5,
        max: services.length + 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = services.map((_, i) => ({ value: i + 1 }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 16 },
          callback: (value) => services[Math.round(value) - 1] ?? "",
        },
        grid: { display: false },
        title: { display: true, text: SERVICE, color: t.ink, font: { size: 18 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: RESPONSE, color: t.ink, font: { size: 18 } },
      },
    },
  },
});
