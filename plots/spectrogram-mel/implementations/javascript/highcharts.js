// anyplot.ai
// spectrogram-mel: Mel-Spectrogram for Audio Analysis
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Constants
const FMIN_HZ = 80; // lowest mel band edge
const FMAX_HZ = 850; // highest mel band edge (capped at Nyquist below)
const DB_RANGE = 60; // dynamic range shown below the peak
const N_FFT = 1024;
const HOP = 384;
function hzToMel(hz) {
  return 2595 * Math.log10(1 + hz / 700);
}
function melToHz(mel) {
  return 700 * (Math.pow(10, mel / 2595) - 1);
}

// Columns: set these to your data's column names
const AUDIO_SIGNAL = "Amplitude"; // role: audio_signal
const SAMPLE_RATE = "Sample rate (Hz)"; // role: sample_rate
const N_MELS = "Mel bands"; // role: n_mels

// Data: replace this block with your own samples, one object per audio sample
const MELODY_HZ = [130.81, 164.81, 196.0, 261.63, 329.63, 392.0, 329.63, 261.63];
const NOTE_SECONDS = 0.3;
const RATE = 16000;
let lcgState = 42;
function lcgNext() {
  lcgState = (lcgState * 1664525 + 1013904223) >>> 0;
  return lcgState / 4294967296;
}
const data = Array.from({ length: Math.round(RATE * MELODY_HZ.length * NOTE_SECONDS) }, (_, n) => {
  const time = n / RATE;
  const noteIdx = Math.min(MELODY_HZ.length - 1, Math.floor(time / NOTE_SECONDS));
  const timeInNote = time - noteIdx * NOTE_SECONDS;
  const f0 = MELODY_HZ[noteIdx] * (1 + 0.004 * Math.sin(2 * Math.PI * 5 * time));
  // raised-cosine attack, then a slow decay so each note sustains as a band
  const attack = timeInNote < 0.01 ? 0.5 - 0.5 * Math.cos((Math.PI * timeInNote) / 0.01) : 1;
  const release = timeInNote > 0.27 ? 0.5 + 0.5 * Math.cos((Math.PI * (timeInNote - 0.27)) / 0.03) : 1;
  const envelope = attack * release * Math.exp(-4 * timeInNote);
  const tone = Math.sin(2 * Math.PI * f0 * time) + 0.3 * Math.sin(4 * Math.PI * f0 * time) + 0.12 * Math.sin(6 * Math.PI * f0 * time);
  const breath = (lcgNext() - 0.5) * 0.004;
  return { [AUDIO_SIGNAL]: 0.3 * envelope * tone + breath, [SAMPLE_RATE]: RATE, [N_MELS]: 64 };
});

// Plot: reads only data and the constants above
const samples = data.map((d) => d[AUDIO_SIGNAL] ?? 0);
const sampleRate = data[0][SAMPLE_RATE];
const nMels = data[0][N_MELS];
const nFft = Math.min(N_FFT, samples.length);
const nFrames = Math.max(1, Math.floor((samples.length - nFft) / HOP) + 1);

// Mel band edges and centers, spaced evenly on the mel scale
const fMax = Math.min(FMAX_HZ, sampleRate / 2);
const melMin = hzToMel(FMIN_HZ);
const melMax = hzToMel(fMax);
const hzEdges = Array.from({ length: nMels + 1 }, (_, i) => melToHz(melMin + ((melMax - melMin) * i) / nMels));
const centerHz = Array.from({ length: nMels }, (_, m) => melToHz(melMin + ((melMax - melMin) * (m + 0.5)) / nMels));

// Short-time power at each mel center (Goertzel, Hann window)
function goertzelPower(start, freq) {
  const omega = (2 * Math.PI * freq) / sampleRate;
  const coeff = 2 * Math.cos(omega);
  let s1 = 0;
  let s2 = 0;
  for (let i = 0; i < nFft; i++) {
    const hann = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (nFft - 1));
    const s0 = samples[start + i] * hann + coeff * s1 - s2;
    s2 = s1;
    s1 = s0;
  }
  const real = s1 - s2 * Math.cos(omega);
  const imag = s2 * Math.sin(omega);
  return real * real + imag * imag;
}
const power = Array.from({ length: nFrames }, (_, f) => centerHz.map((hz) => goertzelPower(f * HOP, hz)));
const maxPower = Math.max(...power.flat(), 1e-30);
const dbGrid = power.map((row) => row.map((p) => Math.max(-DB_RANGE, 10 * Math.log10((p + 1e-12 * maxPower) / maxPower))));
const frameSeconds = HOP / sampleRate;
const totalSeconds = ((nFrames - 1) * HOP + nFft) / sampleRate;

// Imprint sequential ramp for filled cells (theme stops from the harness)
function hexToRgb(hex) {
  const v = parseInt(hex.slice(1), 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
}
function rampColor(frac) {
  const stops = t.seqFields;
  const x = Math.max(0, Math.min(1, frac));
  let i = 1;
  while (i < stops.length - 1 && stops[i][0] < x) i++;
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const k = (x - p0) / (p1 - p0);
  const a = hexToRgb(c0);
  const b = hexToRgb(c1);
  return "#" + a.map((v, j) => Math.round(v + (b[j] - v) * k).toString(16).padStart(2, "0")).join("");
}

// One square marker per (frame, mel band) cell, sized to tile the plot area
const MARGIN = { top: 90, right: 170, bottom: 100, left: 110 };
const plotW = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
const plotH = window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom;
const cellW = plotW / nFrames;
const cellH = plotH / nMels;
const cells = dbGrid.flatMap((row, f) =>
  row.map((db, m) => ({ x: (f + 0.5) * frameSeconds, y: m + 0.5, color: rampColor((db + DB_RANGE) / DB_RANGE) }))
);

// Marker symbol that fills a full (non-square) spectrogram cell around its center
Highcharts.SVGRenderer.prototype.symbols.cell = function (x, y, w, h) {
  const cx = x + w / 2;
  const cy = y + h / 2;
  const hw = cellW / 2 + 0.3;
  const hh = cellH / 2 + 0.3;
  return ["M", cx - hw, cy - hh, "L", cx + hw, cy - hh, cx + hw, cy + hh, cx - hw, cy + hh, "Z"];
};

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: MARGIN.top,
    marginRight: MARGIN.right,
    marginBottom: MARGIN.bottom,
    marginLeft: MARGIN.left,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "spectrogram-mel · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Synthetic melody · ${totalSeconds.toFixed(1)} s at ${sampleRate / 1000} kHz · ${nMels} mel bands`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: "Time (s)", style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: nFrames * frameSeconds,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 0.4,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, formatter: function () { return this.value.toFixed(1); } },
  },
  yAxis: {
    title: { text: "Frequency (Hz, mel-scaled)", style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: nMels,
    startOnTick: false,
    endOnTick: false,
    tickPositions: [0, 0.25, 0.5, 0.75, 1].map((q) => q * nMels),
    gridLineWidth: 0,
    lineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return `${Math.round(hzEdges[this.value])} Hz`;
      },
    },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, enableMouseTracking: false, states: { inactive: { opacity: 1 } } } },
  series: [
    {
      type: "scatter",
      name: "Mel power",
      data: cells,
      turboThreshold: 0,
      marker: { symbol: "cell", radius: 4, lineWidth: 0 },
    },
  ],
});

// Frame around the grid and a colorbar labeled in dB (the core bundle has no colorAxis)
const barLeft = chart.plotLeft + chart.plotWidth + 40;
const barWidth = 26;
const steps = 120;
const barGroup = chart.renderer.g("colorbar").add();
for (let s = 0; s < steps; s++) {
  chart.renderer
    .rect(barLeft, chart.plotTop + chart.plotHeight * (1 - (s + 1) / steps), barWidth, chart.plotHeight / steps + 0.5)
    .attr({ fill: rampColor(s / (steps - 1)) })
    .add(barGroup);
}
chart.renderer
  .rect(barLeft, chart.plotTop, barWidth, chart.plotHeight)
  .attr({ stroke: t.inkSoft, "stroke-width": 1, fill: "none" })
  .add(barGroup);
chart.renderer
  .rect(chart.plotLeft, chart.plotTop, chart.plotWidth, chart.plotHeight)
  .attr({ stroke: t.inkSoft, "stroke-width": 1, fill: "none", zIndex: 6 })
  .add();
[-DB_RANGE, -DB_RANGE / 2, 0].forEach((db) => {
  const y = chart.plotTop + chart.plotHeight * (-db / DB_RANGE);
  chart.renderer
    .text(`${db} dB`, barLeft + barWidth + 10, y + 5)
    .css({ color: t.inkSoft, fontSize: "14px" })
    .add(barGroup);
});
chart.renderer
  .text("Power (dB)", barLeft - 6, chart.plotTop - 16)
  .css({ color: t.inkSoft, fontSize: "14px" })
  .add(barGroup);
