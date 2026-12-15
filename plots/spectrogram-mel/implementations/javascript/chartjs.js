// anyplot.ai
// spectrogram-mel: Mel-Spectrogram for Audio Analysis
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
const t = window.ANYPLOT_TOKENS;

// Constants
const DURATION = 5.0;
const DB_MIN = -80;
const DB_MAX = 0;
const LOW_HZ = 20;
const F0_HZ = 140; // fundamental of the voiced segments

// Columns: set these to your data's column names
const POWER = "Power (dB)"; // role: audio_signal
const SAMPLE_RATE = "Sample rate (Hz)"; // role: sample_rate
const N_MELS = "Mel bands"; // role: n_mels
const FRAME = "Frame"; // role: extra
const BAND = "Mel band"; // role: extra

// Mel scale: the filter bands span LOW_HZ to Nyquist
const hzToMel = (hz) => 2595 * Math.log10(1 + hz / 700);
const melToHz = (mel) => 700 * (Math.pow(10, mel / 2595) - 1);

// Deterministic PRNG (LCG): the browser has no seeded Math.random()
function makeLcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Data: replace this block with your own records, one object per spectrogram cell
const data = (() => {
  const rows = [];
  // Synthetic speech-like audio: voiced harmonics and formants, unvoiced fricatives
  const nMels = 64;
  const nFrames = 250;
  const rate = 22050;
  const melLo = hzToMel(LOW_HZ);
  const melHi = hzToMel(rate / 2);
  // Fractional mel band whose centre sits at a frequency in Hz
  const hzToBand = (hz) => ((hzToMel(hz) - melLo) / (melHi - melLo)) * (nMels - 1);
  const rand = makeLcg(42);
  for (let f = 0; f < nFrames; f++) {
    const tNorm = f / nFrames;
    const isVoiced = Math.sin(tNorm * Math.PI * 7) > 0.1;
    const formant1 = 15 + 5 * Math.sin(tNorm * 2 * Math.PI * 1.5);
    const formant2 = 32 + 4 * Math.sin(tNorm * 2 * Math.PI * 2.3);
    for (let m = 0; m < nMels; m++) {
      let db = -68 + rand() * 10;
      if (isVoiced) {
        // Harmonic h sits at h * F0_HZ, so the lines crowd together toward the top
        for (let h = 1; h * F0_HZ < rate / 2; h++) {
          db += 22 * Math.exp(-h / 9) * Math.exp(-((m - hzToBand(h * F0_HZ)) ** 2) / 1.5);
        }
        db += 20 * Math.exp(-((m - formant1) ** 2) / 18);
        db += 14 * Math.exp(-((m - formant2) ** 2) / 30);
      } else {
        db += 10 * Math.exp(-((m - 52) ** 2) / 45) * (0.4 + rand() * 0.6);
      }
      rows.push({
        [FRAME]: f,
        [BAND]: m,
        [POWER]: Math.max(DB_MIN, Math.min(DB_MAX, db)),
        [SAMPLE_RATE]: rate,
        [N_MELS]: nMels,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Frames and bands are ranked by their values, so any numbering of them works
const rank = (key) => new Map([...new Set(data.map((d) => d[key]))].sort((a, b) => a - b).map((v, i) => [v, i]));
const bandIdx = rank(BAND);
const frameIdx = rank(FRAME);
const nMels = bandIdx.size;
const nFrames = frameIdx.size;
const nyquist = data[0][SAMPLE_RATE] / 2;
const MEL_MIN_VAL = hzToMel(LOW_HZ);
const MEL_MAX_VAL = hzToMel(nyquist);
const power = new Float32Array(nMels * nFrames).fill(NaN);
for (const d of data) power[bandIdx.get(d[BAND]) * nFrames + frameIdx.get(d[FRAME])] = d[POWER];

// Imprint sequential ramp for fields: the color at v (0..1) along [position, hex] stops
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const dbToColor = (db) => rampAt(t.seqFields, (db - DB_MIN) / (DB_MAX - DB_MIN));

// One stacked bar series per mel band: every frame is a bar of height 1, colored by its power,
// so the cells tile the plot area as flat blocks
const frames = Array.from({ length: nFrames }, (_, f) => f);
const datasets = Array.from({ length: nMels }, (_, m) => ({
  label: `Mel band ${m}`,
  data: frames.map(() => 1),
  backgroundColor: frames.map((f) => dbToColor(power[m * nFrames + f])),
  borderWidth: 0,
  barPercentage: 1,
  categoryPercentage: 1,
}));

// Color bar beside the plot (a legend for the dB scale, the data itself is drawn by the datasets)
const colorBarPlugin = {
  id: 'colorBar',
  afterDraw(chart) {
    const ctx = chart.ctx;
    const { right, top, bottom } = chart.chartArea;
    const cbX = right + 24;
    const cbW = 24;
    const cbH = bottom - top;
    const fs = 14;

    const grad = ctx.createLinearGradient(0, top, 0, top + cbH);
    for (const [pos, hex] of t.seqFields) grad.addColorStop(1 - pos, hex);
    ctx.fillStyle = grad;
    ctx.fillRect(cbX, top, cbW, cbH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(cbX, top, cbW, cbH);

    ctx.fillStyle = t.inkSoft;
    ctx.font = `${fs}px sans-serif`;
    ctx.textAlign = 'left';
    for (const db of [0, -20, -40, -60, -80]) {
      const yPos = top + ((DB_MAX - db) / (DB_MAX - DB_MIN)) * cbH;
      ctx.beginPath();
      ctx.moveTo(cbX + cbW, yPos);
      ctx.lineTo(cbX + cbW + 5, yPos);
      ctx.stroke();
      ctx.fillText(`${db}`, cbX + cbW + 9, yPos + fs * 0.35);
    }

    ctx.fillStyle = t.ink;
    ctx.font = `16px sans-serif`;
    ctx.save();
    ctx.translate(cbX + cbW + 62, top + cbH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = 'center';
    ctx.fillText(POWER, 0, 0);
    ctx.restore();
  },
};

// Mount
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

new Chart(canvas, {
  type: 'bar',
  data: { labels: frames, datasets },
  plugins: [colorBarPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 130, top: 10, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: 'spectrogram-mel · javascript · chartjs · anyplot.ai',
        color: t.ink,
        font: { size: 26, weight: '500' },
        padding: { bottom: 14 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        stacked: true,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          autoSkip: false,
          maxRotation: 0,
          callback: (_, f) => (f % 50 === 0 ? ((f * DURATION) / nFrames).toFixed(1) + 's' : ''),
        },
        grid: { display: false },
        title: { display: true, text: 'Time (s)', color: t.ink, font: { size: 16 } },
        border: { color: t.inkSoft },
      },
      y: {
        stacked: true,
        min: 0,
        max: nMels,
        afterBuildTicks: (axis) => {
          // Ticks at fixed frequencies, placed at their mel band
          axis.ticks = [20, 500, 1000, 2000, 4000, 8000].map((hz) => ({
            value: ((hzToMel(hz) - MEL_MIN_VAL) / (MEL_MAX_VAL - MEL_MIN_VAL)) * nMels,
            hz,
          }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => {
            const hz = Math.round(melToHz(MEL_MIN_VAL + (v / nMels) * (MEL_MAX_VAL - MEL_MIN_VAL)));
            return hz >= 1000 ? Math.round(hz / 100) / 10 + 'k' : `${hz}`;
          },
        },
        grid: { display: false },
        title: { display: true, text: 'Frequency (Hz, mel scale)', color: t.ink, font: { size: 16 } },
        border: { color: t.inkSoft },
      },
    },
  },
});
