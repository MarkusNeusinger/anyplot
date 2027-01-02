// anyplot.ai
// curve-bias-variance-tradeoff: Bias-Variance Tradeoff Curve
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COMPLEXITY = "Model Complexity (Polynomial Degree)"; // role: model_complexity
const BIAS = "Bias²"; // role: bias_squared
const VARIANCE = "Variance"; // role: variance
const NOISE = "Irreducible Error"; // role: irreducible_error
const TOTAL = "Total Error"; // role: total_error

// Data: theoretical curves — bias squared falls with complexity, variance
// rises, irreducible error is a flat noise floor, total error is their sum.
const data = Array.from({ length: 70 }, (_, i) => {
  const x = (i * 20) / 69;
  const bias = 3.2 / (1 + x);
  const variance = 0.006 * x * x;
  return { [COMPLEXITY]: x, [BIAS]: bias, [VARIANCE]: variance, [NOISE]: 0.2, [TOTAL]: bias + variance + 0.2 };
});

// Plot: reads only data and the constants above
const xMin = Math.min(...data.map((d) => d[COMPLEXITY]));
const xMax = Math.max(...data.map((d) => d[COMPLEXITY]));
const curve = (col) => data.map((d) => ({ x: d[COMPLEXITY], y: d[col] }));
const biasPoints = curve(BIAS);
const variancePoints = curve(VARIANCE);
const irreduciblePoints = curve(NOISE);
const totalPoints = curve(TOTAL);

// Optimal complexity = argmin(total error)
const optimal = data.reduce((best, d) => (d[TOTAL] < best[TOTAL] ? d : best));
const optimalX = optimal[COMPLEXITY];
const noiseFloor = data[0][NOISE];

const yMax = Math.ceil(Math.max(...data.map((d) => Math.max(d[BIAS], d[TOTAL]))) * 1.15 * 10) / 10;

// Curve value at a given x — used to place direct curve labels.
const valueAt = (col, x) => data.reduce((best, d) => (Math.abs(d[COMPLEXITY] - x) < Math.abs(best[COMPLEXITY] - x) ? d : best))[col];

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Zone shading (underfitting left of optimum, overfitting right) ----------
// Chrome-colored wash (no new hue introduced) — context, not data.
const underfitZone = {
  label: "Underfitting Zone",
  data: [
    { x: xMin, y: yMax },
    { x: optimalX, y: yMax },
  ],
  fill: "origin",
  backgroundColor: `${t.ink}08`,
  borderWidth: 0,
  pointRadius: 0,
  tension: 0,
  order: 3,
};
const overfitZone = {
  label: "Overfitting Zone",
  data: [
    { x: optimalX, y: yMax },
    { x: xMax, y: yMax },
  ],
  fill: "origin",
  backgroundColor: `${t.ink}14`,
  borderWidth: 0,
  pointRadius: 0,
  tension: 0,
  order: 3,
};

// --- Optimal-complexity reference line ----------------------------------------
const optimalLine = {
  label: "Optimal Complexity",
  data: [
    { x: optimalX, y: 0 },
    { x: optimalX, y: yMax },
  ],
  fill: false,
  borderColor: t.amber,
  borderWidth: 2.5,
  borderDash: [10, 6],
  pointRadius: 0,
  tension: 0,
  order: 2,
};

// --- Curve datasets — Imprint palette in canonical order + neutral anchor ----
const biasDataset = {
  label: BIAS,
  data: biasPoints,
  fill: false,
  borderColor: t.palette[0],
  borderWidth: 3.5,
  borderDash: [22, 8],
  cubicInterpolationMode: "monotone",
  pointRadius: 0,
  tension: 0,
  order: 1,
};
const varianceDataset = {
  label: VARIANCE,
  data: variancePoints,
  fill: false,
  borderColor: t.palette[1],
  borderWidth: 3.5,
  borderDash: [14, 6, 3, 6],
  cubicInterpolationMode: "monotone",
  pointRadius: 0,
  tension: 0,
  order: 1,
};
const irreducibleDataset = {
  label: NOISE,
  data: irreduciblePoints,
  fill: false,
  borderColor: t.palette[2],
  borderWidth: 2.5,
  borderDash: [2, 6],
  pointRadius: 0,
  tension: 0,
  order: 1,
};
const totalDataset = {
  label: TOTAL,
  // Total error is the reference sum of the other three — Imprint's
  // theme-adaptive "neutral" anchor (totals / baseline / reference line).
  data: totalPoints,
  fill: false,
  borderColor: t.ink,
  borderWidth: 4,
  cubicInterpolationMode: "monotone",
  pointRadius: 0,
  tension: 0,
  order: 0,
};

// Inline plugin: label each curve directly on the plot + the optimal point
const curveLabels = {
  id: "curveLabels",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const xsc = chart.scales.x;
    const ysc = chart.scales.y;

    const label = (text, x, y, color, dx, dy, align) => {
      ctx.save();
      ctx.font = "600 18px sans-serif";
      ctx.fillStyle = color;
      ctx.textAlign = align;
      ctx.textBaseline = "middle";
      ctx.fillText(text, xsc.getPixelForValue(x) + dx, ysc.getPixelForValue(y) + dy);
      ctx.restore();
    };

    label(BIAS, 1, valueAt(BIAS, 1), t.palette[0], -14, 22, "right");
    label(VARIANCE, 17, valueAt(VARIANCE, 17), t.palette[1], 14, 30, "left");
    label(NOISE, 3, noiseFloor, t.palette[2], 0, -24, "center");
    label(TOTAL, 9.5, valueAt(TOTAL, 9.5), t.ink, 0, 34, "center");
    label("Optimal", optimalX, yMax, t.ink, 10, 16, "left");

    // Zone captions, centered in each zone near the top of the plot
    ctx.save();
    ctx.font = "italic 600 18px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const base = ysc.getPixelForValue(yMax * 0.9);
    ctx.fillText("Underfitting (high bias)", xsc.getPixelForValue((xMin + optimalX) / 2), base);
    ctx.fillText("Overfitting (high variance)", xsc.getPixelForValue((optimalX + xMax) / 2), base);
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  plugins: [curveLabels],
  data: {
    datasets: [underfitZone, overfitZone, optimalLine, biasDataset, varianceDataset, irreducibleDataset, totalDataset],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "curve-bias-variance-tradeoff · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 20 },
        padding: { top: 12, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Total Error = Bias² + Variance + Irreducible Error",
        color: t.inkSoft,
        font: { size: 16, style: "italic" },
        padding: { bottom: 14 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 15 },
          // zero-height box: the stroked outline is a line sample with the dataset's own dash pattern
          boxWidth: 64,
          boxHeight: 0,
          padding: 18,
          filter: (item) => !["Underfitting Zone", "Overfitting Zone"].includes(item.text),
          // The zero-height box is stroked out and back (2 x boxWidth); a dash pattern
          // mirrored about the midpoint makes the return pass repeat the outbound one.
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) => {
              if (!item.lineDash || item.lineDash.length === 0) return item;
              const boxWidth = 64;
              const segs = [];
              for (let pos = 0, i = 0; pos < boxWidth; i++) {
                const len = Math.min(item.lineDash[i % item.lineDash.length], boxWidth - pos);
                segs.push(len);
                pos += len;
              }
              const back = [...segs].reverse();
              const lineDash = [...segs.slice(0, -1), segs[segs.length - 1] * 2, ...back.slice(1)];
              return { ...item, lineDash };
            }),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        title: {
          display: true,
          text: COMPLEXITY,
          color: t.ink,
          font: { size: 17 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 5 },
        grid: { display: false },
      },
      y: {
        type: "linear",
        min: 0,
        max: yMax,
        title: {
          display: true,
          text: "Prediction Error",
          color: t.ink,
          font: { size: 17 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
