// anyplot.ai
// spectrogram-basic: Spectrogram Time-Frequency Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-09
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SIGNAL = "Signal"; // role: signal
const SAMPLE_RATE = "Sample rate (Hz)"; // role: sample_rate

// Data: replace this block with your own records, one row per sample.
// A linear chirp (swept-sine calibration tone, 150 Hz -> 1600 Hz over 2 s at
// 4 kHz) with a little deterministic hash noise.
const data = Array.from({ length: 8000 }, (_, n) => {
  const time = n / 4000;
  const phase = 2 * Math.PI * (150 * time + (725 * time * time) / 2);
  const hash = Math.sin(n * 12.9898 + 78.233) * 43758.5453;
  return { [SIGNAL]: Math.sin(phase) + 0.02 * ((hash - Math.floor(hash)) * 2 - 1), [SAMPLE_RATE]: 4000 };
});

// Plot: reads only data and the constants above
const signal = data.map((d) => d[SIGNAL]);
const sampleRate = data[0][SAMPLE_RATE];

// Short-time Fourier transform: Hann window, direct DFT per frame.
const WINDOW_LEN = 256;
const HOP = 64;
const nCols = Math.floor((signal.length - WINDOW_LEN) / HOP) + 1;
const nRows = WINDOW_LEN / 2; // bins 0 .. just below Nyquist
const binHz = sampleRate / WINDOW_LEN;
const hann = Array.from({ length: WINDOW_LEN }, (_, n) => 0.5 - 0.5 * Math.cos((2 * Math.PI * n) / (WINDOW_LEN - 1)));

const magnitude = [];
let peak = 0;
for (let col = 0; col < nCols; col++) {
  for (let row = 0; row < nRows; row++) {
    let re = 0;
    let im = 0;
    for (let n = 0; n < WINDOW_LEN; n++) {
      const s = signal[col * HOP + n] * hann[n];
      const angle = (-2 * Math.PI * row * n) / WINDOW_LEN;
      re += s * Math.cos(angle);
      im += s * Math.sin(angle);
    }
    const m = Math.hypot(re, im);
    magnitude.push({ col, row, m });
    peak = Math.max(peak, m);
  }
}

// Power relative to the peak in dB, clamped to a 60 dB range.
const DB_FLOOR = -60;
const toFrac = (db) => (db - DB_FLOOR) / -DB_FLOOR;

// Imprint sequential field ramp (stops from the theme tokens), interpolated per cell.
const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
function rampColor(f) {
  const stops = t.seqFields;
  let k = 1;
  while (k < stops.length - 1 && stops[k][0] < f) k++;
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const w = Math.min(Math.max((f - p0) / (p1 - p0), 0), 1);
  const a = hexRgb(c0);
  const b = hexRgb(c1);
  return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * w)).join(",")})`;
}

const cells = magnitude.map(({ col, row, m }) => {
  const db = Math.max(20 * Math.log10(m / peak + 1e-12), DB_FLOOR);
  const time = (col * HOP + WINDOW_LEN / 2) / sampleRate;
  return { x: time, y: row * binHz, color: rampColor(toFrac(db)), db };
});

const MARGIN = [95, 190, 85, 105]; // top, right, bottom, left
const plotW = window.ANYPLOT_SIZE.width - MARGIN[1] - MARGIN[3];
const plotH = window.ANYPLOT_SIZE.height - MARGIN[0] - MARGIN[2];
const halfStep = HOP / sampleRate / 2;

// Marker symbol: a rectangle the size of one time-frequency cell, centred on its point.
Highcharts.SVGRenderer.prototype.symbols.cell = (x, y, w, h) => {
  const cw = plotW / nCols + 1;
  const ch = plotH / nRows + 1;
  const left = x + w / 2 - cw / 2;
  const top = y + h / 2 - ch / 2;
  return ["M", left, top, "L", left + cw, top, "L", left + cw, top + ch, "L", left, top + ch, "Z"];
};

const TITLE_TEXT = "Swept-Sine Test Tone · spectrogram-basic · javascript · highcharts · anyplot.ai";
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

const axisStyle = {
  lineColor: t.inkSoft,
  tickColor: t.inkSoft,
  gridLineWidth: 0,
  labels: { style: { color: t.inkSoft, fontSize: "14px" } },
};

// Colorbar: one gradient rect plus dB labels, drawn beside the plot.
function drawColorbar() {
  const r = this.renderer;
  const left = this.plotLeft + this.plotWidth + 50;
  const top = this.plotTop;
  const h = this.plotHeight;
  const stops = Array.from({ length: 11 }, (_, i) => [i / 10, rampColor(1 - i / 10)]);
  r.rect(left, top, 26, h).attr({ fill: { linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 }, stops }, stroke: t.inkSoft, "stroke-width": 1, zIndex: 3 }).add();
  [0, -20, -40, -60].forEach((db) => {
    r.text(`${db} dB`, left + 36, top + (1 - toFrac(db)) * h + 5)
      .css({ color: t.inkSoft, fontSize: "14px" })
      .attr({ zIndex: 3 })
      .add();
  });
  r.text("Power (dB)", left, top - 14).css({ color: t.inkSoft, fontSize: "16px" }).attr({ zIndex: 3 }).add();
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" }, margin: MARGIN, events: { render: drawColorbar } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE_TEXT, style: { color: t.ink, fontSize: TITLE_FS + "px", fontWeight: "600" } },
  subtitle: { text: "Linear chirp 150 Hz → 1600 Hz over 2 s, sampled at 4,000 Hz", style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    ...axisStyle,
    min: cells[0].x - halfStep,
    max: cells[cells.length - 1].x + halfStep,
    startOnTick: false,
    endOnTick: false,
    title: { text: "Time (s)", style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    ...axisStyle,
    min: -binHz / 2,
    max: (nRows - 0.5) * binHz,
    startOnTick: false,
    endOnTick: false,
    lineWidth: 1,
    title: { text: "Frequency (Hz)", style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    formatter() {
      return `<b>${this.x.toFixed(2)} s · ${Math.round(this.y)} Hz</b><br/>${this.point.db.toFixed(1)} dB`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    {
      type: "scatter",
      name: "Power",
      data: cells,
      turboThreshold: 0,
      cropThreshold: Infinity,
      stickyTracking: false,
      marker: {
        symbol: "cell",
        lineWidth: 0,
        states: { hover: { enabled: false } },
      },
    },
  ],
});
