// anyplot.ai
// timeseries-forecast-uncertainty: Time Series Forecast with Uncertainty Band
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Month"; // role: date
const ACTUAL = "Historical"; // role: actual
const FORECAST = "Forecast"; // role: forecast
const LOWER_80 = "80% CI lower"; // role: lower_80
const UPPER_80 = "80% Confidence"; // role: upper_80
const LOWER_95 = "95% CI lower"; // role: lower_95
const UPPER_95 = "95% Confidence"; // role: upper_95
const Y_TITLE = "Monthly Revenue ($ thousands)";

// Seeded generator and trend helpers, defined above the Data block
const makeLcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
};
const rand = makeLcg(42);
const round1 = (v) => Math.round(v * 10) / 10;
// Monthly SaaS revenue ($k): trend + seasonality, 40 months of history, 12 forecast
const trendValue = (i) => 420 + 4.2 * i + 28 * Math.sin((2 * Math.PI * i) / 12);
const LAST_HISTORY = 39;

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 52 }, (_, i) => {
  const actual = i <= LAST_HISTORY ? round1(trendValue(i) + (rand() - 0.5) * 18) : null;
  const center = i === LAST_HISTORY ? actual : i > LAST_HISTORY ? round1(trendValue(i)) : null;
  // Uncertainty widens with forecast horizon
  const horizon = i - LAST_HISTORY;
  const band = (base, step) => (center == null ? [null, null] : [round1(center - (base + horizon * step)), round1(center + (base + horizon * step))]);
  const [lo80, up80] = band(12, 3.2);
  const [lo95, up95] = band(20, 5.4);
  return {
    [DATE]: new Date(Date.UTC(2022, i, 1)).toISOString().slice(0, 10),
    [ACTUAL]: actual,
    [FORECAST]: center,
    [LOWER_80]: lo80,
    [UPPER_80]: up80,
    [LOWER_95]: lo95,
    [UPPER_95]: up95,
  };
});

// Plot: reads only data and the constants above
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const labels = data.map((d) => {
  const day = new Date(d[DATE]);
  return `${MONTH_NAMES[day.getUTCMonth()]} ${day.getUTCFullYear()}`;
});
const column = (name) => data.map((d) => d[name]);

// The forecast starts at the last observed month
const forecastStart = data.reduce((last, d, i) => (d[ACTUAL] != null ? i : last), 0);

const hexToRgba = (hex, alpha) => {
  const ch = (k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  return `rgba(${ch(0)}, ${ch(1)}, ${ch(2)}, ${alpha})`;
};

const historicalColor = t.palette[0]; // #009E73 brand green — always first series
const forecastColor = t.palette[2]; // #4467A3 blue — forecast + uncertainty family

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Draws the forecast-start divider natively on the canvas (spec-required marker)
const forecastDividerPlugin = {
  id: "forecastDivider",
  afterDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const xPixel = scales.x.getPixelForValue(forecastStart);
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 5]);
    ctx.beginPath();
    ctx.moveTo(xPixel, chartArea.top);
    ctx.lineTo(xPixel, chartArea.bottom);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("Forecast start", xPixel + 10, chartArea.top + 18);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: UPPER_95,
        data: column(UPPER_95),
        borderWidth: 0,
        pointRadius: 0,
        fill: "+1",
        backgroundColor: hexToRgba(forecastColor, 0.2),
        tension: 0.25,
      },
      {
        label: LOWER_95,
        data: column(LOWER_95),
        borderWidth: 0,
        pointRadius: 0,
        fill: false,
        tension: 0.25,
      },
      {
        label: UPPER_80,
        data: column(UPPER_80),
        borderWidth: 0,
        pointRadius: 0,
        fill: "+1",
        backgroundColor: hexToRgba(forecastColor, 0.4),
        tension: 0.25,
      },
      {
        label: LOWER_80,
        data: column(LOWER_80),
        borderWidth: 0,
        pointRadius: 0,
        fill: false,
        tension: 0.25,
      },
      {
        label: ACTUAL,
        data: column(ACTUAL),
        borderColor: historicalColor,
        backgroundColor: historicalColor,
        borderWidth: 3,
        pointRadius: 0,
        fill: false,
        tension: 0.25,
      },
      {
        label: FORECAST,
        data: column(FORECAST),
        borderColor: forecastColor,
        backgroundColor: forecastColor,
        borderWidth: 3,
        borderDash: [8, 5],
        pointRadius: 0,
        fill: false,
        tension: 0.25,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 20 } },
    plugins: {
      title: {
        display: true,
        text: "timeseries-forecast-uncertainty · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item) => item.text !== LOWER_80 && item.text !== LOWER_95,
        },
      },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          autoSkip: true,
          maxRotation: 0,
        },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: Y_TITLE, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [forecastDividerPlugin],
});
