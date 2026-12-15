// anyplot.ai
// violin-box: Violin Plot with Embedded Box Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPORT = "Sport"; // role: group
const HEIGHT = "Height (cm)"; // role: value

// Data: adult height (cm) across 4 sports, each a distinct shape.
// Replace this block with your own records, one object per row.
const data = (() => {
  // Deterministic PRNG (LCG) + samplers
  const makeLcg = (seed) => {
    let state = seed >>> 0;
    return () => {
      state = (Math.imul(1664525, state) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  };
  const rng = makeLcg(2026);
  const randNormal = (mean, sd) => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
  };
  const randExponential = (rate) => -Math.log(1 - rng()) / rate;
  const sampleSize = 140;
  const samplers = [
    ["Gymnastics", () => randNormal(159, 5)],
    ["Swimming", () => (rng() < 0.5 ? randNormal(173, 4) : randNormal(188, 4))],
    ["Rowing", () => 176 + randExponential(1 / 9)],
    ["Basketball", () => randNormal(198, 6)],
  ];
  return samplers.flatMap(([name, draw]) =>
    Array.from({ length: sampleSize }, () => ({
      [SPORT]: name,
      [HEIGHT]: Math.min(220, Math.max(140, draw())),
    })),
  );
})();

// Plot: reads only data and the constants above
const sports = [...new Set(data.map((d) => d[SPORT]))];
const groupValues = sports.map((name) =>
  data
    .filter((d) => d[SPORT] === name && d[HEIGHT] != null && Number.isFinite(d[HEIGHT]))
    .map((d) => d[HEIGHT])
    .sort((a, b) => a - b),
);

// --- Stats helpers -----------------------------------------------------------
const mean = (values) => values.reduce((sum, v) => sum + v, 0) / values.length;

const std = (values) => {
  if (values.length < 2) return 0;
  const m = mean(values);
  return Math.sqrt(values.reduce((sum, v) => sum + (v - m) ** 2, 0) / (values.length - 1));
};

const quantile = (sortedValues, q) => {
  const idx = q * (sortedValues.length - 1);
  const lower = Math.floor(idx);
  const upper = Math.ceil(idx);
  return sortedValues[lower] + (sortedValues[upper] - sortedValues[lower]) * (idx - lower);
};

const gaussianKde = (values, evalPoints, bandwidth) => {
  const norm = 1 / (values.length * bandwidth * Math.sqrt(2 * Math.PI));
  return evalPoints.map((point) => {
    let sum = 0;
    for (const v of values) {
      const u = (point - v) / bandwidth;
      sum += Math.exp(-0.5 * u * u);
    }
    return sum * norm;
  });
};

const hexToRgba = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// --- Build the KDE silhouette + embedded box/whisker stats per group -------
const gridSize = 120;
const maxHalfWidth = 0.4; // groups are spaced 1 unit apart on the x-axis
const boxHalfWidth = 0.12; // fixed, narrower than the violin envelope

const violins = groupValues
  .map((sorted, i) => ({ sorted, catX: i + 1 }))
  .filter(({ sorted }) => sorted.length > 0)
  .map(({ sorted, catX }) => {
    // Silverman's rule; a small floor keeps a constant group drawable
    const bandwidth = Math.max(1.06 * std(sorted) * sorted.length ** (-1 / 5), 1e-3);
    const pad = bandwidth * 1.5;
    const yMin = quantile(sorted, 0.01) - pad;
    const yMax = quantile(sorted, 0.99) + pad;
    const step = (yMax - yMin) / (gridSize - 1);
    const evalPoints = Array.from({ length: gridSize }, (_, j) => yMin + j * step);
    const density = gaussianKde(sorted, evalPoints, bandwidth);
    const scale = maxHalfWidth / Math.max(...density);

    const q1 = quantile(sorted, 0.25);
    const median = quantile(sorted, 0.5);
    const q3 = quantile(sorted, 0.75);
    const iqr = q3 - q1;
    const inRange = sorted.filter((v) => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr);
    const whiskerLo = inRange.length ? inRange[0] : q1;
    const whiskerHi = inRange.length ? inRange[inRange.length - 1] : q3;
    const outliers = sorted.filter((v) => v < whiskerLo || v > whiskerHi);

    return {
      catX,
      left: evalPoints.map((y, j) => ({ x: catX - density[j] * scale, y })),
      right: evalPoints.map((y, j) => ({ x: catX + density[j] * scale, y })),
      stats: { q1, median, q3, whiskerLo, whiskerHi, outliers },
    };
  });

// Shared value axis: rounded to clean tick bounds from the raw data range, so
// a single skewed group's KDE padding can't dictate the extent.
const rawValues = groupValues.flat();
const rawMin = Math.min(...rawValues);
const rawMax = Math.max(...rawValues);
const axisPad = (rawMax - rawMin) * 0.08;
const yAxisMin = Math.floor((rawMin - axisPad) / 5) * 5;
const yAxisMax = Math.ceil((rawMax + axisPad) / 5) * 5;

// --- Datasets: mirrored fill areas (the violin silhouette) -----------------
const datasets = [];

violins.forEach((violin) => {
  const color = t.palette[violin.catX - 1];
  const leftIdx = datasets.length;
  datasets.push({
    data: violin.left,
    borderColor: color,
    borderWidth: 2,
    pointRadius: 0,
    fill: false,
    tension: 0,
  });
  datasets.push({
    data: violin.right,
    borderColor: color,
    backgroundColor: hexToRgba(color, 0.3),
    borderWidth: 2,
    pointRadius: 0,
    fill: leftIdx,
    tension: 0,
  });
});

// --- Embedded box plot: hand-drawn on top of the violin silhouettes --------
// Chart.js has no built-in violin or box-plot type; the box/whisker/outlier
// geometry inside each violin is drawn by hand with the canvas API in a
// plugin hook, using the same linear x/y scales the violin datasets sit on.
const embeddedBoxPlugin = {
  id: "embeddedBox",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;

    violins.forEach((violin) => {
      const s = violin.stats;
      const cx = scales.x.getPixelForValue(violin.catX);
      const halfWidthPx =
        scales.x.getPixelForValue(violin.catX + boxHalfWidth) - scales.x.getPixelForValue(violin.catX);

      const yQ1 = scales.y.getPixelForValue(s.q1);
      const yQ3 = scales.y.getPixelForValue(s.q3);
      const yMed = scales.y.getPixelForValue(s.median);
      const yWhiskerLo = scales.y.getPixelForValue(s.whiskerLo);
      const yWhiskerHi = scales.y.getPixelForValue(s.whiskerHi);

      // Whiskers
      ctx.save();
      ctx.strokeStyle = t.ink;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(cx, yQ3);
      ctx.lineTo(cx, yWhiskerHi);
      ctx.moveTo(cx - halfWidthPx * 0.5, yWhiskerHi);
      ctx.lineTo(cx + halfWidthPx * 0.5, yWhiskerHi);
      ctx.moveTo(cx, yQ1);
      ctx.lineTo(cx, yWhiskerLo);
      ctx.moveTo(cx - halfWidthPx * 0.5, yWhiskerLo);
      ctx.lineTo(cx + halfWidthPx * 0.5, yWhiskerLo);
      ctx.stroke();

      // Quartile box — opaque elevated fill so it reads as a distinct layer
      // sitting inside the translucent violin
      ctx.fillStyle = t.elevatedBg;
      ctx.strokeStyle = t.ink;
      ctx.lineWidth = 2;
      ctx.fillRect(cx - halfWidthPx, yQ3, halfWidthPx * 2, yQ1 - yQ3);
      ctx.strokeRect(cx - halfWidthPx, yQ3, halfWidthPx * 2, yQ1 - yQ3);

      // Median line
      ctx.strokeStyle = t.ink;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx - halfWidthPx, yMed);
      ctx.lineTo(cx + halfWidthPx, yMed);
      ctx.stroke();
      ctx.restore();

      // Outliers
      ctx.save();
      ctx.fillStyle = t.inkSoft;
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = 1.5;
      s.outliers.forEach((v) => {
        const cy = scales.y.getPixelForValue(v);
        ctx.beginPath();
        ctx.arc(cx, cy, 5, 0, 2 * Math.PI);
        ctx.fill();
        ctx.stroke();
      });
      ctx.restore();
    });
  },
};

// --- Chart -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "violin-box · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Shaded silhouette = density (KDE) · Box = IQR, median & 1.5×IQR whiskers",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0.5,
        max: sports.length + 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = sports.map((_, i) => ({ value: i + 1 }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => sports[Math.round(value) - 1] ?? "",
        },
        grid: { display: false },
        title: { display: true, text: SPORT, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: yAxisMin,
        max: yAxisMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: HEIGHT, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [embeddedBoxPlugin],
});
