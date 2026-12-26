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

// Data: an invented 20 s boat engine recording at 2,048 samples a second:
// faint noise falling with frequency, a short crank at 2 s, idling at 25 Hz with
// many harmonics, then a smooth rise from 9 s to a steady 80 Hz at 15 s
const sampleRate = 2048; // Hz
const duration = 20; // seconds
const crankStart = 2.0; // s
const crankEnd = 2.6; // s
const idleFreq = 25; // Hz
const fullFreq = 80; // Hz
const riseStart = 9; // s
const riseEnd = 15; // s
const maxHarmonic = 40;
let enginePhase = 0;
let crankPhase = 0;
let rumble = 0;
const data = Array.from({ length: Math.round(sampleRate * duration) }, (_, n) => {
  const time = n / sampleRate;
  // Noise: a one-pole low-pass of white noise, so its power falls with frequency
  rumble = 0.96 * rumble + nextNoise();
  let value = 0.006 * rumble;
  // Crank: a rough 12 Hz starter pulse train fading out
  if (time >= crankStart && time < crankEnd) {
    const x = (time - crankStart) / (crankEnd - crankStart);
    crankPhase += (2 * Math.PI * 12) / sampleRate;
    let burst = 0;
    for (let k = 1; k <= 6; k++) burst += Math.sin(k * crankPhase) / k;
    value += 0.35 * Math.sin(Math.PI * x) * burst;
  }
  // Engine: starts after the crank, idles, then rises smoothly to full speed
  if (time >= crankEnd) {
    const r = Math.min(1, Math.max(0, (time - riseStart) / (riseEnd - riseStart)));
    const freq = idleFreq + (fullFreq - idleFreq) * r * r * (3 - 2 * r);
    enginePhase += (2 * Math.PI * freq) / sampleRate;
    const fadeIn = Math.min(1, (time - crankEnd) / 0.4);
    let engine = 0;
    for (let k = 1; k <= maxHarmonic && k * freq < sampleRate / 2; k++) {
      engine += Math.sin(k * enginePhase + k * k * 0.3) / k ** 1.3;
    }
    value += 0.3 * fadeIn * engine;
  }
  return { [TIME]: time, [AMPLITUDE]: value };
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

// Round tick values from 0 up to a limit, about ten of them unless the step is given
const niceStep = (span) => {
  const raw = span / 10;
  const mag = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].find((m) => m * mag >= raw) * mag;
};

const signal = Float64Array.from(data, (d) => d[AMPLITUDE] ?? 0);
const numSamples = signal.length;
const sampleRateHz = Math.round(1 / (data[1][TIME] - data[0][TIME]));
const totalSeconds = numSamples / sampleRateHz;

// --- Short-time Fourier transform --------------------------------------------
const windowSize = Math.min(512, 2 ** Math.floor(Math.log2(numSamples))); // power of two for the FFT below
const hopSize = Math.max(1, windowSize / 4);
const maxFreq = Math.min(500, sampleRateHz / 2); // Hz shown on the frequency axis
const binWidth = sampleRateHz / windowSize; // Hz
const numFreqBins = Math.floor(maxFreq / binWidth) + 1;
const numFrames = Math.floor((numSamples - windowSize) / hopSize) + 1;
const hopSeconds = hopSize / sampleRateHz;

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

// Each column stands at the center time of its window; empty columns pad both ends
// so the time axis runs from 0 s to the end of the recording.
const firstCenter = windowSize / 2 / sampleRateHz;
const padBefore = Math.round(firstCenter / hopSeconds);
const lastCenter = firstCenter + (numFrames - 1) * hopSeconds;
const padAfter = Math.round((totalSeconds - lastCenter) / hopSeconds);
const columnTimes = Array.from({ length: padBefore + numFrames + padAfter }, (_, c) => firstCenter + (c - padBefore) * hopSeconds);
const binFreqs = Array.from({ length: numFreqBins }, (_, f) => f * binWidth);

let peakDb = -Infinity;
const powerDb = [];
for (let frame = 0; frame < numFrames; frame++) {
  const start = frame * hopSize;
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
    powerDb.push([frame + padBefore, f, db]);
  }
}

// Normalize to dB relative to the signal's peak, floored at the bottom of the color bar.
const dbFloor = -60;
const heatmapData = powerDb.map(([col, f, db]) => [col, f, Math.round(Math.max(db - peakDb, dbFloor) * 10) / 10]);

// Axis ticks on round values: the label sits on the category nearest to the value.
const tickLabels = (positions, step, halfWidth) => {
  const labels = new Map();
  for (let v = 0; v <= positions[positions.length - 1] + halfWidth; v += step) {
    const nearest = positions.reduce((best, p, i) => (Math.abs(p - v) < Math.abs(positions[best] - v) ? i : best), 0);
    if (Math.abs(positions[nearest] - v) <= halfWidth) labels.set(nearest, String(Math.round(v * 1000) / 1000));
  }
  return labels;
};
const timeTicks = tickLabels(columnTimes, niceStep(totalSeconds), hopSeconds / 2);
const freqTicks = tickLabels(binFreqs, 100, binWidth / 2);

// Color bar: a column of levels from the floor up to 0 dB, ticks every 10 dB
const barStep = 0.5;
const barLevels = Array.from({ length: Math.round(-dbFloor / barStep) + 1 }, (_, i) => dbFloor + i * barStep);
const barTicks = new Map(barLevels.flatMap((v, i) => (Math.abs(v / 10 - Math.round(v / 10)) < 1e-9 ? [[i, String(Math.round(v))]] : [])));
const barData = barLevels.map((v, i) => [0, i, v]);

const axisStyle = (name, gap) => ({
  name,
  nameLocation: "middle",
  nameGap: gap,
  nameTextStyle: { color: t.ink, fontSize: 16 },
  axisLabel: { color: t.inkSoft, fontSize: 13 },
  axisLine: { lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
  splitLine: { show: false },
});
const gridBox = { top: 110, bottom: 90 };

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "spectrogram-basic · javascript · echarts · anyplot.ai",
    subtext: "Invented recording of a boat engine that starts, idles and speeds up",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (p) =>
      p.seriesIndex === 0
        ? `Time: ${columnTimes[p.value[0]].toFixed(2)} s<br/>Frequency: ${Math.round(binFreqs[p.value[1]])} Hz<br/>Level: ${p.value[2]} dB`
        : `Level: ${p.value[2]} dB`,
  },
  visualMap: {
    show: false,
    min: dbFloor,
    max: 0,
    seriesIndex: [0, 1],
    inRange: { color: rampColors },
  },
  grid: [
    { left: 100, right: 190, ...gridBox },
    { right: 110, width: 24, ...gridBox },
  ],
  xAxis: [
    {
      gridIndex: 0,
      type: "category",
      data: columnTimes,
      ...axisStyle(TIME, 45),
      axisLabel: { color: t.inkSoft, fontSize: 13, interval: (i) => timeTicks.has(i), formatter: (_, i) => timeTicks.get(i) ?? "" },
    },
    { gridIndex: 1, type: "category", data: [0], show: false },
  ],
  yAxis: [
    {
      gridIndex: 0,
      type: "category",
      data: binFreqs,
      ...axisStyle("Frequency (Hz)", 65),
      axisLabel: { color: t.inkSoft, fontSize: 13, interval: (i) => freqTicks.has(i), formatter: (_, i) => freqTicks.get(i) ?? "" },
    },
    {
      gridIndex: 1,
      type: "category",
      position: "right",
      data: barLevels,
      ...axisStyle("Power (dB re peak)", 62),
      axisLabel: { color: t.inkSoft, fontSize: 13, interval: (i) => barTicks.has(i), formatter: (_, i) => barTicks.get(i) ?? "" },
      axisTick: { show: true, alignWithLabel: true, interval: (i) => barTicks.has(i), length: 6, lineStyle: { color: t.inkSoft } },
    },
  ],
  series: [
    {
      type: "heatmap",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: heatmapData,
      itemStyle: { borderWidth: 0 },
      progressive: 4000,
    },
    {
      type: "heatmap",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: barData,
      itemStyle: { borderWidth: 0 },
      tooltip: { show: false },
    },
  ],
});
