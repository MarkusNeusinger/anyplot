// anyplot.ai
// spectrogram-basic: Spectrogram Time-Frequency Heatmap
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const DYNAMIC_RANGE_DB = 45; // display range below the loudest bin, so the faint harmonic stays visible

// Columns: set these to your data's column names
const SIGNAL = "Signal (amplitude)"; // role: signal
const SAMPLE_RATE = "Sample rate (Hz)"; // role: sample_rate

// Data: replace this block with your own records, one object per sample
// (machinery vibration during a speed ramp-up: a 20 -> 150 Hz chirp, its 2x
// bearing-fault harmonic and a noise floor, sampled at 1 kHz for 3 s)
const data = (() => {
  const rate = 1000;
  const seconds = 3.0;
  const startFreq = 20;
  const endFreq = 150;
  const chirpRate = (endFreq - startFreq) / seconds;
  // Tiny fixed-seed LCG for reproducible noise (the browser has no seeded RNG).
  let lcgState = 42;
  const nextRandom = () => {
    lcgState = (lcgState * 1103515245 + 12345) & 0x7fffffff;
    return lcgState / 0x7fffffff;
  };
  const rows = [];
  for (let n = 0; n < Math.round(rate * seconds); n++) {
    const time = n / rate;
    const phase = 2 * Math.PI * (startFreq * time + (chirpRate * time * time) / 2);
    const value = Math.sin(phase) + 0.5 * Math.sin(2 * phase) + 0.15 * (nextRandom() * 2 - 1);
    rows.push({ [SIGNAL]: value, [SAMPLE_RATE]: rate });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const sampleRate = data.find((d) => d[SAMPLE_RATE] != null)[SAMPLE_RATE];
const signal = Float64Array.from(data, (d) => d[SIGNAL] ?? NaN);

// --- Short-time Fourier transform (windowed DFT) ----------------------------
const windowSize = Math.min(Math.round(sampleRate / 5), signal.length); // 0.2 s window
const hopSize = Math.max(1, Math.round(windowSize / 10));
const maxFreqHz = sampleRate * 0.35;
const freqBinWidth = sampleRate / windowSize; // Hz per bin
const numFreqBins = Math.min(Math.floor(maxFreqHz / freqBinWidth) + 1, Math.floor(windowSize / 2) + 1);
const numTimeBins = Math.floor((signal.length - windowSize) / hopSize) + 1;
// Axis bounds: the full signal duration and the top bin's upper edge.
const xAxisMax = signal.length / sampleRate;
const yAxisMax = (numFreqBins - 0.5) * freqBinWidth;

const hannWindow = Float64Array.from({ length: windowSize }, (_, n) => 0.5 - 0.5 * Math.cos((2 * Math.PI * n) / (windowSize - 1)));

// Precomputed twiddle factors avoid millions of Math.cos/sin calls below.
const twiddleCos = Float64Array.from({ length: windowSize }, (_, m) => Math.cos((-2 * Math.PI * m) / windowSize));
const twiddleSin = Float64Array.from({ length: windowSize }, (_, m) => Math.sin((-2 * Math.PI * m) / windowSize));

const powerDb = []; // powerDb[timeBin][freqBin]
let maxDb = -Infinity;
for (let ti = 0; ti < numTimeBins; ti++) {
  const start = ti * hopSize;
  const row = new Float64Array(numFreqBins);
  for (let k = 0; k < numFreqBins; k++) {
    let re = 0;
    let im = 0;
    for (let n = 0; n < windowSize; n++) {
      const sample = signal[start + n] * hannWindow[n];
      const idx = (k * n) % windowSize;
      re += sample * twiddleCos[idx];
      im += sample * twiddleSin[idx];
    }
    const db = 10 * Math.log10((re * re + im * im) / windowSize + 1e-12);
    row[k] = db;
    if (db > maxDb) maxDb = db;
  }
  powerDb.push(row);
}

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB.
const rampAt = (stops, v) => {
  // a missing value draws nothing, never the low end
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorForDb = (db) => rampAt(t.seqFields, (Math.max(-DYNAMIC_RANGE_DB, Math.min(0, db - maxDb)) + DYNAMIC_RANGE_DB) / DYNAMIC_RANGE_DB);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Heatmap cells: one rect point per time/frequency bin -------------------
// Each point sits at its window centre time and its bin centre frequency.
const cells = [];
for (let ti = 0; ti < numTimeBins; ti++) {
  const centreTime = (ti * hopSize + windowSize / 2) / sampleRate;
  for (let fi = 0; fi < numFreqBins; fi++) {
    cells.push({ x: centreTime, y: fi * freqBinWidth, db: powerDb[ti][fi] });
  }
}

// --- Colorbar plugin ---------------------------------------------------------
const colorbarWidth = 22;
const spectrogramPlugin = {
  id: "spectrogramColorbar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barX = chartArea.right + 34;
    const barTop = chartArea.top;
    const barHeight = chartArea.bottom - chartArea.top;

    const gradient = ctx.createLinearGradient(0, barTop + barHeight, 0, barTop);
    t.seqFields.forEach(([p, hex]) => gradient.addColorStop(p, hex));

    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barTop, colorbarWidth, barHeight);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barTop, colorbarWidth, barHeight);

    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const tickCount = 4;
    for (let i = 0; i <= tickCount; i++) {
      const ratio = i / tickCount;
      const value = Math.round(maxDb - DYNAMIC_RANGE_DB * (1 - ratio));
      ctx.fillText(`${value} dB`, barX + colorbarWidth + 8, barTop + barHeight * (1 - ratio));
    }

    ctx.translate(barX + colorbarWidth + 66, barTop + barHeight / 2);
    ctx.rotate(Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.font = "14px sans-serif";
    ctx.fillText("Power (dB)", 0, 0);
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        data: cells,
        pointStyle: "rect",
        borderWidth: 0,
        backgroundColor: (c) => colorForDb(c.raw.db),
        // rect points are 2 * SQRT1_2 * radius tall; pointStyleWidth sets the width.
        // A pixel of overlap keeps neighbouring cells from leaving gaps.
        pointStyleWidth: (c) => c.chart.scales.x.getPixelForValue(hopSize / sampleRate) - c.chart.scales.x.getPixelForValue(0) + 1,
        radius: (c) => (c.chart.scales.y.getPixelForValue(0) - c.chart.scales.y.getPixelForValue(freqBinWidth) + 1) / Math.SQRT2,
        hoverRadius: (c) => (c.chart.scales.y.getPixelForValue(0) - c.chart.scales.y.getPixelForValue(freqBinWidth) + 1) / Math.SQRT2,
      },
    ],
  },
  plugins: [spectrogramPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 145 } },
    plugins: {
      title: {
        display: true,
        text: "spectrogram-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: xAxisMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { color: t.inkSoft },
        title: { display: true, text: "Time (s)", color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: 0,
        max: yAxisMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { color: t.inkSoft },
        title: { display: true, text: "Frequency (Hz)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
