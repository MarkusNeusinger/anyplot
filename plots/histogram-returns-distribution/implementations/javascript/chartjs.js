// anyplot.ai
// histogram-returns-distribution: Returns Distribution Histogram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const RETURN = "Daily Return (%)"; // role: returns

// Fixed-seed generator so the sample is reproducible
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Data: one trading year of daily returns (%), with a small mixture of
// wide-volatility days so the tails are fatter than a pure Gaussian
const data = (() => {
  const rng = makeLcg(42);
  const randNormal = () => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const rows = [];
  const day = new Date(Date.UTC(2024, 0, 2));
  while (rows.length < 252) {
    if (day.getUTCDay() !== 0 && day.getUTCDay() !== 6) {
      const vol = rng() < 0.07 ? 1.05 * 3.2 : 1.05;
      rows.push({ [DATE]: day.toISOString().slice(0, 10), [RETURN]: 0.04 + vol * randNormal() });
    }
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const returns = data.map((d) => d[RETURN]).filter((v) => v != null);
const n = returns.length;
const mean = returns.reduce((a, b) => a + b, 0) / n;
const std = Math.sqrt(returns.reduce((a, b) => a + (b - mean) ** 2, 0) / n);
const skewness = returns.reduce((a, b) => a + ((b - mean) / std) ** 3, 0) / n;
const kurtosis = returns.reduce((a, b) => a + ((b - mean) / std) ** 4, 0) / n - 3;

// Density-normalized histogram over equal-width bins
const BIN_COUNT = 30;
const lo = Math.min(...returns);
const hi = Math.max(...returns);
const binWidth = (hi - lo) / BIN_COUNT;
const counts = new Array(BIN_COUNT).fill(0);
returns.forEach((r) => {
  counts[Math.min(BIN_COUNT - 1, Math.max(0, Math.floor((r - lo) / binWidth)))]++;
});
const density = counts.map((c) => c / (n * binWidth));
const binCenters = Array.from({ length: BIN_COUNT }, (_, i) => lo + (i + 0.5) * binWidth);
const labels = binCenters.map((c) => `${c.toFixed(1)}%`);

// Fitted normal curve sampled at each bin center, so it overlays the category axis exactly
const normalPdf = (x, mu, sigma) => Math.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * Math.sqrt(2 * Math.PI));
const normalCurve = binCenters.map((c) => normalPdf(c, mean, std));

// Bins beyond +/-2 std get the semantic loss/extreme-event color
const isTail = binCenters.map((c) => Math.abs(c - mean) > 2 * std);
const barColors = isTail.map((tail) => (tail ? t.palette[4] : t.palette[0]));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Stats box plugin ---------------------------------------------------------
const statsBoxPlugin = {
  id: "statsBox",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const rows = [
      ["Mean", `${mean.toFixed(2)}%`],
      ["Std Dev", `${std.toFixed(2)}%`],
      ["Skewness", skewness.toFixed(2)],
      ["Kurtosis", kurtosis.toFixed(2)],
    ];
    const fontSize = 15;
    ctx.save();
    ctx.font = `${fontSize}px sans-serif`;
    const padding = 16;
    const lineHeight = fontSize * 1.6;
    const labelWidth = Math.max(...rows.map((r) => ctx.measureText(r[0]).width));
    const valueWidth = Math.max(...rows.map((r) => ctx.measureText(r[1]).width));
    const boxWidth = labelWidth + valueWidth + 28 + padding * 2;
    const boxHeight = rows.length * lineHeight + padding * 1.2;
    const boxX = chartArea.right - boxWidth - 24;
    const boxY = chartArea.top + 16;

    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(boxX, boxY, boxWidth, boxHeight, 8);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = t.ink;
    ctx.textBaseline = "top";
    rows.forEach(([label, value], i) => {
      const y = boxY + padding * 0.6 + i * lineHeight;
      ctx.textAlign = "left";
      ctx.fillText(label, boxX + padding, y);
      ctx.textAlign = "right";
      ctx.fillText(value, boxX + boxWidth - padding, y);
    });
    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  data: {
    labels,
    datasets: [
      {
        type: "bar",
        label: "Daily Returns",
        data: density,
        backgroundColor: barColors,
        // tail bars get an ink outline as a second cue beyond the red/green hue
        borderColor: t.ink,
        borderWidth: isTail.map((tail) => (tail ? 2.5 : 0)),
        categoryPercentage: 1.0,
        barPercentage: 0.98,
        order: 2,
      },
      {
        type: "line",
        label: "Normal (Fitted)",
        data: normalCurve,
        borderColor: t.palette[1],
        backgroundColor: "transparent",
        borderWidth: 3.5,
        pointRadius: 0,
        tension: 0.35,
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 8 } },
    plugins: {
      title: {
        display: true,
        text: "histogram-returns-distribution · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 21, weight: "500" },
        padding: { bottom: 8 },
      },
      subtitle: {
        display: true,
        text: "Matte-red bars mark returns beyond ±2σ (tail risk)",
        color: t.inkSoft,
        font: { size: 15, style: "italic" },
        padding: { bottom: 20 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 24,
          // the bar array's first entry would color the swatch; show the dominant body color
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) =>
              item.datasetIndex === 0 ? { ...item, fillStyle: t.palette[0], strokeStyle: t.palette[0] } : item
            ),
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 12, maxRotation: 0 },
        grid: { display: false },
        title: { display: true, text: RETURN, color: t.ink, font: { size: 18 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: "Density", color: t.ink, font: { size: 18 } },
        beginAtZero: true,
      },
    },
  },
  plugins: [statsBoxPlugin],
});
