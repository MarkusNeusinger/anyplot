// anyplot.ai
// spectrogram-mel: Mel-Spectrogram for Audio Analysis
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: 75/100 | Updated: 2026-12-15
const t = window.ANYPLOT_TOKENS;

// Constants
const DURATION = 5.0;
const DB_MIN = -80;
const DB_MAX = 0;
const LOW_HZ = 20;

// Columns: set these to your data's column names
const POWER = "Power (dB)"; // role: audio_signal
const SAMPLE_RATE = "Sample rate (Hz)"; // role: sample_rate
const N_MELS = "Mel bands"; // role: n_mels
const FRAME = "Frame"; // role: extra
const BAND = "Mel band"; // role: extra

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
  const rand = makeLcg(42);
  for (let f = 0; f < nFrames; f++) {
    const tNorm = f / nFrames;
    const isVoiced = Math.sin(tNorm * Math.PI * 7) > 0.1;
    const formant1 = 15 + 5 * Math.sin(tNorm * 2 * Math.PI * 1.5);
    const formant2 = 32 + 4 * Math.sin(tNorm * 2 * Math.PI * 2.3);
    for (let m = 0; m < nMels; m++) {
      let db = -68 + rand() * 10;
      if (isVoiced) {
        for (let h = 1; h <= 7; h++) {
          const hBand = 7 * h;
          if (hBand < nMels) db += (22 - h * 2.5) * Math.exp(-((m - hBand) ** 2) / 8);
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
        [SAMPLE_RATE]: 22050,
        [N_MELS]: nMels,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const nMels = data.reduce((m, d) => Math.max(m, d[N_MELS]), 0);
const nFrames = data.reduce((m, d) => Math.max(m, d[FRAME] + 1), 0);
const nyquist = data[0][SAMPLE_RATE] / 2;
const specData = new Float32Array(nMels * nFrames);
for (const d of data) specData[d[BAND] * nFrames + d[FRAME]] = d[POWER];

// Mel scale: filter banks span LOW_HZ to Nyquist
const MEL_MIN_VAL = 2595 * Math.log10(1 + LOW_HZ / 700);
const MEL_MAX_VAL = 2595 * Math.log10(1 + nyquist / 700);
const melToHz = (mel) => 700 * (Math.pow(10, mel / 2595) - 1);

// Imprint sequential ramp for fields: the color at v (0..1) along [position, hex] stops
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
const dbToColor = (db) => rampAt(t.seqFields, (db - DB_MIN) / (DB_MAX - DB_MIN));

// --- Custom plugin: spectrogram raster + colorbar -------------------------
const spectrogramPlugin = {
  id: 'spectrogram',
  afterDraw(chart) {
    const ctx = chart.ctx;
    const { left, top, right, bottom } = chart.chartArea;
    const W = Math.floor(right - left);
    const H = Math.floor(bottom - top);

    // Render spectrogram pixels to an offscreen canvas
    const off = document.createElement('canvas');
    off.width = W;
    off.height = H;
    const offCtx = off.getContext('2d');
    const imgData = offCtx.createImageData(W, H);
    const px = imgData.data;

    for (let py = 0; py < H; py++) {
      const mFrac = (1 - py / (H - 1)) * (nMels - 1);
      const m0 = Math.floor(mFrac);
      const m1 = Math.min(m0 + 1, nMels - 1);
      const dm = mFrac - m0;

      for (let pxX = 0; pxX < W; pxX++) {
        const fFrac = (pxX / (W - 1)) * (nFrames - 1);
        const f0 = Math.floor(fFrac);
        const f1 = Math.min(f0 + 1, nFrames - 1);
        const df = fFrac - f0;

        // Bilinear interpolation for smooth rendering
        const db =
          specData[m0 * nFrames + f0] * (1 - dm) * (1 - df) +
          specData[m0 * nFrames + f1] * (1 - dm) * df +
          specData[m1 * nFrames + f0] * dm * (1 - df) +
          specData[m1 * nFrames + f1] * dm * df;

        const [r, g, b] = dbToColor(db);
        const i = (py * W + pxX) * 4;
        px[i] = r; px[i + 1] = g; px[i + 2] = b; px[i + 3] = 255;
      }
    }
    offCtx.putImageData(imgData, 0, 0);

    // Blit spectrogram into chart area with clip guard
    ctx.save();
    ctx.beginPath();
    ctx.rect(left, top, W, H);
    ctx.clip();
    ctx.drawImage(off, left, top);
    ctx.restore();

    // Redraw chart border over spectrogram — thicker for visual weight
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 2;
    ctx.strokeRect(left, top, W, H);

    // --- Colorbar ---------------------------------------------------------
    const cbX = right + 20;
    const cbW = 24;
    const cbH = H;
    const fs = Math.max(11, Math.round(H / 36));

    // Elevated background separating the colorbar column from the plot
    ctx.fillStyle = t.elevatedBg;
    ctx.fillRect(right + 8, top - 6, 138, cbH + 12);

    const grad = ctx.createLinearGradient(0, top, 0, top + cbH);
    for (const [pos, hex] of t.seqFields) grad.addColorStop(1 - pos, hex);
    ctx.fillStyle = grad;
    ctx.fillRect(cbX, top, cbW, cbH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(cbX, top, cbW, cbH);

    // Colorbar tick marks and dB labels
    ctx.fillStyle = t.inkSoft;
    ctx.font = `${fs}px sans-serif`;
    ctx.textAlign = 'left';
    const dbLabels = [0, -20, -40, -60, -80];
    for (const db of dbLabels) {
      const yPos = top + ((DB_MAX - db) / (DB_MAX - DB_MIN)) * cbH;
      ctx.beginPath();
      ctx.moveTo(cbX + cbW, yPos);
      ctx.lineTo(cbX + cbW + 5, yPos);
      ctx.strokeStyle = t.inkSoft;
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillText(`${db}`, cbX + cbW + 7, yPos + fs * 0.35);
    }

    // Rotated "Power (dB)" label
    ctx.fillStyle = t.ink;
    ctx.font = `bold ${fs}px sans-serif`;
    ctx.save();
    ctx.translate(cbX + cbW + fs * 3.4, top + cbH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = 'center';
    ctx.fillText(POWER, 0, 0);
    ctx.restore();
  },
};

// --- Title ----------------------------------------------------------------
const titleText = 'spectrogram-mel · javascript · chartjs · anyplot.ai';
const titleSize = 26;

// --- Mount ----------------------------------------------------------------
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// --- Chart ----------------------------------------------------------------
new Chart(canvas, {
  type: 'scatter',
  data: { datasets: [{ data: [] }] },
  plugins: [spectrogramPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { right: 145, top: 10, bottom: 10, left: 10 },
    },
    plugins: {
      title: {
        display: true,
        text: titleText,
        color: t.ink,
        font: { size: titleSize, weight: '500' },
        padding: { bottom: 14 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: 'linear',
        min: 0,
        max: DURATION,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => v.toFixed(1) + 's',
          maxTicksLimit: 7,
        },
        grid: { display: false },
        title: {
          display: true,
          text: 'Time (s)',
          color: t.ink,
          font: { size: 16 },
        },
        border: { color: t.inkSoft },
      },
      y: {
        type: 'linear',
        min: 0,
        max: nMels - 1,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxTicksLimit: 7,
          callback: (v) => {
            const mel = MEL_MIN_VAL + (v / (nMels - 1)) * (MEL_MAX_VAL - MEL_MIN_VAL);
            const hz = Math.round(melToHz(mel));
            return hz >= 1000 ? (Math.round(hz / 100) / 10) + 'k' : `${hz}`;
          },
        },
        grid: { display: false },
        title: {
          display: true,
          text: 'Frequency (Hz, mel scale)',
          color: t.ink,
          font: { size: 16 },
        },
        border: { color: t.inkSoft },
      },
    },
  },
});
