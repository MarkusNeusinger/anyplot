// anyplot.ai
// spectrogram-basic: Spectrogram Time-Frequency Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Small fixed-seed LCG for reproducible broadband background noise (no Math.random).
let noiseSeed = 42;
function nextNoise() {
  noiseSeed = (noiseSeed * 1103515245 + 12345) & 0x7fffffff;
  return (noiseSeed / 0x7fffffff) * 2 - 1;
}

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: sample_rate
const AMPLITUDE = "Amplitude"; // role: signal

// Data: a linear chirp 200 Hz -> 3000 Hz in broadband noise, one row per sample
const sampleRate = 8000; // Hz
const duration = 3.0; // seconds
const startFreq = 200; // Hz
const endFreq = 3000; // Hz
const chirpRate = (endFreq - startFreq) / duration;
const data = Array.from({ length: Math.round(sampleRate * duration) }, (_, n) => {
  const time = n / sampleRate;
  const phase = 2 * Math.PI * (startFreq * time + (chirpRate * time * time) / 2);
  return { [TIME]: time, [AMPLITUDE]: Math.sin(phase) + 0.05 * nextNoise() };
});

// Plot: reads only data and the constants above
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const rampColors = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

const signal = Float64Array.from(data, (d) => d[AMPLITUDE] ?? 0);
const numSamples = signal.length;
const sampleRateHz = Math.round(1 / (data[1][TIME] - data[0][TIME]));

// --- Short-time Fourier transform --------------------------------------------
const windowSize = Math.min(256, 2 ** Math.floor(Math.log2(numSamples))); // power of two for the FFT below
const hopSize = Math.max(1, Math.round(windowSize * 0.78));
const numFreqBins = windowSize / 2 + 1;
const numFrames = Math.floor((numSamples - windowSize) / hopSize) + 1;

const hannWindow = new Float64Array(windowSize);
for (let i = 0; i < windowSize; i++) {
  hannWindow[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (windowSize - 1));
}

// In-place iterative radix-2 Cooley-Tukey FFT (real/imag arrays, length = power of two).
function fft(real, imag) {
  const n = real.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      [real[i], real[j]] = [real[j], real[i]];
      [imag[i], imag[j]] = [imag[j], imag[i]];
    }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const angle = (-2 * Math.PI) / len;
    const wr = Math.cos(angle);
    const wi = Math.sin(angle);
    for (let i = 0; i < n; i += len) {
      let curWr = 1;
      let curWi = 0;
      for (let k = 0; k < len / 2; k++) {
        const evenR = real[i + k];
        const evenI = imag[i + k];
        const oddR = real[i + k + len / 2] * curWr - imag[i + k + len / 2] * curWi;
        const oddI = real[i + k + len / 2] * curWi + imag[i + k + len / 2] * curWr;
        real[i + k] = evenR + oddR;
        imag[i + k] = evenI + oddI;
        real[i + k + len / 2] = evenR - oddR;
        imag[i + k + len / 2] = evenI - oddI;
        const nextWr = curWr * wr - curWi * wi;
        const nextWi = curWr * wi + curWi * wr;
        curWr = nextWr;
        curWi = nextWi;
      }
    }
  }
}

const timeLabels = [];
const freqLabels = [];
for (let f = 0; f < numFreqBins; f++) {
  freqLabels.push(Math.round((f * sampleRateHz) / windowSize));
}

// Label every 500 Hz: the bin spacing is sampleRate / windowSize.
const freqTickStep = Math.max(1, Math.round(500 / (sampleRateHz / windowSize)));

let peakDb = -Infinity;
const powerDb = [];
for (let frame = 0; frame < numFrames; frame++) {
  const start = frame * hopSize;
  timeLabels.push((start / sampleRateHz).toFixed(2));

  const real = new Float64Array(windowSize);
  const imag = new Float64Array(windowSize);
  for (let i = 0; i < windowSize; i++) {
    real[i] = signal[start + i] * hannWindow[i];
  }
  fft(real, imag);

  for (let f = 0; f < numFreqBins; f++) {
    const magnitude = Math.sqrt(real[f] * real[f] + imag[f] * imag[f]) / windowSize;
    const db = 20 * Math.log10(magnitude + 1e-8);
    if (db > peakDb) peakDb = db;
    powerDb.push([frame, f, db]);
  }
}

// Normalize to dB relative to the signal's peak, floored at -80 dB.
const heatmapData = powerDb.map(([frame, f, db]) => [frame, f, Math.round(Math.max(db - peakDb, -80) * 10) / 10]);

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "spectrogram-basic · javascript · echarts · anyplot.ai",
    subtext: "Frequency content rising through a broadband noise floor",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: {
    formatter: (params) => `${params.value[2]} dB`,
  },
  grid: { left: 100, right: 170, top: 110, bottom: 90 },
  xAxis: {
    type: "category",
    data: timeLabels,
    name: TIME,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13, interval: Math.round(numFrames / 8) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: freqLabels,
    name: "Frequency (Hz)",
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13, interval: (i) => i % freqTickStep === 0 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  visualMap: {
    min: -80,
    max: 0,
    calculable: false,
    orient: "vertical",
    itemWidth: 16,
    itemHeight: 220,
    right: 30,
    top: "middle",
    text: ["Power (dB re peak)\n0 dB", "-80 dB"],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: rampColors },
  },
  series: [
    {
      type: "heatmap",
      data: heatmapData,
      itemStyle: { borderWidth: 0 },
      progressive: 4000,
    },
  ],
});
