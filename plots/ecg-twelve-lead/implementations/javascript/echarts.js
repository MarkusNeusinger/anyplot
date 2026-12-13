// anyplot.ai
// ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;

// --- Theme-adaptive chrome --------------------------------------------------
// The waveform trace is a single signal type repeated across all 12 leads, so it
// uses the Imprint brand green (palette[0]). The ECG paper grid keeps its
// real-world domain convention: a light red/pink ruling tuned per theme for
// contrast on cream / near-black.
const TRACE = t.palette[0]; // #009E73, Imprint position 1
const MAJOR_GRID = THEME === "light" ? "rgba(199,68,68,0.42)" : "rgba(228,108,108,0.34)";
const MINOR_GRID = THEME === "light" ? "rgba(199,68,68,0.16)" : "rgba(228,108,108,0.12)";

// Constants: ECG paper geometry, true for any recording.
// Standard scale: 25 mm/s horizontal, 10 mm/mV vertical. One big square (5 mm)
// spans 0.20 s and 0.5 mV; small squares (1 mm) subdivide it 5x.
const BIG_SQUARE_SEC = 0.2;
const BIG_SQUARE_MV = 0.5;
const COLUMNS = 4; // the recording is cut into four consecutive columns
const ROW_STEP = 3; // mV between the baselines of two rows
const PAD_BELOW = 1.5; // mV of paper below the lowest baseline
const PAD_ABOVE = 2; // mV of paper above the highest baseline
const CAL_X = [-0.55, -0.4, -0.2, -0.05]; // 1 mV / 0.2 s calibration pulse, in the left margin (s)
const X_MIN = -0.6; // left edge of the paper, leaving room for the pulse (s)

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: time
const LEAD_I = "I"; // role: lead_I
const LEAD_II = "II"; // role: lead_II
const LEAD_III = "III"; // role: lead_III
const LEAD_AVR = "aVR"; // role: lead_aVR
const LEAD_AVL = "aVL"; // role: lead_aVL
const LEAD_AVF = "aVF"; // role: lead_aVF
const LEAD_V = ["V1", "V2", "V3", "V4", "V5", "V6"]; // role: lead_V

// Standard clinical 3x4 arrangement; a full-length Lead II rhythm strip runs
// across the bottom.
const LAYOUT = [
  [LEAD_I, LEAD_AVR, LEAD_V[0], LEAD_V[3]],
  [LEAD_II, LEAD_AVL, LEAD_V[1], LEAD_V[4]],
  [LEAD_III, LEAD_AVF, LEAD_V[2], LEAD_V[5]],
];

// Data: replace this block with your own records, one object per row
// (time in seconds, one voltage column in mV per lead, all leads recorded together)
const data = (() => {
  const RR = 0.8; // 75 bpm, normal sinus rhythm
  const DT = 0.004; // sampling step
  const SECONDS = 10; // four columns of 2.5 s at 25 mm/s

  // Per-lead {P, Q, R, S, T} amplitudes in mV. Q/S are negative. aVR is globally
  // inverted; precordials show R-wave progression (V1 deep rS to V5/V6 tall qR).
  const PROFILES = {
    [LEAD_I]: { p: 0.10, q: -0.05, r: 0.70, s: -0.08, t: 0.20 },
    [LEAD_II]: { p: 0.15, q: -0.05, r: 1.20, s: -0.10, t: 0.30 },
    [LEAD_III]: { p: 0.07, q: -0.04, r: 0.55, s: -0.10, t: 0.15 },
    [LEAD_AVR]: { p: -0.10, q: 0.05, r: -0.55, s: 0.04, t: -0.20 },
    [LEAD_AVL]: { p: 0.05, q: -0.05, r: 0.45, s: -0.10, t: 0.12 },
    [LEAD_AVF]: { p: 0.11, q: -0.04, r: 0.80, s: -0.08, t: 0.22 },
    [LEAD_V[0]]: { p: 0.08, q: 0.0, r: 0.25, s: -0.90, t: -0.10 },
    [LEAD_V[1]]: { p: 0.10, q: 0.0, r: 0.45, s: -1.30, t: 0.35 },
    [LEAD_V[2]]: { p: 0.10, q: -0.03, r: 0.80, s: -0.90, t: 0.45 },
    [LEAD_V[3]]: { p: 0.12, q: -0.05, r: 1.35, s: -0.50, t: 0.50 },
    [LEAD_V[4]]: { p: 0.12, q: -0.06, r: 1.45, s: -0.25, t: 0.45 },
    [LEAD_V[5]]: { p: 0.11, q: -0.06, r: 1.20, s: -0.12, t: 0.35 },
  };

  // One P-QRS-T complex as a sum of Gaussians (tt = seconds into a beat).
  const gauss = (x, c, w) => Math.exp(-((x - c) * (x - c)) / (2 * w * w));
  const beat = (tt, f) =>
    f.p * gauss(tt, 0.17, 0.022) +
    f.q * gauss(tt, 0.33, 0.0085) +
    f.r * gauss(tt, 0.365, 0.011) +
    f.s * gauss(tt, 0.405, 0.012) +
    f.t * gauss(tt, 0.56, 0.045);

  const rows = [];
  const n = Math.round(SECONDS / DT);
  for (let i = 0; i <= n; i++) {
    const time = i * DT;
    const row = { [TIME]: time };
    for (const [lead, f] of Object.entries(PROFILES)) row[lead] = beat(time % RR, f);
    rows.push(row);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const times = data.map((d) => d[TIME]);
const tMax = Math.max(...times);
const colSec = tMax / COLUMNS;
const baselines = LAYOUT.map((_, r) => (LAYOUT.length - r) * ROW_STEP); // top row highest, rhythm strip at 0
const yMin = -PAD_BELOW;
const yMax = baselines[0] + PAD_ABOVE;

// One lead over a time window as [time, baseline + voltage] pairs; a missing value is a gap.
const trace = (lead, from, to, baseline) =>
  data
    .filter((d) => d[TIME] >= from - 1e-9 && d[TIME] <= to + 1e-9)
    .map((d) => [d[TIME], d[lead] == null ? null : baseline + d[lead]]);

// 1 mV rectangular calibration pulse drawn in the left margin of a row.
const calPulse = (baseline) => [
  [CAL_X[0], baseline],
  [CAL_X[1], baseline],
  [CAL_X[1], baseline + 1],
  [CAL_X[2], baseline + 1],
  [CAL_X[2], baseline],
  [CAL_X[3], baseline],
];

const lineDefaults = {
  type: "line",
  showSymbol: false,
  smooth: false,
  clip: true,
  silent: true,
  z: 5,
  lineStyle: { color: TRACE, width: 1.8, join: "round" },
};

const series = [];
LAYOUT.forEach((rowLeads, r) => {
  rowLeads.forEach((lead, c) => {
    series.push({ ...lineDefaults, data: trace(lead, c * colSec, (c + 1) * colSec, baselines[r]) });
  });
  series.push({ ...lineDefaults, data: calPulse(baselines[r]) });
});
// Full-length Lead II rhythm strip across the bottom (all four columns wide).
series.push({ ...lineDefaults, data: trace(LEAD_II, 0, tMax, 0) });
series.push({ ...lineDefaults, data: calPulse(0) });

// Grid margins (CSS px) and the pixel mapping that places the lead labels.
const GL = 64, GR = 36, GT = 122, GB = 75;
const gW = W - GL - GR;
const gH = H - GT - GB;
const px = (x) => GL + ((x - X_MIN) / (tMax - X_MIN)) * gW;
const py = (y) => GT + ((yMax - y) / (yMax - yMin)) * gH;

const LABEL_DX = 0.14; // seconds: clears the R peak that sits right after a column boundary
const LABEL_FONT = "bold 17px sans-serif";
const graphic = [];
LAYOUT.forEach((rowLeads, r) => {
  rowLeads.forEach((lead, c) => {
    graphic.push({
      type: "text",
      left: px(c * colSec + LABEL_DX),
      top: py(baselines[r] + 1.45),
      style: { text: lead, fill: t.ink, font: LABEL_FONT },
    });
  });
});
graphic.push({
  type: "text",
  left: px(LABEL_DX),
  top: py(1.35),
  style: { text: LEAD_II, fill: t.ink, font: LABEL_FONT },
});
// Standard paper-scale annotation, bottom-left.
graphic.push({
  type: "text",
  left: GL,
  top: H - 30,
  style: {
    text: "25 mm/s     10 mm/mV     1 mV cal",
    fill: t.inkSoft,
    font: "15px sans-serif",
  },
});

// ECG paper ruling: bold lines every big square, light lines every small square.
const ecgAxis = (min, max, interval) => ({
  type: "value",
  min,
  max,
  interval,
  axisLabel: { show: false },
  axisLine: { show: false },
  axisTick: { show: false },
  splitLine: { show: true, lineStyle: { color: MAJOR_GRID, width: 1 } },
  minorTick: { show: false, splitNumber: 5 },
  minorSplitLine: { show: true, lineStyle: { color: MINOR_GRID, width: 0.6 } },
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: t.pageBg,
  title: {
    text: "ecg-twelve-lead · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
  },
  grid: { left: GL, right: GR, top: GT, bottom: GB, containLabel: false },
  xAxis: ecgAxis(X_MIN, tMax, BIG_SQUARE_SEC),
  yAxis: ecgAxis(yMin, yMax, BIG_SQUARE_MV),
  graphic,
  series,
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
