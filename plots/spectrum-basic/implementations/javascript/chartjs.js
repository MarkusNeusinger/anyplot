// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const AMPLITUDE = "Current (dB re 50 Hz component)"; // role: amplitude

// Data: replace this block with your own records, one object per row
// (supply current of an invented six-pulse motor drive: 50 Hz fundamental and its
// characteristic harmonics 5, 7, 11, 13, 17 and 19 over a noise floor, 1 Hz bins)
let lcgState = 42; // fixed-seed LCG, the browser has no seeded Math.random
function rand() {
  lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
  return lcgState / 4294967296;
}
const lineLevelsDb = { 50: 0, 250: -14, 350: -17, 550: -21, 650: -22, 850: -25, 950: -26 };
const data = Array.from({ length: 1001 }, (_, f) => {
  const floorDb = -70 + (rand() - 0.5) * 6;
  const lineDb = Math.max(
    ...Object.entries(lineLevelsDb).map(([hz, db]) => (Math.abs(f - hz) === 0 ? db : Math.abs(f - hz) === 1 ? db - 30 : -Infinity)),
  );
  return { [FREQUENCY]: f, [AMPLITUDE]: Math.max(floorDb, lineDb) };
});

// Plot: reads only data and the constants above
const spectrum = data.map((d) => ({ x: d[FREQUENCY], y: d[AMPLITUDE] }));
const freqMin = Math.min(...spectrum.map((p) => p.x));
const freqMax = Math.max(...spectrum.map((p) => p.x));
const ampLow = Math.min(...spectrum.map((p) => p.y));
const ampHigh = Math.max(...spectrum.map((p) => p.y));
const sortedAmp = spectrum.map((p) => p.y).sort((a, b) => a - b);
const medianAmp = sortedAmp[Math.floor(sortedAmp.length / 2)];
// the dominant lines: local maxima standing well above the floor
const peaks = spectrum.filter(
  (p, i) => p.y > medianAmp + 20 && p.y >= (spectrum[i - 1]?.y ?? -Infinity) && p.y >= (spectrum[i + 1]?.y ?? -Infinity),
);
const minus = (v) => v.toFixed(1).replace("-", "−");

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Custom plugin: writes each line's frequency right above its tip
const annotatePeaks = {
  id: "annotatePeaks",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "center";
    for (const p of peaks) {
      ctx.fillText(`${p.x} Hz`, scales.x.getPixelForValue(p.x), scales.y.getPixelForValue(p.y) - 10);
    }
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  plugins: [annotatePeaks],
  data: {
    datasets: [
      {
        label: AMPLITUDE,
        data: spectrum,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0] + "26",
        borderWidth: 2.5,
        pointRadius: 0,
        pointHoverRadius: 5,
        fill: "start",
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", axis: "x", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "Supply Current of a Motor Drive · spectrum-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        displayColors: false,
        callbacks: {
          title: (items) => `${items[0].parsed.x} Hz`,
          label: (item) => `${minus(item.parsed.y)} dB`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: freqMin,
        max: freqMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 100 },
        grid: { display: false },
        title: { display: true, text: FREQUENCY, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: Math.floor(ampLow / 20) * 20 - 10, // 20 dB steps offset by 10 keep gridlines clear of the frequency labels
        max: Math.ceil(ampHigh / 20) * 20 + 10,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 20, callback: (v) => String(v).replace("-", "−") },
        grid: { color: t.grid },
        title: { display: true, text: AMPLITUDE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
