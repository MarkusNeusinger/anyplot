// anyplot.ai
// acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Deterministic LCG for reproducible pseudo-random numbers (no seeded RNG in browser)
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (Math.imul(1664525, s) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const TIME = "Day"; // role: timestamp
const VALUE = "Daily temperature anomaly (°C)"; // role: value

// Data: daily temperature anomaly of a weather station, 240 days, modeled as an
// AR(2) process x_t = 0.7*x_{t-1} + 0.2*x_{t-2} + ε_t (weather persists over days)
// Classic diagnostic: ACF decays exponentially; PACF cuts off exactly after lag 2
const rand = makeLcg(42);
const stdNormal = () => Math.sqrt(-2 * Math.log(rand() || 1e-10)) * Math.cos(2 * Math.PI * rand());
const values = [stdNormal(), stdNormal()];
for (let i = 2; i < 240; i++) {
  values.push(0.7 * values[i - 1] + 0.2 * values[i - 2] + stdNormal());
}
const data = values.map((v, i) => ({ [TIME]: i + 1, [VALUE]: v }));

// Plot: reads only data and the constants above
const series = data.map((d) => d[VALUE]).filter((v) => v != null);
const N = series.length;
const MAX_LAG = Math.min(30, Math.floor(N / 2) - 1);
const mean = series.reduce((a, b) => a + b, 0) / N;
const variance = series.reduce((a, b) => a + (b - mean) ** 2, 0) / N;

// Sample ACF at lags 0..MAX_LAG (biased estimator, standard practice)
const acfData = Array.from({ length: MAX_LAG + 1 }, (_, k) => {
  const cov = series
    .slice(0, N - k)
    .reduce((sum, v, i) => sum + (v - mean) * (series[i + k] - mean), 0);
  return cov / (N * variance);
});

// PACF at lags 1..MAX_LAG via Levinson-Durbin recursion
const pacfData = [acfData[1]];
let phi = [acfData[1]];
for (let k = 2; k <= MAX_LAG; k++) {
  let num = acfData[k];
  let den = 1;
  for (let j = 0; j < k - 1; j++) {
    num -= phi[j] * acfData[k - j - 1];
    den -= phi[j] * acfData[j + 1];
  }
  const phikk = Math.abs(den) < 1e-12 ? 0 : num / den;
  pacfData.push(phikk);
  phi = Array.from({ length: k }, (_, j) => (j === k - 1 ? phikk : phi[j] - phikk * phi[k - 2 - j]));
}

const CI = 1.96 / Math.sqrt(N); // 95% confidence bound: ±1.96/√N
const lags = Array.from({ length: MAX_LAG + 1 }, (_, i) => i);
// PACF has no lag 0: a null keeps its stem at the same x position as the ACF's
const pacfByLag = [null, ...pacfData];

// Shared y range from the data, so both panels leave room for negatives and the bounds
const allValues = [...acfData, ...pacfData, CI, -CI];
const yMin = Math.floor(Math.min(...allValues) * 5 - 0.5) / 5;
const yMax = Math.ceil(Math.max(...allValues) * 1.08 * 5) / 5;

// Brand green for positive correlations, matte red for negative
const stemColor = (v) => (v >= 0 ? t.palette[0] : t.palette[4]);

// DOM: flex column with overall title + two equal-height chart panes
const container = document.getElementById("container");
container.style.cssText = `
  display: flex; flex-direction: column; gap: 8px;
  background: ${t.pageBg}; padding: 30px 64px 26px;
  box-sizing: border-box;
`;

const titleEl = document.createElement("div");
titleEl.textContent = "acf-pacf · javascript · chartjs · anyplot.ai";
titleEl.style.cssText = `
  color: ${t.ink}; font: 700 22px/1.3 system-ui, -apple-system, sans-serif;
  text-align: center; flex-shrink: 0;
`;
container.appendChild(titleEl);

function makePane() {
  const wrap = document.createElement("div");
  wrap.style.cssText = "flex: 1; position: relative; min-height: 0;";
  const canvas = document.createElement("canvas");
  wrap.appendChild(canvas);
  container.appendChild(wrap);
  return canvas;
}
const acfCanvas = makePane();
const pacfCanvas = makePane();

// Horizontal dashed CI line dataset (same constant value across all lags)
function ciLine(val, label) {
  return {
    type: "line",
    label,
    data: new Array(lags.length).fill(val),
    borderColor: t.inkSoft,
    borderDash: [8, 5],
    borderWidth: 1.5,
    pointRadius: 0,
    fill: false,
    tension: 0,
  };
}

// Highlight zero baseline gridline for clear significance reference
const zeroGridColor = (ctx) => (ctx.tick?.value === 0 ? t.inkSoft : t.grid);

// Shared y-axis config for both subplots
function yAxis(label) {
  return {
    ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.2 },
    grid: { color: zeroGridColor },
    border: { display: false },
    title: { display: true, text: label, color: t.ink, font: { size: 14, weight: "600" } },
    min: yMin,
    max: yMax,
  };
}

// Same tick density on both lag axes so the panels read as one scale
const lagTicks = { color: t.inkSoft, font: { size: 14 }, autoSkip: false, callback: (_, i) => (i % 2 === 0 ? lags[i] : "") };

function stemDataset(label, values) {
  return {
    label,
    data: values,
    backgroundColor: values.map(stemColor),
    borderWidth: 0,
    barThickness: 4,
  };
}

// ACF chart — lags 0..MAX_LAG (lag 0 = 1.0 always included per spec)
new Chart(acfCanvas, {
  type: "bar",
  data: {
    labels: lags,
    datasets: [stemDataset("ACF", acfData), ciLine(CI, "95% CI"), ciLine(-CI, "")],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { title: { display: false }, legend: { display: false } },
    scales: {
      x: { ticks: lagTicks, grid: { display: false }, border: { display: false } },
      y: yAxis("ACF"),
    },
  },
});

// PACF chart — lags 1..MAX_LAG (no lag 0 per spec)
new Chart(pacfCanvas, {
  type: "bar",
  data: {
    labels: lags,
    datasets: [stemDataset("PACF", pacfByLag), ciLine(CI, "95% CI"), ciLine(-CI, "")],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: { display: false },
      legend: {
        labels: {
          color: t.inkSoft,
          font: { size: 13 },
          filter: (item) => item.text === "95% CI",
          boxWidth: 24,
        },
      },
    },
    scales: {
      x: {
        ticks: lagTicks,
        grid: { display: false },
        border: { display: false },
        title: { display: true, text: "Lag", color: t.ink, font: { size: 14, weight: "600" } },
      },
      y: yAxis("PACF"),
    },
  },
});
