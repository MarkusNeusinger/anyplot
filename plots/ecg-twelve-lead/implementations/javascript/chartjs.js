// anyplot.ai
// ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const TRACE = t.palette[0]; // #009E73 Imprint brand green — the single signal series

// Theme-adaptive ECG "paper" grid (light red / pink), drawn over the warm
// page background instead of pure white so it stays on the Imprint surface.
const isDark = window.ANYPLOT_THEME === "dark";
const GRID_MINOR = isDark ? "rgba(199,90,90,0.16)" : "rgba(174,48,48,0.13)";
const GRID_MAJOR = isDark ? "rgba(199,90,90,0.34)" : "rgba(174,48,48,0.32)";

// Constants: the standard clinical layout and paper scale hold for any recording
const GRID = [
  ["I", "aVR", "V1", "V4"],
  ["II", "aVL", "V2", "V5"],
  ["III", "aVF", "V3", "V6"],
];
const STRIP_MM = 62.5;  // width of one grid cell on paper: 2.5 s at 25 mm/s
const MM_PER_MV = 10;   // paper gain
const HEART_RATE = 75;  // beats per minute of the recording

// Columns: set these to your recording's column names
const TIME = "Time (s)";  // role: time
const LEAD_I = "Lead I (mV)";  // role: lead_I
const LEAD_II = "Lead II (mV)";  // role: lead_II
const LEAD_III = "Lead III (mV)";  // role: lead_III
const LEAD_AVR = "Lead aVR (mV)";  // role: lead_aVR
const LEAD_AVL = "Lead aVL (mV)";  // role: lead_aVL
const LEAD_AVF = "Lead aVF (mV)";  // role: lead_aVF
const LEAD_V = ["Lead V1 (mV)", "Lead V2 (mV)", "Lead V3 (mV)", "Lead V4 (mV)", "Lead V5 (mV)", "Lead V6 (mV)"];  // role: lead_V
const COLUMN = {
  I: LEAD_I, II: LEAD_II, III: LEAD_III, aVR: LEAD_AVR, aVL: LEAD_AVL, aVF: LEAD_AVF,
  V1: LEAD_V[0], V2: LEAD_V[1], V3: LEAD_V[2], V4: LEAD_V[3], V5: LEAD_V[4], V6: LEAD_V[5],
};

// Data: replace this block with your own recording, one object per sample
// (synthetic normal sinus rhythm, 75 bpm, 10 s at 500 Hz). Leads I and II and the
// six chest leads are sums of Gaussian P-Q-R-S-T deflections (mV); the other
// limb leads follow from I and II at every sample (Einthoven and Goldberger), so
// the limb leads agree. Intervals: PR 0.18 s, QRS 0.09 s, QT 0.36 s, first R at
// 0.345 s, so a window that starts on a beat boundary holds whole complexes.
const synthesize = () => {
  const AMPLITUDES = {
    I:  { p: 0.15, q: -0.04, r: 0.80, s: -0.10, t: 0.26 },
    II: { p: 0.20, q: -0.04, r: 1.14, s: -0.12, t: 0.34 },
    V1: { p: 0.09, q: 0.0, r: 0.28, s: -0.95, t: -0.12 },
    V2: { p: 0.11, q: 0.0, r: 0.45, s: -1.25, t: 0.32 },
    V3: { p: 0.12, q: -0.02, r: 0.80, s: -0.85, t: 0.42 },
    V4: { p: 0.13, q: -0.04, r: 1.35, s: -0.50, t: 0.48 },
    V5: { p: 0.13, q: -0.05, r: 1.25, s: -0.25, t: 0.44 },
    V6: { p: 0.12, q: -0.05, r: 0.95, s: -0.12, t: 0.34 },
  };
  const BEAT = 60 / HEART_RATE; // seconds per cardiac cycle
  const gauss = (ph, mu, sig) => Math.exp(-((ph - mu) * (ph - mu)) / (2 * sig * sig));
  // Centres in seconds after the start of a cycle: P onset 0.12, QRS onset 0.30
  // (PR 0.18), QRS end 0.39, T end 0.66 (QT 0.36). Wide enough to stay smooth
  // at 2 ms sampling.
  const voltage = (cfg, time) => {
    const ph = time % BEAT;
    return (
      cfg.p * gauss(ph, 0.165, 0.020) +
      cfg.q * gauss(ph, 0.323, 0.009) +
      cfg.r * gauss(ph, 0.345, 0.0115) +
      cfg.s * gauss(ph, 0.367, 0.010) +
      cfg.t * gauss(ph, 0.570, 0.038)
    );
  };
  const rows = [];
  for (let i = 0; i <= 5000; i++) {
    const time = i / 500;
    const lead1 = voltage(AMPLITUDES.I, time);
    const lead2 = voltage(AMPLITUDES.II, time);
    const row = {
      [TIME]: time,
      [LEAD_I]: lead1,
      [LEAD_II]: lead2,
      [LEAD_III]: lead2 - lead1,
      [LEAD_AVR]: -(lead1 + lead2) / 2,
      [LEAD_AVL]: lead1 - lead2 / 2,
      [LEAD_AVF]: lead2 - lead1 / 2,
    };
    LEAD_V.forEach((col, k) => { row[col] = voltage(AMPLITUDES[`V${k + 1}`], time); });
    rows.push(row);
  }
  return rows;
};
const data = synthesize();

// Plot: reads only data and the constants above
// Layout geometry (millimetre paper space), derived from the recording's length.
// The recording is split evenly over the grid's columns and drawn at paper width.
const times = data.map((d) => d[TIME]);
const T_MIN = Math.min(...times);
const T_MAX = Math.max(...times);
const CELL_S = (T_MAX - T_MIN) / GRID[0].length;  // seconds per grid cell
const MM_PER_S = STRIP_MM / CELL_S;               // 25 mm/s for a 10 s recording
// Each column starts on a whole number of beats, in the quiet stretch between T and
// P, so no column boundary cuts through a wave.
const BEAT_S = 60 / HEART_RATE;
const COL_STRIDE_S = Math.max(1, Math.floor(CELL_S / BEAT_S)) * BEAT_S;
const LEFT = 10;        // left margin (holds the calibration pulse)
const ROW_Y = [120, 87, 54]; // baselines, top to bottom
const RHYTHM_Y = 20;
const X_MAX = LEFT + (T_MAX - T_MIN) * MM_PER_S + 5;
const Y_MAX = 136.2; // tuned so 1 mm paper squares stay square at 16:9

// One cell of the grid: a CELL_S window of the continuous recording.
const cellTrace = (lead, col, baseline) => {
  const t0 = T_MIN + COL_STRIDE_S * col;
  return data
    .filter((d) => d[TIME] >= t0 - 1e-9 * CELL_S && d[TIME] <= t0 + CELL_S * (1 + 1e-9))
    .map((d) => ({ x: LEFT + col * STRIP_MM + (d[TIME] - t0) * MM_PER_S, y: baseline + d[COLUMN[lead]] * MM_PER_MV }));
};

const datasets = [];
GRID.forEach((row, r) =>
  row.forEach((lead, c) =>
    datasets.push({
      label: `Lead ${lead}`,
      baseline: ROW_Y[r],
      xOrigin: LEFT + c * STRIP_MM,
      t0: T_MIN + COL_STRIDE_S * c,
      data: cellTrace(lead, c, ROW_Y[r]),
    })
  )
);

// Full-length Lead II rhythm strip across the bottom.
datasets.push({
  label: "Lead II (rhythm strip)",
  baseline: RHYTHM_Y,
  xOrigin: LEFT,
  t0: T_MIN,
  data: data.map((d) => ({ x: LEFT + (d[TIME] - T_MIN) * MM_PER_S, y: RHYTHM_Y + d[LEAD_II] * MM_PER_MV })),
});

// 1 mV calibration pulse at the left margin of every row.
const calPulse = (b) => [
  { x: 1, y: b }, { x: 3.5, y: b }, { x: 3.5, y: b + MM_PER_MV },
  { x: 8.5, y: b + MM_PER_MV }, { x: 8.5, y: b }, { x: 9.5, y: b },
];
[...ROW_Y, RHYTHM_Y].forEach((b) => datasets.push({ data: calPulse(b) }));

// Shared trace styling — thin crisp green pen, no markers.
datasets.forEach((d) => {
  d.borderColor = TRACE;
  d.borderWidth = 1.3;
  d.pointRadius = 0;
  d.tension = 0;
  d.fill = false;
  d.borderJoinStyle = "round";
});

// --- ECG paper, lead labels, title (custom plugins) -------------------------
const ecgPaper = {
  id: "ecgPaper",
  beforeDatasetsDraw(chart) {
    const { ctx } = chart;
    const xs = chart.scales.x;
    const ys = chart.scales.y;
    const px = (v) => xs.getPixelForValue(v);
    const py = (v) => ys.getPixelForValue(v);

    const drawLines = (step, width, color) => {
      ctx.save();
      ctx.lineWidth = width;
      ctx.strokeStyle = color;
      ctx.beginPath();
      for (let x = 0; x <= X_MAX + 1e-6; x += step) {
        ctx.moveTo(px(x), py(0));
        ctx.lineTo(px(x), py(Y_MAX));
      }
      for (let y = 0; y <= Y_MAX + 1e-6; y += step) {
        ctx.moveTo(px(0), py(y));
        ctx.lineTo(px(X_MAX), py(y));
      }
      ctx.stroke();
      ctx.restore();
    };
    drawLines(1, 1, GRID_MINOR);
    drawLines(5, 1.6, GRID_MAJOR);
  },
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: a } = chart;
    const xs = chart.scales.x;
    const ys = chart.scales.y;
    const px = (v) => xs.getPixelForValue(v);
    const py = (v) => ys.getPixelForValue(v);

    // Lead labels, anchored top-left of each cell, on the paper and above the P wave.
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "bold 17px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    GRID.forEach((row, r) =>
      row.forEach((lead, c) => ctx.fillText(lead, px(LEFT + c * STRIP_MM + 2), py(ROW_Y[r] + 10.5)))
    );
    // The rhythm strip's label sits above its tall R waves.
    ctx.fillText("II  ·  rhythm strip", px(LEFT + 2), py(RHYTHM_Y + 15));
    ctx.restore();

    // Title in the reserved top band.
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "bold 22px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
    ctx.fillText("ecg-twelve-lead · javascript · chartjs · anyplot.ai", (a.left + a.right) / 2, a.top / 2);
    ctx.restore();

    // Scale footnote in the reserved bottom band.
    ctx.save();
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.font = "18px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
    ctx.fillText(
      `synthetic normal sinus rhythm, ${HEART_RATE} bpm  ·  25 mm/s  ·  10 mm/mV  ·  1 mV calibration pulse`,
      a.right,
      a.bottom + (chart.height - a.bottom) / 2
    );
    ctx.restore();
  },
};

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    layout: { padding: { left: 10, right: 10, top: 58, bottom: 30 } },
    plugins: {
      legend: { display: false },
      title: { display: false },
      tooltip: {
        filter: (item) => item.dataset.baseline !== undefined,
        callbacks: {
          title: (items) => items.length ? items[0].dataset.label : "",
          label: (item) => {
            const ds = item.dataset;
            const time = ds.t0 + (item.parsed.x - ds.xOrigin) / MM_PER_S;
            const mv = (item.parsed.y - ds.baseline) / MM_PER_MV;
            return `t = ${time.toFixed(2)} s, ${mv.toFixed(2)} mV`;
          },
        },
      },
    },
    interaction: { mode: "nearest", axis: "xy", intersect: false },
    scales: {
      x: { type: "linear", min: 0, max: X_MAX, display: false },
      y: { type: "linear", min: 0, max: Y_MAX, display: false },
    },
  },
  plugins: [ecgPaper],
});
