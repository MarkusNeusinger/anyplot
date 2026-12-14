// anyplot.ai
// ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: landscape

// Standard clinical 12-lead ECG rendered on medical "paper": a 3x4 grid of the
// limb / augmented / precordial leads plus a full-length Lead II rhythm strip.
// The chart's own gridlines ARE the ECG paper (1 mm minor / 5 mm major, the
// classic red ruling); the green trace echoes the patient-monitor convention
// while keeping the Imprint brand green (palette[0]) as the first series.

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE || { width: 1600, height: 900 };
const theme = window.ANYPLOT_THEME === "dark" ? "dark" : "light";

const TRACE = t.palette[0]; // #009E73 — brand green, monitor-style ECG trace
const INK = t.ink;

// ECG paper styling — pale pink printout (light) / warm monitor black (dark),
// red ruling derived from the Imprint matte-red anchor (#AE3030).
const PAPER = theme === "light" ? "#FBEFEC" : "#201A1A";
const GRID_MAJOR = theme === "light" ? "rgba(174,48,48,0.50)" : "rgba(196,72,72,0.42)";
const GRID_MINOR = theme === "light" ? "rgba(174,48,48,0.20)" : "rgba(196,72,72,0.16)";

// Constants: the clinical standard, true for any recording
const MM_PER_SEC = 25; // paper speed, 25 mm/s
const MM_PER_MV = 10; // gain, 10 mm/mV
const COL_SEC = 2.5; // each of the four columns shows 2.5 s
// Standard clinical layout: each grid ROW reads I,aVR,V1,V4 / II,aVL,V2,V5 / III,aVF,V3,V6.
const ROWS = [
  ["I", "aVR", "V1", "V4"],
  ["II", "aVL", "V2", "V5"],
  ["III", "aVF", "V3", "V6"],
];
const RHYTHM_LEAD = "II"; // the full-length strip along the bottom

// Columns: set these to your recording's column names
const TIME = "Time (s)"; // role: time
const LEAD_I = "Lead I (mV)"; // role: lead_I
const LEAD_II = "Lead II (mV)"; // role: lead_II
const LEAD_III = "Lead III (mV)"; // role: lead_III
const LEAD_AVR = "Lead aVR (mV)"; // role: lead_aVR
const LEAD_AVL = "Lead aVL (mV)"; // role: lead_aVL
const LEAD_AVF = "Lead aVF (mV)"; // role: lead_aVF
const LEAD_V = ["Lead V1 (mV)", "Lead V2 (mV)", "Lead V3 (mV)", "Lead V4 (mV)", "Lead V5 (mV)", "Lead V6 (mV)"]; // role: lead_V
// Standard lead name -> column, in recording order
const LEADS = {
  I: LEAD_I, II: LEAD_II, III: LEAD_III, aVR: LEAD_AVR, aVL: LEAD_AVL, aVF: LEAD_AVF,
  V1: LEAD_V[0], V2: LEAD_V[1], V3: LEAD_V[2], V4: LEAD_V[3], V5: LEAD_V[4], V6: LEAD_V[5],
};

// Data: replace this block with your own recording, one object per sample
const data = (() => {
  // Per-lead amplitude/polarity gains for a normal-axis sinus rhythm (aVR inverts;
  // the precordial leads show R-wave progression V1->V4->V6).
  const GAIN = {
    I: 0.9, II: 1.15, III: 0.55,
    aVR: -0.95, aVL: 0.45, aVF: 0.7,
    V1: 0.55, V2: 0.85, V3: 1.05, V4: 1.2, V5: 1.0, V6: 0.8,
  };
  const T0 = 0.84; // beat period ≈ 71 bpm
  const DT = 0.002; // 500 Hz sampling
  const DURATION = 10; // seconds, long enough for the rhythm strip
  const gauss = (tau, a, c, w) => a * Math.exp(-(((tau - c) / w) ** 2));
  // One P-QRS-T complex, tau in seconds relative to the R peak.
  const beat = (tau) =>
    gauss(tau, 0.12, -0.2, 0.028) + // P wave
    gauss(tau, -0.08, -0.038, 0.013) + // Q
    gauss(tau, 1.1, 0.0, 0.013) + // R
    gauss(tau, -0.22, 0.04, 0.016) + // S
    gauss(tau, 0.32, 0.3, 0.07); // T wave
  const signal = (tt) => {
    const k0 = Math.floor(tt / T0) - 1;
    let v = 0;
    for (let k = k0; k <= k0 + 2; k++) v += beat(tt - k * T0);
    return v;
  };
  // Tiny fixed-seed LCG for faint, realistic baseline noise.
  let seed = 123456789;
  const rnd = () => {
    seed = (1103515245 * seed + 12345) % 2147483648;
    return seed / 2147483648;
  };
  // Leads are recorded simultaneously: every lead shares the beat timing.
  const rows = [];
  for (let i = 0; i * DT <= DURATION + 1e-9; i++) {
    const tt = i * DT;
    const row = { [TIME]: Math.round(tt * 1000) / 1000 };
    for (const [lead, column] of Object.entries(LEADS)) row[column] = GAIN[lead] * signal(tt) + (rnd() - 0.5) * 0.012;
    rows.push(row);
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Geometry in millimetres. Grid squares stay truly square by matching the data
// unit ratio to the plot-area pixel ratio (Highcharts stretches each axis alone).
const MARGIN = { top: 96, bottom: 26, left: 26, right: 26 };
const COL_W = COL_SEC * MM_PER_SEC; // one column's width
const LEFT_MARGIN = 12; // room for the 1 mV calibration pulse
const W_MM = LEFT_MARGIN + 4 * COL_W;
const plotW = size.width - MARGIN.left - MARGIN.right;
const plotH = size.height - MARGIN.top - MARGIN.bottom;
const H_MM = (W_MM * plotH) / plotW; // height that keeps 1 mm square
const BAND_H = H_MM / (ROWS.length + 1); // lead rows + 1 rhythm strip

const colX = (j) => LEFT_MARGIN + j * COL_W;
const baseY = (r) => H_MM - (r + 0.5) * BAND_H; // row 0 at top

// A lead trace: time -> (x mm, y mm), limited to the first `seconds` of the recording.
const trace = (lead, seconds, xOff, base) =>
  data
    .filter((d) => d[TIME] <= seconds + 1e-9)
    .map((d) => [xOff + d[TIME] * MM_PER_SEC, base + d[LEADS[lead]] * MM_PER_MV]);

const traceOpts = {
  type: "line",
  color: TRACE,
  lineWidth: 1.5,
  marker: { enabled: false },
  states: { hover: { lineWidthPlus: 0 }, inactive: { opacity: 1 } },
  enableMouseTracking: true,
  animation: false,
  cropThreshold: Infinity,
};

const series = [];

// 12 small leads (first series = Lead I, brand green).
ROWS.forEach((names, r) =>
  names.forEach((lead, j) => {
    series.push({ ...traceOpts, name: lead, data: trace(lead, COL_SEC, colX(j), baseY(r)) });
  }),
);

// Full-length rhythm strip across the bottom band.
series.push({
  ...traceOpts,
  name: `${RHYTHM_LEAD} (rhythm strip)`,
  data: trace(RHYTHM_LEAD, Infinity, LEFT_MARGIN, baseY(ROWS.length)),
});

// 1 mV calibration pulses (10 mm tall, ~0.2 s wide) at the left of every band.
const calData = [];
for (let r = 0; r <= ROWS.length; r++) {
  const b = baseY(r);
  calData.push([2, b], [3, b], [3, b + MM_PER_MV], [7, b + MM_PER_MV], [7, b], [9, b], [null, null]);
}
series.push({
  type: "line",
  name: "1 mV calibration",
  data: calData,
  color: INK,
  lineWidth: 1.5,
  marker: { enabled: false },
  enableMouseTracking: false,
  animation: false,
  showInLegend: false,
});

// Lead labels (top-left of each cell) via an invisible scatter + dataLabels.
const labelPts = [];
ROWS.forEach((names, r) =>
  names.forEach((lead, j) => labelPts.push({ x: colX(j) + 1.5, y: baseY(r) + BAND_H * 0.34, name: lead })),
);
labelPts.push({ x: LEFT_MARGIN + 1.5, y: baseY(ROWS.length) + BAND_H * 0.34, name: RHYTHM_LEAD });

series.push({
  type: "scatter",
  name: "labels",
  data: labelPts,
  enableMouseTracking: false,
  showInLegend: false,
  animation: false,
  marker: { enabled: false },
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    align: "left",
    verticalAlign: "middle",
    style: { color: INK, fontSize: "16px", fontWeight: "700", textOutline: "none" },
  },
});

const axisCommon = {
  min: 0,
  startOnTick: false,
  endOnTick: false,
  minPadding: 0,
  maxPadding: 0,
  lineWidth: 0,
  tickWidth: 0,
  tickLength: 0,
  minorTickLength: 0,
  tickInterval: 5, // 5 mm bold ruling
  minorTickInterval: 1, // 1 mm fine ruling
  gridLineWidth: 1.2,
  gridLineColor: GRID_MAJOR,
  minorGridLineWidth: 0.6,
  minorGridLineColor: GRID_MINOR,
  labels: { enabled: false },
  title: { text: null },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    plotBackgroundColor: PAPER,
    plotBorderWidth: 1,
    plotBorderColor: GRID_MAJOR,
    marginTop: MARGIN.top,
    marginBottom: MARGIN.bottom,
    marginLeft: MARGIN.left,
    marginRight: MARGIN.right,
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "ecg-twelve-lead · javascript · highcharts · anyplot.ai",
    style: { color: INK, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Normal sinus rhythm · ${MM_PER_SEC} mm/s · ${MM_PER_MV} mm/mV · 1 mV calibration`,
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  xAxis: { ...axisCommon, max: W_MM },
  yAxis: { ...axisCommon, max: H_MM },
  plotOptions: { series: { animation: false } },
  series,
});

window.__anyplotReady = true;
