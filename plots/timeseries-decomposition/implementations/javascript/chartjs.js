// anyplot.ai
// timeseries-decomposition: Time Series Decomposition Plot
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02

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

// One chart, four stacked y scales over a single shared time axis
const PANELS = [
  { id: "yOriginal", title: "Original", axisLabel: VALUE, data: salesKUsd, kind: "line", weight: 1.2 },
  { id: "yTrend", title: "Trend", axisLabel: VALUE, data: trend, kind: "line", weight: 1 },
  { id: "ySeasonal", title: "Seasonal", axisLabel: "Effect ($k)", data: seasonal, kind: "line", weight: 1 },
  { id: "yResidual", title: "Residual", axisLabel: VALUE, data: residual, kind: "points", weight: 1 },
];

const datasets = PANELS.map((panel) => ({
  label: panel.title,
  data: panel.data,
  yAxisID: panel.id,
  borderColor: t.palette[0],
  backgroundColor: t.palette[0],
  borderWidth: panel.kind === "line" ? 3 : 0,
  showLine: panel.kind === "line",
  pointRadius: panel.kind === "line" ? 0 : 4,
  pointHoverRadius: 6,
  spanGaps: false,
  tension: 0.15,
  fill: false,
}));
datasets.push({
  label: "Zero reference",
  data: zeroLine,
  yAxisID: "yResidual",
  borderColor: t.inkSoft,
  backgroundColor: t.inkSoft,
  borderWidth: 1.5,
  borderDash: [6, 5],
  pointRadius: 0,
  pointHoverRadius: 0,
  showLine: true,
});

// Bottom-up scale order puts the first panel on top; bounds leave room for the panel name
const yScales = {};
[...PANELS].reverse().forEach((panel) => {
  const values = panel.data.filter((v) => v !== null);
  const lo = Math.min(...values, ...(panel.kind === "points" ? [0] : []));
  const hi = Math.max(...values, ...(panel.kind === "points" ? [0] : []));
  yScales[panel.id] = {
    type: "linear",
    position: "left",
    stack: "decomposition",
    stackWeight: panel.weight,
    min: lo - 0.1 * (hi - lo),
    max: hi + 0.2 * (hi - lo),
    ticks: {
      color: t.inkSoft,
      font: { size: 15 },
      maxTicksLimit: 8,
      // the padded bounds are not round numbers: leave them unlabelled so panels do not collide
      callback(value) {
        return value === this.min || value === this.max ? "" : value;
      },
    },
    grid: { display: false },
    border: { color: t.grid },
    title: { display: true, text: panel.axisLabel, color: t.ink, font: { size: 17 } },
  };
});

// Panel names (bold, top-left of each panel) and hairline dividers between panels
const panelFrames = {
  id: "panelFrames",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    PANELS.forEach((panel, idx) => {
      const scale = chart.scales[panel.id];
      ctx.font = "600 19px sans-serif";
      ctx.fillStyle = t.ink;
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText(panel.title, chartArea.left + 12, scale.top + 8);
      if (idx < PANELS.length - 1) {
        ctx.strokeStyle = t.grid;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(chartArea.left, scale.bottom);
        ctx.lineTo(chartArea.right, scale.bottom);
        ctx.stroke();
      }
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { labels, datasets },
  plugins: [panelFrames],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 6, right: 22, bottom: 4, left: 10 } },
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
        display: true,
        text: "timeseries-decomposition · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 8 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 15 },
          maxRotation: 0,
          autoSkip: false,
          callback: (value, index) => (labels[index].endsWith("-01-01") ? labels[index].slice(0, 4) : ""),
        },
        grid: { color: (ctx) => (labels[ctx.index]?.endsWith("-01-01") ? t.grid : "transparent"), drawTicks: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 17 } },
      },
      ...yScales,
    },
  },
});
