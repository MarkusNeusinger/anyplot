// anyplot.ai
// audiogram-clinical: Clinical Audiogram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
// Semantic color exception: red/blue are universal audiogram conventions
const RIGHT_COLOR = "#AE3030"; // matte red — right-ear clinical convention
const LEFT_COLOR = "#4467A3"; // Imprint blue — left-ear clinical convention
const DARK = window.ANYPLOT_THEME === "dark";
// Clinical hearing-level scale in dB HL (inverted axis, standard audiogram range)
const LEVEL_MIN = -10;
const LEVEL_MAX = 120;
// Severity bands per WHO audiometric classification; fills are stronger on the dark page
const severityBands = [
  { min: LEVEL_MIN, max: 25, rgb: "0,158,115", alpha: [0.07, 0.14], label: "Normal" },
  { min: 25, max: 40, rgb: "221,204,119", alpha: [0.13, 0.2], label: "Mild" },
  { min: 40, max: 55, rgb: "189,130,51", alpha: [0.13, 0.22], label: "Moderate" },
  { min: 55, max: 70, rgb: "189,130,51", alpha: [0.21, 0.34], label: "Mod. Severe" },
  { min: 70, max: 90, rgb: "174,48,48", alpha: [0.13, 0.24], label: "Severe" },
  { min: 90, max: LEVEL_MAX, rgb: "174,48,48", alpha: [0.22, 0.36], label: "Profound" },
].map((b) => ({ ...b, fill: `rgba(${b.rgb},${b.alpha[DARK ? 1 : 0]})` }));

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const RIGHT = "Right Ear (O)"; // role: threshold_right
const LEFT = "Left Ear (X)"; // role: threshold_left

// Data: pure-tone audiometry, high-frequency sensorineural notch (occupational noise)
const data = [
  { [FREQUENCY]: 125, [RIGHT]: 15, [LEFT]: 10 },
  { [FREQUENCY]: 250, [RIGHT]: 20, [LEFT]: 15 },
  { [FREQUENCY]: 500, [RIGHT]: 25, [LEFT]: 20 },
  { [FREQUENCY]: 1000, [RIGHT]: 30, [LEFT]: 25 },
  { [FREQUENCY]: 2000, [RIGHT]: 50, [LEFT]: 40 },
  { [FREQUENCY]: 4000, [RIGHT]: 75, [LEFT]: 65 },
  { [FREQUENCY]: 8000, [RIGHT]: 80, [LEFT]: 70 },
];

// Plot: reads only data and the constants above
const frequencies = data.map((d) => d[FREQUENCY]);
const freqLabel = (v) => (v >= 1000 ? `${v / 1000}k` : `${v}`);

// --- Plugin: severity band fills (behind grid) and labels (in right margin) -
const severityPlugin = {
  id: "severityPlugin",
  beforeDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    if (!chartArea || !scales.y) return;
    const yScale = scales.y;
    ctx.save();
    ctx.beginPath();
    ctx.rect(chartArea.left, chartArea.top, chartArea.width, chartArea.height);
    ctx.clip();
    severityBands.forEach(({ min, max, fill }) => {
      const y1     = yScale.getPixelForValue(min);
      const y2     = yScale.getPixelForValue(max);
      const top    = Math.min(y1, y2);
      const height = Math.abs(y2 - y1);
      ctx.fillStyle = fill;
      ctx.fillRect(chartArea.left, top, chartArea.width, height);
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    if (!chartArea || !scales.y) return;
    const yScale = scales.y;
    ctx.save();
    ctx.font = "13px system-ui, sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillStyle = t.inkSoft;
    severityBands.forEach(({ min, max, label }) => {
      const y1   = yScale.getPixelForValue(min);
      const y2   = yScale.getPixelForValue(max);
      const midY = (y1 + y2) / 2;
      ctx.fillText(label, chartArea.right + 10, midY);
    });
    ctx.restore();
  },
};

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ------------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  plugins: [severityPlugin],
  data: {
    datasets: [
      {
        label: RIGHT,
        data: data.map((d) => ({ x: d[FREQUENCY], y: d[RIGHT] })),
        borderColor: RIGHT_COLOR,
        backgroundColor: RIGHT_COLOR,
        pointStyle: "circle",
        pointRadius: 9,
        pointHoverRadius: 11,
        pointBorderColor: RIGHT_COLOR,
        pointBorderWidth: 2.5,
        pointBackgroundColor: t.pageBg,
        borderWidth: 2.5,
        tension: 0,
      },
      {
        label: LEFT,
        data: data.map((d) => ({ x: d[FREQUENCY], y: d[LEFT] })),
        borderColor: LEFT_COLOR,
        backgroundColor: LEFT_COLOR,
        pointStyle: "crossRot",
        pointRadius: 10,
        pointHoverRadius: 12,
        pointBorderColor: LEFT_COLOR,
        pointBorderWidth: 3,
        pointBackgroundColor: LEFT_COLOR,
        borderWidth: 2.5,
        borderDash: [7, 4],
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { top: 16, right: 120, bottom: 24, left: 10 },
    },
    plugins: {
      title: {
        display: true,
        text: "audiogram-clinical · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 8, bottom: 14 },
      },
      legend: {
        display: true,
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          boxWidth: 16,
          boxHeight: 16,
          padding: 24,
        },
      },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: Math.min(...frequencies) * 0.8,
        max: Math.max(...frequencies) * 1.25,
        title: {
          display: true,
          text: FREQUENCY,
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { top: 10 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => freqLabel(value),
        },
        afterBuildTicks(scale) {
          scale.ticks = frequencies.map((v) => ({ value: v }));
        },
        border: { color: t.grid },
        grid: {
          color: t.grid,
        },
      },
      y: {
        reverse: true,
        min: LEVEL_MIN,
        max: LEVEL_MAX,
        title: {
          display: true,
          text: "Hearing Level (dB HL)",
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { bottom: 10 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 10,
        },
        border: { color: t.grid },
        grid: {
          color: t.grid,
        },
      },
    },
  },
});
