// anyplot.ai
// ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// --- ECG paper geometry ------------------------------------------------------
// Standard clinical scale: 25 mm/s horizontal, 10 mm/mV vertical. One small grid
// square = 1 mm, one bold square = 5 mm. pxPerMm fixes the physical scale; every
// downstream measurement (strip width, voltage, calibration pulse) derives from it.
const pxPerMm = 5.8;
const pxPerMv = 10 * pxPerMm; // 10 mm/mV
const mmPerSec = 25; // paper speed
const pxPerSec = mmPerSec * pxPerMm; // 145 px/s
const stripSec = 2.5; // seconds shown per lead cell (2.5 s × 4 cols = 10 s)
const calGutterMm = 15; // left margin reserved for the 1 mV calibration pulse

// Continuous pink grid spans the whole plot rectangle, like real ECG paper.
const gridTop = 64;
const gridWmm = calGutterMm + 4 * stripSec * mmPerSec; // 15 + 250 = 265 mm
const gridWpx = gridWmm * pxPerMm;
const gridLeft = Math.round((width - gridWpx) / 2);
const gridHmm = Math.floor((height - gridTop - 26) / pxPerMm);
const gridHpx = gridHmm * pxPerMm;
const gridRight = gridLeft + gridWpx;
const gridBottom = gridTop + gridHpx;

// Vertical split: three rows of leads + one full-width Lead II rhythm strip.
const rhythmH = 150;
const leadH = (gridHpx - rhythmH) / 3;
const colWpx = stripSec * pxPerSec; // 362.5 px per 2.5 s cell
const colX0 = (c) => gridLeft + calGutterMm * pxPerMm + c * colWpx;
const rowBaseline = (r) => gridTop + leadH * (r + 0.5);
const rhythmBaseline = gridTop + 3 * leadH + rhythmH / 2;

// Standard clinical 3×4 placement (columns I/aVR/V1/V4 · II/aVL/V2/V5 · III/aVF/V3/V6).
const layout = [
  ["I", "aVR", "V1", "V4"],
  ["II", "aVL", "V2", "V5"],
  ["III", "aVF", "V3", "V6"],
];

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: time
const LEAD_I = "Lead I (mV)"; // role: lead_I
const LEAD_II = "Lead II (mV)"; // role: lead_II
const LEAD_III = "Lead III (mV)"; // role: lead_III
const LEAD_AVR = "Lead aVR (mV)"; // role: lead_aVR
const LEAD_AVL = "Lead aVL (mV)"; // role: lead_aVL
const LEAD_AVF = "Lead aVF (mV)"; // role: lead_aVF
const LEADS_V = ["Lead V1 (mV)", "Lead V2 (mV)", "Lead V3 (mV)", "Lead V4 (mV)", "Lead V5 (mV)", "Lead V6 (mV)"]; // role: lead_V

// Standard names of the 12 leads, each with its column.
const leadColumn = {
  I: LEAD_I,
  II: LEAD_II,
  III: LEAD_III,
  aVR: LEAD_AVR,
  aVL: LEAD_AVL,
  aVF: LEAD_AVF,
  V1: LEADS_V[0],
  V2: LEADS_V[1],
  V3: LEADS_V[2],
  V4: LEADS_V[3],
  V5: LEADS_V[4],
  V6: LEADS_V[5],
};

// Data: replace this block with your own records, one object per sample, one column per lead (mV)
// Synthetic normal sinus rhythm: each beat is a sum of Gaussian P-Q-R-S-T deflections
// (a compact analogue of the McSharry ECG model). Per-lead coefficients (mV) set the
// signed amplitude of each wave, reproducing the textbook morphology: inverted aVR,
// rS in V1 progressing to a tall R in V5/V6. Amplitudes sit in normal ranges
// (P ~0.1-0.25 mV, QRS ~0.5-1.5 mV, T ~0.1-0.5 mV). 10 s at 1000 Hz, ~75 bpm.
const data = (() => {
  const beatSec = 0.8;
  const waves = [
    // PR 0.17 s (P onset 0.10 -> QRS onset 0.27), QRS 0.10 s, QT 0.36 s, first R at 0.32 s
    { key: "P", mu: 0.15, sig: 0.02 },
    { key: "Q", mu: 0.29, sig: 0.008 },
    { key: "R", mu: 0.32, sig: 0.01 },
    { key: "S", mu: 0.35, sig: 0.011 },
    { key: "T", mu: 0.515, sig: 0.046 },
  ];
  // Leads I and II are free; the other limb leads follow from them at every sample
  // (III = II - I, aVR = -(I + II)/2, aVL = I - II/2, aVF = II - I/2), wave by wave.
  const lead1 = { P: 0.1, Q: -0.06, R: 0.9, S: -0.12, T: 0.22 };
  const lead2 = { P: 0.15, Q: -0.05, R: 1.25, S: -0.15, T: 0.33 };
  const limb = (f) => Object.fromEntries(waves.map((w) => [w.key, f(lead1[w.key], lead2[w.key])]));
  const coef = {
    I: lead1,
    II: lead2,
    III: limb((a, b) => b - a),
    aVR: limb((a, b) => -(a + b) / 2),
    aVL: limb((a, b) => a - b / 2),
    aVF: limb((a, b) => b - a / 2),
    V1: { P: 0.05, Q: 0, R: 0.28, S: -0.95, T: -0.06 },
    V2: { P: 0.06, Q: 0, R: 0.55, S: -1.15, T: 0.3 },
    V3: { P: 0.07, Q: 0, R: 0.85, S: -0.75, T: 0.42 },
    V4: { P: 0.08, Q: -0.03, R: 1.4, S: -0.4, T: 0.45 },
    V5: { P: 0.09, Q: -0.04, R: 1.45, S: -0.22, T: 0.4 },
    V6: { P: 0.1, Q: -0.04, R: 1.15, S: -0.12, T: 0.3 },
  };
  const ecg = (time, lead) => {
    const tau = ((time % beatSec) + beatSec) % beatSec;
    let v = 0;
    for (const w of waves) {
      const a = coef[lead][w.key];
      if (a) v += a * Math.exp(-((tau - w.mu) ** 2) / (2 * w.sig * w.sig));
    }
    return v;
  };
  const rows = [];
  for (let i = 0; i <= 10000; i++) {
    const time = i / 1000;
    const row = { [TIME]: time };
    for (const lead of Object.keys(leadColumn)) row[leadColumn[lead]] = ecg(time, lead);
    rows.push(row);
  }
  return rows;
})();

// Plot: reads only data and the constants above
// d3.scaleLinear carries the physical ECG calibration in measured units: seconds->px
// at 25 mm/s and mV->px at 10 mm/mV. Each cell reuses the same scales, offset by its
// own (x0, yb) origin, so the d3.line accessors read in clinical units, not pixels.
const xScale = d3.scaleLinear().domain([0, 1]).range([0, pxPerSec]);
const vScale = d3.scaleLinear().domain([0, 1]).range([0, pxPerMv]);
const stripRows = data.filter((d) => d[TIME] <= stripSec + 1e-9);
const traceLine = (column, x0, yb) =>
  d3
    .line()
    .defined((d) => d[column] != null)
    .x((d) => x0 + xScale(d[TIME] - data[0][TIME]))
    .y((d) => yb - vScale(d[column]));

// --- SVG mount ---------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

// --- ECG paper grid (Imprint matte-red #AE3030, the palette's red anchor) -----
const major = (l) => l % 5 === 0;
let minorD = "";
let majorD = "";
const nCols = Math.floor(gridWpx / pxPerMm);
const nRows = Math.floor(gridHpx / pxPerMm);
for (let mm = 0; mm <= nCols; mm++) {
  const x = gridLeft + mm * pxPerMm;
  const seg = `M${x},${gridTop}V${gridBottom}`;
  if (major(mm)) majorD += seg;
  else minorD += seg;
}
for (let mm = 0; mm <= nRows; mm++) {
  const y = gridTop + mm * pxPerMm;
  const seg = `M${gridLeft},${y}H${gridRight}`;
  if (major(mm)) majorD += seg;
  else minorD += seg;
}
const minorOpacity = t.theme === "light" ? 0.16 : 0.22;
const majorOpacity = t.theme === "light" ? 0.34 : 0.46;
svg
  .append("path")
  .attr("d", minorD)
  .attr("stroke", "#AE3030")
  .attr("stroke-width", 0.5)
  .attr("stroke-opacity", minorOpacity)
  .attr("fill", "none");
svg
  .append("path")
  .attr("d", majorD)
  .attr("stroke", "#AE3030")
  .attr("stroke-width", 1.1)
  .attr("stroke-opacity", majorOpacity)
  .attr("fill", "none");

// --- Calibration pulse + waveform trace --------------------------------------
// Each row opens with a 1 mV (10 mm) step pulse in the left gutter, the standard
// reference mark. Trace and pulse share the brand-green ink (Imprint position 1).
const BRAND = t.palette[0];
const calAmp = 1.0 * pxPerMv; // 1 mV
const calPulse = (yb) => {
  const x = gridLeft + 8;
  const w = 5 * pxPerMm; // 5 mm flat top
  return `M${x},${yb}H${x + 14}V${yb - calAmp}H${x + 14 + w}V${yb}H${x + 14 + w + 14}`;
};
const drawCal = (yb) =>
  svg
    .append("path")
    .attr("d", calPulse(yb))
    .attr("stroke", BRAND)
    .attr("stroke-width", 2)
    .attr("fill", "none")
    .attr("stroke-linejoin", "round");
const drawTrace = (rows, column, x0, yb) => {
  svg
    .append("path")
    .attr("d", traceLine(column, x0, yb)(rows))
    .attr("stroke", BRAND)
    .attr("stroke-width", 1.9)
    .attr("fill", "none")
    .attr("stroke-linejoin", "round")
    .attr("stroke-linecap", "round");
  // Transparent hover points every 20 ms carry the tooltip (time and voltage).
  svg
    .append("g")
    .selectAll("circle")
    .data(rows.filter((_, i) => i % 20 === 0))
    .join("circle")
    .attr("cx", (d) => x0 + xScale(d[TIME] - data[0][TIME]))
    .attr("cy", (d) => yb - vScale(d[column]))
    .attr("r", 6)
    .attr("fill", "transparent")
    .append("title")
    .text((d) => `${column.replace(" (mV)", "")}: ${d3.format(".2f")(d[column])} mV at ${d3.format(".2f")(d[TIME])} s`);
};

// 12 lead cells
layout.forEach((row, r) => {
  const yb = rowBaseline(r);
  drawCal(yb);
  row.forEach((lead, c) => {
    drawTrace(stripRows, leadColumn[lead], colX0(c), yb);
    svg
      .append("text")
      .attr("x", colX0(c) + 8)
      .attr("y", yb - leadH / 2 + 24)
      .attr("fill", t.ink)
      .style("font-size", "22px")
      .style("font-weight", "700")
      .text(lead);
  });
});

// Full-length Lead II rhythm strip across the bottom (10 s continuous)
drawCal(rhythmBaseline);
drawTrace(data, LEAD_II, colX0(0), rhythmBaseline);
svg
  .append("text")
  .attr("x", colX0(0) + 8)
  .attr("y", rhythmBaseline - rhythmH / 2 + 24)
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "700")
  .text("II");

// --- Title + scale footnote --------------------------------------------------
const title = "Normal Sinus Rhythm · ecg-twelve-lead · javascript · d3 · anyplot.ai";
const titleSize = title.length > 67 ? Math.max(14, Math.round((22 * 67) / title.length)) : 22;
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleSize}px`)
  .style("font-weight", "600")
  .text(title);

svg
  .append("text")
  .attr("x", gridRight)
  .attr("y", height - 8)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text("25 mm/s · 10 mm/mV · 1 mV calibration");
