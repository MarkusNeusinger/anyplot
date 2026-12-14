// anyplot.ai
// spectrogram-mel: Mel-Spectrogram for Audio Analysis
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Imprint sequential ramp (fields stops, theme-aware) sampled at 256 even steps
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const even = (stops) => Array.from({ length: 256 }, (_, k) => rampAt(stops, k / 255));

// Radix-2 Cooley-Tukey FFT (in place)
function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      let tmp = re[i]; re[i] = re[j]; re[j] = tmp;
      tmp = im[i]; im[i] = im[j]; im[j] = tmp;
    }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = -2 * Math.PI / len;
    const wc = Math.cos(ang), ws = Math.sin(ang);
    const half = len >> 1;
    for (let i = 0; i < n; i += len) {
      let wr = 1, wi = 0;
      for (let k = 0; k < half; k++) {
        const ur = re[i + k], ui = im[i + k];
        const vr = re[i + k + half] * wr - im[i + k + half] * wi;
        const vi = re[i + k + half] * wi + im[i + k + half] * wr;
        re[i + k] = ur + vr; im[i + k] = ui + vi;
        re[i + k + half] = ur - vr; im[i + k + half] = ui - vi;
        const nwr = wr * wc - wi * ws;
        wi = wr * ws + wi * wc;
        wr = nwr;
      }
    }
  }
}

const hzToMel = (hz) => 2595 * Math.log10(1 + hz / 700);
const melToHz = (mel) => 700 * (Math.pow(10, mel / 2595) - 1);

// Columns: set these to your data's column names
const AMPLITUDE = "Amplitude";  // role: audio_signal
const SAMPLE_RATE = "Sample rate (Hz)";  // role: sample_rate
const MEL_BANDS = "Mel bands";  // role: n_mels

// Parameters of the mel-spectrogram (roles sample_rate and n_mels)
const SR = 22050;  // sample rate in Hz
const N_MELS = 64;  // mel filter banks
const N_FFT = 2048;
const HOP = 512;
const F_MIN = 20;
const F_MAX = 8000;
const DB_MIN = -80;

// Data: replace this block with your own samples, one object per sample (mono)
// Synthesized audio: C-major ascending scale (C4 to A4), five harmonics per note
const DURATION = 2.0;
const notes = [261.63, 293.66, 329.63, 349.23, 392.0, 440.0];
const harmonicAmp = [0.55, 0.30, 0.17, 0.10, 0.05];
const data = Array.from({ length: Math.floor(SR * DURATION) }, (_, i) => {
  const ts = i / SR;
  const f0 = notes[Math.min(Math.floor(ts / (DURATION / notes.length)), notes.length - 1)];
  return { [AMPLITUDE]: harmonicAmp.reduce((v, a, h) => v + a * Math.sin(2 * Math.PI * (h + 1) * f0 * ts), 0) };
});

// Plot: reads only data and the constants above
const signal = Float64Array.from(data, (d) => d[AMPLITUDE] ?? 0);
const N_SAMPLES = signal.length;
const hann = Float64Array.from({ length: N_FFT }, (_, i) => 0.5 * (1 - Math.cos(2 * Math.PI * i / (N_FFT - 1))));

const N_BINS = Math.floor(N_FFT / 2) + 1;
const melMin = hzToMel(F_MIN);
const melMax = hzToMel(F_MAX);
const melEdgeHz = Array.from({ length: N_MELS + 2 }, (_, i) =>
  melToHz(melMin + (melMax - melMin) * i / (N_MELS + 1))
);
const edgeBins = melEdgeHz.map((hz) => Math.floor((N_FFT + 1) * hz / SR));
const filters = Array.from({ length: N_MELS }, (_, m) => {
  const b0 = edgeBins[m], b1 = edgeBins[m + 1], b2 = edgeBins[m + 2];
  const entries = [];
  for (let k = b0; k < b1; k++) entries.push([k, (k - b0) / (b1 - b0)]);
  for (let k = b1; k <= b2; k++) if (b2 > b1) entries.push([k, (b2 - k) / (b2 - b1)]);
  return entries;
});

const nFrames = Math.max(1, Math.floor((N_SAMPLES - N_FFT) / HOP) + 1);
const re = new Float64Array(N_FFT);
const im = new Float64Array(N_FFT);
const power = new Float64Array(N_BINS);
const melSpec = [];
for (let fr = 0; fr < nFrames; fr++) {
  for (let i = 0; i < N_FFT; i++) {
    re[i] = (signal[fr * HOP + i] ?? 0) * hann[i];
    im[i] = 0;
  }
  fft(re, im);
  for (let k = 0; k < N_BINS; k++) power[k] = re[k] * re[k] + im[k] * im[k];
  melSpec.push(filters.map((f) => Math.max(f.reduce((s, [k, w]) => s + w * power[k], 0), 1e-20)));
}
const maxPow = Math.max(...melSpec.map((fr) => Math.max(...fr)));

// Heatmap cells [frame, mel band, dB re peak]
const cells = [];
melSpec.forEach((fr, fi) => {
  fr.forEach((p, m) => cells.push([fi, m, Math.round(Math.max(10 * Math.log10(p / maxPow), DB_MIN) * 10) / 10]));
});
const dbLo = DB_MIN;
const dbHi = 0;
const dbTicks = Array.from({ length: Math.floor((dbHi - dbLo) / 20) + 1 }, (_, i) => dbHi - 20 * i);
const BAR_H = 320;
const barTop = (window.ANYPLOT_SIZE.height - BAR_H) / 2;

const timeLabels = Array.from({ length: nFrames }, (_, i) => (i * HOP / SR).toFixed(2));
const freqLabels = melEdgeHz.slice(1, N_MELS + 1).map((hz) => (hz < 1000 ? Math.round(hz) + " Hz" : (hz / 1000).toFixed(1) + " kHz"));
const xInterval = Math.max(0, Math.ceil(nFrames / 4) - 1);
const yInterval = Math.max(0, Math.ceil(N_MELS / 8) - 1);

const titleText = "C Major Scale · spectrogram-mel · javascript · echarts · anyplot.ai";
const titleSize = Math.max(15, Math.round(22 * Math.min(1, 67 / titleText.length)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",

  title: {
    text: titleText,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: titleSize, fontWeight: "bold" },
  },

  grid: { left: 130, right: 190, top: 90, bottom: 90 },

  xAxis: {
    type: "category",
    data: timeLabels,
    name: "Time (s)",
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: xInterval, formatter: (v) => v + "s" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  yAxis: {
    type: "category",
    data: freqLabels,
    name: "Frequency (Mel scale)",
    nameLocation: "middle",
    nameGap: 95,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 13, interval: yInterval },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  // Imprint sequential ramp for filled cells
  // The visualMap only maps colors; the color bar with 20 dB steps is drawn as graphics
  visualMap: {
    show: false,
    min: dbLo,
    max: dbHi,
    inRange: { color: even(t.seqFields) },
  },

  graphic: [
    {
      type: "text",
      right: 40,
      top: barTop - 42,
      style: { text: "Power (dB re peak)", fill: t.ink, fontSize: 16, fontWeight: "bold", textAlign: "right" },
    },
    {
      type: "rect",
      right: 70,
      top: barTop,
      shape: { width: 24, height: BAR_H },
      style: {
        fill: new echarts.graphic.LinearGradient(0, 0, 0, 1, even(t.seqFields).map((c, k, a) => ({ offset: 1 - k / (a.length - 1), color: c })).reverse()),
      },
    },
    ...dbTicks.map((db) => ({
      type: "text",
      right: 18,
      top: barTop + BAR_H * (dbHi - db) / (dbHi - dbLo) - 9,
      style: { text: db + " dB", fill: t.inkSoft, fontSize: 14, textAlign: "right" },
    })),
  ],

  series: [{
    type: "heatmap",
    data: cells,
    progressive: 0,
    emphasis: { disabled: true },
    label: { show: false },
  }],

  tooltip: { show: false },
});
