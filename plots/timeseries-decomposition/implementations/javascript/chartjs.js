// anyplot.ai
// timeseries-decomposition: Time Series Decomposition Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const PERIOD = 12; // seasonal cycle length in observations (monthly data, yearly cycle)
const HALF_PERIOD = PERIOD / 2;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const VALUE = "Sales ($k)"; // role: value

// Data: replace this block with your own records, one object per row
const N_MONTHS = 120;
const START_YEAR = 2016;
const GROWTH_BASE = 120;
const GROWTH_SLOPE = 1.15;
const SEASONAL_PATTERN = [-9, -6, -2, 1, 3, 5, 6, 4, 2, 4, 11, 18]; // Jan..Dec holiday-season shape
const NOISE_STD = 3.5;

// Fixed-seed LCG -> Box-Muller gaussian (browser has no seeded RNG)
let lcgSeed = 42;
function uniformRandom() {
  lcgSeed = (lcgSeed * 1103515245 + 12345) % 2147483648;
  return lcgSeed / 2147483648;
}
function gaussianNoise(std) {
  const u1 = Math.max(uniformRandom(), 1e-9);
  const u2 = uniformRandom();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
}

const data = Array.from({ length: N_MONTHS }, (_, i) => ({
  [DATE]: new Date(Date.UTC(START_YEAR + Math.floor(i / 12), i % 12, 1)).toISOString().slice(0, 10),
  [VALUE]: GROWTH_BASE + GROWTH_SLOPE * i + SEASONAL_PATTERN[i % 12] + gaussianNoise(NOISE_STD),
}));

// Plot
const labels = data.map((d) => String(d[DATE]).slice(0, 10));
const n = data.length;
const salesKUsd = data.map((d) => (Number.isFinite(d[VALUE]) ? d[VALUE] : null));

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Classical additive decomposition (centered 2xPERIOD moving average)
const trend = new Array(n).fill(null);
for (let i = HALF_PERIOD; i < n - HALF_PERIOD; i++) {
  let sum = 0.5 * salesKUsd[i - HALF_PERIOD] + 0.5 * salesKUsd[i + HALF_PERIOD];
  for (let k = -(HALF_PERIOD - 1); k <= HALF_PERIOD - 1; k++) sum += salesKUsd[i + k];
  trend[i] = Number.isFinite(sum) ? sum / PERIOD : null;
}

const detrended = salesKUsd.map((v, i) => (trend[i] === null || v === null ? null : v - trend[i]));
const seasonalIndex = Array.from({ length: PERIOD }, (_, m) => {
  const vals = detrended.filter((v, i) => i % PERIOD === m && v !== null);
  return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 0;
});
const seasonalMean = seasonalIndex.reduce((a, b) => a + b, 0) / PERIOD;
const centeredSeasonalIndex = seasonalIndex.map((v) => v - seasonalMean);
const seasonal = Array.from({ length: n }, (_, i) => centeredSeasonalIndex[i % PERIOD]);

const residual = salesKUsd.map((v, i) => (trend[i] === null || v === null ? null : v - trend[i] - seasonal[i]));
const zeroLine = new Array(n).fill(0);

// --- Layout: four stacked panels sharing one time axis ----------------------
const container = document.getElementById("container");
container.style.display = "flex";
container.style.flexDirection = "column";
container.style.boxSizing = "border-box";
container.style.padding = "10px 22px 4px";
container.style.backgroundColor = t.pageBg;

const PANELS = [
  { key: "original", title: "Original", axisLabel: VALUE, data: salesKUsd, kind: "line", showMainTitle: true, flex: 1.2 },
  { key: "trend", title: "Trend", axisLabel: VALUE, data: trend, kind: "line", showMainTitle: false, flex: 1 },
  { key: "seasonal", title: "Seasonal", axisLabel: "Effect ($k)", data: seasonal, kind: "line", showMainTitle: false, flex: 1 },
  { key: "residual", title: "Residual", axisLabel: VALUE, data: residual, kind: "points", showMainTitle: false, flex: 1 },
];

PANELS.forEach((panel, idx) => {
  const row = document.createElement("div");
  row.style.flex = `${panel.flex} 1 0`;
  row.style.minHeight = "0";
  row.style.position = "relative";
  row.style.borderBottom = idx < PANELS.length - 1 ? `1px solid ${t.grid}` : "none";
  row.style.paddingBottom = idx < PANELS.length - 1 ? "4px" : "0";
  container.appendChild(row);

  const canvas = document.createElement("canvas");
  row.appendChild(canvas);

  const isBottom = idx === PANELS.length - 1;
  const isOriginal = panel.key === "original";
  const datasets = [
    {
      label: panel.title,
      data: panel.data,
      borderColor: t.palette[0],
      backgroundColor: isOriginal
        ? (context) => {
            const { chartArea, ctx } = context.chart;
            if (!chartArea) return hexToRgba(t.palette[0], 0.2);
            const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
            gradient.addColorStop(0, hexToRgba(t.palette[0], 0.3));
            gradient.addColorStop(1, hexToRgba(t.palette[0], 0.02));
            return gradient;
          }
        : t.palette[0],
      borderWidth: panel.kind === "line" ? 3 : 0,
      showLine: panel.kind === "line",
      pointRadius: panel.kind === "line" ? 0 : 4,
      pointHoverRadius: 0,
      spanGaps: false,
      tension: 0.15,
      fill: isOriginal ? "start" : false,
    },
  ];
  if (panel.key === "residual") {
    datasets.push({
      label: "Zero reference",
      data: zeroLine,
      borderColor: t.ink,
      borderWidth: 1.5,
      borderDash: [6, 5],
      pointRadius: 0,
      showLine: true,
    });
  }

  new Chart(canvas, {
    type: "line",
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        tooltip: {
          filter: (item) => item.dataset.label !== "Zero reference" && item.raw !== null,
          callbacks: {
            title: (items) =>
              items.length
                ? new Date(labels[items[0].dataIndex]).toLocaleDateString("en-US", {
                    month: "long",
                    year: "numeric",
                    timeZone: "UTC",
                  })
                : "",
            label: (item) => `${item.dataset.label}: ${item.parsed.y.toFixed(1)} $k`,
          },
        },
        title: {
          display: panel.showMainTitle,
          text: "timeseries-decomposition · javascript · chartjs · anyplot.ai",
          color: t.ink,
          font: { size: 22, weight: "500" },
          padding: { bottom: 8 },
        },
        subtitle: {
          display: true,
          text: panel.title,
          color: t.ink,
          align: "start",
          font: { size: 19, weight: "600" },
          padding: { bottom: 6 },
        },
        legend: { display: false },
      },
      scales: {
        x: {
          ticks: {
            display: isBottom,
            color: t.inkSoft,
            font: { size: 15 },
            maxRotation: 0,
            autoSkip: false,
            callback: (value, index) => (labels[index].endsWith("-01-01") ? labels[index].slice(0, 4) : ""),
          },
          grid: { color: (ctx) => (labels[ctx.index]?.endsWith("-01-01") ? t.grid : "transparent"), drawTicks: false },
          title: { display: isBottom, text: DATE, color: t.ink, font: { size: 17 } },
        },
        y: {
          ticks: { color: t.inkSoft, font: { size: 15 } },
          grid: { display: false },
          title: { display: true, text: panel.axisLabel, color: t.ink, font: { size: 17 } },
        },
      },
    },
  });
});
