// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const AMPLITUDE = "Amplitude (dB)"; // role: amplitude

// Data: replace this block with your own records, one object per row
// (synthetic FFT spectrum of a plucked string, A4 = 440 Hz with 7 harmonics)
let lcgState = 42; // fixed-seed LCG, the browser has no seeded Math.random
function rand() {
  lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
  return lcgState / 4294967296;
}
const nBins = 512;
const fundamental = 440;
const harmonicLevelsDb = [0, -8, -14, -19, -24, -29, -34];
const peaks = harmonicLevelsDb.map((db, i) => ({ frequency: (i + 1) * fundamental, amplitudeDb: db }));
const logStep = Math.log10(20000 / 20) / (nBins - 1);
const data = Array.from({ length: nBins }, (_, i) => {
  const frequency = 20 * 10 ** (i * logStep);
  const noiseDb = -72 - 6 * Math.log10(frequency / 100) + (rand() - 0.5) * 3;
  const peakDb = Math.max(
    ...peaks.map((p) => p.amplitudeDb - 55 * (Math.log2(frequency / p.frequency) / 0.05) ** 2),
  );
  return { [FREQUENCY]: frequency, [AMPLITUDE]: Math.max(noiseDb, peakDb) };
});

// Plot: reads only data and the constants above
const spectrum = data.map((d) => ({ x: d[FREQUENCY], y: d[AMPLITUDE] }));
const freqMin = Math.min(...spectrum.map((p) => p.x));
const freqMax = Math.max(...spectrum.map((p) => p.x));
const ampLow = Math.min(...spectrum.map((p) => p.y));
const ampHigh = Math.max(...spectrum.map((p) => p.y));
const yFloor = Math.floor(ampLow / 10) * 10;
const peak = spectrum.reduce((best, p) => (p.y > best.y ? p : best));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Custom plugin: names the dominant peak where it sits
const annotatePeak = {
  id: "annotatePeak",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(
      `${Math.round(peak.x)} Hz · dominant peak`,
      scales.x.getPixelForValue(peak.x),
      scales.y.getPixelForValue(peak.y) - 12,
    );
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  plugins: [annotatePeak],
  data: {
    datasets: [
      {
        label: AMPLITUDE,
        data: spectrum,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0] + "26",
        borderWidth: 2.5,
        pointRadius: 0,
        fill: "start",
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
        text: "spectrum-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: freqMin,
        max: freqMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          // label the 1-2-5 steps of each decade only
          callback: (value) => {
            const mantissa = value / 10 ** Math.floor(Math.log10(value) + 1e-9);
            if (![1, 2, 5].some((m) => Math.abs(mantissa - m) < 1e-6)) return null;
            return value >= 1000 ? `${value / 1000}k` : `${value}`;
          },
        },
        grid: { display: false },
        title: { display: true, text: FREQUENCY, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: yFloor,
        max: Math.ceil(ampHigh / 10) * 10 + 10,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: AMPLITUDE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
