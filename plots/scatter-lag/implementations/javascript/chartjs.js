// anyplot.ai
// scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
// Library: chartjs 4.4.7 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VALUE = "y"; // role: value
const LAG_COL = "Lag order k"; // role: lag

// Data: replace this block with your own records, one row per observation in time order
// Synthetic AR(1) process, y(t) = 0.85 * y(t-1) + noise, from a fixed-seed LCG; every row carries the lag order k (try 7 or 12 for seasonal data)
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 0x100000000;
  };
  let prev = 0;
  return Array.from({ length: 300 }, (_, i) => {
    prev = i === 0 ? 0 : 0.85 * prev + (rand() - 0.5) * 2.0;
    return { [VALUE]: prev, [LAG_COL]: 1 };
  });
})();

// Plot: reads only data and the constants above
// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const LAG = data[0][LAG_COL];
// Lag pairs: x = y(t), y = y(t + LAG); a missing value drops its pair
const lagData = [];
for (let i = 0; i + LAG < data.length; i++) {
  const x = data[i][VALUE];
  const y = data[i + LAG][VALUE];
  if (x != null && y != null) lagData.push({ x, y });
}
const pointColors = lagData.map((_, i) => rampAt(t.seqMarks, i / Math.max(1, lagData.length - 1)) + "A6");

// Equal range on both axes so y = x runs along the diagonal
const values = data.map((d) => d[VALUE]).filter((v) => v != null);
const axisMin = Math.floor(Math.min(...values));
const axisMax = Math.ceil(Math.max(...values));
const diagData = [
  { x: axisMin, y: axisMin },
  { x: axisMax, y: axisMax },
];

// Pearson r of the lag pairs
const n = lagData.length;
const mX = lagData.reduce((a, d) => a + d.x, 0) / n;
const mY = lagData.reduce((a, d) => a + d.y, 0) / n;
let num = 0, ssX = 0, ssY = 0;
for (const d of lagData) {
  num += (d.x - mX) * (d.y - mY);
  ssX += (d.x - mX) ** 2;
  ssY += (d.y - mY) ** 2;
}
const rVal = (num / Math.sqrt(ssX * ssY)).toFixed(3);

// Background fill plugin
const bgPlugin = {
  id: "bg",
  beforeDraw(chart) {
    chart.ctx.fillStyle = t.pageBg;
    chart.ctx.fillRect(0, 0, chart.width, chart.height);
  },
};

// Correlation coefficient annotation drawn in the upper-left of the plot area
const rAnnotation = {
  id: "rAnnotation",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: { left, top } } = chart;
    ctx.save();
    ctx.font = "600 17px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText(`r = ${rVal}`, left + 14, top + 26);
    ctx.restore();
  },
};

// Compact horizontal gradient colorbar drawn above the bottom legend
const colorbarPlugin = {
  id: "colorbar",
  afterDraw(chart) {
    const { ctx, chartArea, width } = chart;
    const barW = 220;
    const barH = 12;
    const barX = chartArea.right - barW - 70;
    const barY = chartArea.bottom - 70;
    ctx.save();
    const grad = ctx.createLinearGradient(barX, 0, barX + barW, 0);
    t.seqMarks.forEach(([p, c]) => grad.addColorStop(p, c));
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.roundRect(barX, barY, barW, barH, 3);
    ctx.fill();
    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "right";
    ctx.fillText("early", barX - 8, barY + barH - 1);
    ctx.textAlign = "left";
    ctx.fillText("late", barX + barW + 8, barY + barH - 1);
    ctx.textAlign = "center";
    ctx.fillText("Time index", barX + barW / 2, barY + barH + 18);
    ctx.restore();
  },
};

// Mount canvas
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart
new Chart(canvas, {
  type: "scatter",
  plugins: [bgPlugin, rAnnotation, colorbarPlugin],
  data: {
    datasets: [
      {
        label: `${VALUE}(t) vs ${VALUE}(t+${LAG})`,
        data: lagData,
        backgroundColor: pointColors,
        borderColor: "transparent",
        pointRadius: 5.5,
        pointHoverRadius: 6,
      },
      {
        label: `y = x  (no autocorrelation)`,
        type: "line",
        data: diagData,
        borderColor: t.inkSoft,
        borderWidth: 2,
        borderDash: [8, 5],
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "AR(1) Process · scatter-lag · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 8, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Points colored by time index (early → late)",
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 12 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          padding: 20,
          filter(item) {
            return item.datasetIndex === 1;
          },
        },
      },
      tooltip: {
        callbacks: {
          label(ctx) {
            return `${VALUE}(t) = ${ctx.parsed.x.toFixed(3)},  ${VALUE}(t+${LAG}) = ${ctx.parsed.y.toFixed(3)}`;
          },
        },
      },
    },
    scales: {
      x: {
        min: axisMin,
        max: axisMax,
        title: {
          display: true,
          text: `${VALUE}(t)`,
          color: t.ink,
          font: { size: 18 },
          padding: { top: 6 },
        },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        min: axisMin,
        max: axisMax,
        title: {
          display: true,
          text: `${VALUE}(t + ${LAG})`,
          color: t.ink,
          font: { size: 18 },
          padding: { bottom: 6 },
        },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
