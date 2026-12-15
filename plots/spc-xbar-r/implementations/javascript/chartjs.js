// anyplot.ai
// spc-xbar-r: Statistical Process Control Chart (X-bar/R)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// SPC constants for subgroup size n=5
const A2 = 0.577, D3 = 0, D4 = 2.114;
const d2 = 2.326, d3c = 0.864;

// Columns: set these to your data's column names
const SAMPLE = "Sample number";  // role: sample_id
const MEAN = "Sample mean X̅ (mm)";  // role: sample_mean
const RANGE = "Sample range R (mm)";  // role: sample_range
const CENTER = "Center line X̿ (mm)";  // role: center_line
const UCL = "UCL X̅ (mm)";  // role: ucl
const LCL = "LCL X̅ (mm)";  // role: lcl

// Deterministic LCG RNG (seeded, no Math.random)
let _seed = 42;
function rand() {
  _seed = (_seed * 1664525 + 1013904223) >>> 0;
  return _seed / 4294967295;
}
function randNorm() {
  const u = rand() + 1e-9;
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rand());
}

// Data: 25 subgroups of n=5 shaft diameters (mm); replace with your own records
const N_PER = 5, PROC_MEAN = 50.0, PROC_STD = 0.3;
const data = Array.from({ length: 25 }, (_, i) => {
  const vals = Array.from({ length: N_PER }, () => PROC_MEAN + PROC_STD * randNorm());
  return {
    [SAMPLE]: i + 1,
    [MEAN]: vals.reduce((a, b) => a + b) / N_PER,
    [RANGE]: Math.max(...vals) - Math.min(...vals),
  };
});
// Three injected out-of-control subgroup means to demonstrate detection
data[7][MEAN] = PROC_MEAN + 1.05;
data[15][MEAN] = PROC_MEAN - 1.0;
data[21][MEAN] = PROC_MEAN + 1.1;
// X-bar limits per sample: center X̿ ± A2·R̄ (±3σ)
const grandMean = data.reduce((a, d) => a + d[MEAN], 0) / data.length;
const meanRange = data.reduce((a, d) => a + d[RANGE], 0) / data.length;
data.forEach((d) => {
  d[CENTER] = grandMean;
  d[UCL] = grandMean + A2 * meanRange;
  d[LCL] = grandMean - A2 * meanRange;
});

// Plot: control limits from the data
const N_SAMPLES = data.length;
const sampleMeans = data.map((d) => d[MEAN]);
const sampleRanges = data.map((d) => d[RANGE]);
const xbarBar = data[0][CENTER];
const rBar    = sampleRanges.reduce((a, b) => a + b) / N_SAMPLES;

// X-bar chart limits (±3σ UCL/LCL read from the data, ±2σ warning)
const xucl = data[0][UCL];
const xlcl = data[0][LCL];
const xuwl = xbarBar + (2 / 3) * A2 * rBar;
const xlwl = xbarBar - (2 / 3) * A2 * rBar;

// R chart limits (D4/D3 factors; n=5 → D3=0 so LCL=0)
const rucl = D4 * rBar;
const ruwl = rBar + 2 * (d3c / d2) * rBar;

const labels = data.map((d) => String(d[SAMPLE]));
const fmt    = v => Math.round(v * 10000) / 10000;

const OOC_CLR  = t.palette[4];  // #AE3030 matte red — error semantic
const XBAR_CLR = t.palette[0];  // #009E73 brand green — first series
const RANG_CLR = t.palette[2];  // #4467A3 blue

const xPointBg = sampleMeans.map(v  => (v  > xucl || v  < xlcl) ? OOC_CLR : XBAR_CLR);
const xPointR  = sampleMeans.map(v  => (v  > xucl || v  < xlcl) ? 11 : 7);
const rPointBg = sampleRanges.map(v => v > rucl ? OOC_CLR : RANG_CLR);
const rPointR  = sampleRanges.map(v => v > rucl ? 11 : 7);

const hline = val => Array(N_SAMPLES).fill(fmt(val));

// Shared dataset config for horizontal reference lines
function refLine(label, val, color, dash, order) {
  return {
    label, data: hline(val),
    borderColor: color, borderWidth: dash ? 2 : 2.5,
    borderDash: dash || [], pointRadius: 0, fill: false, tension: 0, order,
  };
}

// --- Mount: flex column with title + two chart panels ---
const container = document.getElementById("container");
container.style.cssText = `
  display:flex; flex-direction:column;
  background-color:${t.pageBg};
  padding:24px 32px 18px;
  box-sizing:border-box;
`;

const titleEl = document.createElement("div");
titleEl.textContent = "spc-xbar-r · javascript · chartjs · anyplot.ai";
titleEl.style.cssText = `
  color:${t.ink}; font-family:sans-serif; font-size:22px; font-weight:600;
  text-align:center; margin-bottom:14px; flex-shrink:0;
`;
container.appendChild(titleEl);

const topDiv = document.createElement("div");
topDiv.style.cssText = "flex:1; position:relative; min-height:0; margin-bottom:10px;";
const topCanvas = document.createElement("canvas");
topDiv.appendChild(topCanvas);
container.appendChild(topDiv);

const botDiv = document.createElement("div");
botDiv.style.cssText = "flex:1; position:relative; min-height:0;";
const botCanvas = document.createElement("canvas");
botDiv.appendChild(botCanvas);
container.appendChild(botDiv);

// Shared legend label filter — hides datasets with labels starting "_"
const legendFilter = item => !item.text.startsWith("_");

// Y-axis ranges with enough headroom for OOC points and limit labels
const X_STEP = 0.5, R_STEP = 0.25;
const xMin  = Math.floor((Math.min(xlcl, ...sampleMeans) - 0.1) / X_STEP) * X_STEP;
const xMax  = Math.ceil((Math.max(xucl, ...sampleMeans) + 0.1) / X_STEP) * X_STEP;
const rMax  = Math.ceil((Math.max(rucl, ...sampleRanges) + 0.05) / R_STEP) * R_STEP;
// Same y-axis width in both panels so the plot areas share left and right edges
const alignY = (scale) => { scale.width = 80; };

// X-bar chart (top panel) — x-axis ticks/title suppressed; shared x-axis lives on bottom panel
new Chart(topCanvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      refLine("±2σ Warning", xuwl, t.palette[3], [4, 4], 5),
      refLine("_xlwl",       xlwl, t.palette[3], [4, 4], 5),
      refLine("UCL / LCL",  xucl, OOC_CLR,      [8, 4], 4),
      refLine("_xlcl",       xlcl, OOC_CLR,      [8, 4], 4),
      refLine("Center (X̅ mean)", xbarBar, t.inkSoft, null, 3),
      {
        label: "X̅ (sample mean)",
        data: sampleMeans.map(fmt),
        borderColor: XBAR_CLR, borderWidth: 2,
        pointBackgroundColor: xPointBg, pointBorderColor: xPointBg,
        pointRadius: xPointR, pointHoverRadius: xPointR,
        fill: false, tension: 0, order: 1,
      },
    ],
  },
  options: {
    responsive: true, maintainAspectRatio: false, animation: false,
    plugins: {
      title: { display: false },
      legend: { labels: { color: t.inkSoft, font: { size: 16 }, boxWidth: 20, padding: 8, filter: legendFilter } },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        ticks:  { display: false },
        grid:   { color: t.grid },
        border: { display: false },
        title:  { display: false },
      },
      y: {
        min: xMin, max: xMax, afterFit: alignY,
        ticks:  { color: t.inkSoft, font: { size: 14 }, stepSize: X_STEP },
        grid:   { color: t.grid },
        border: { display: false },
        title:  { display: true, text: MEAN, color: t.ink, font: { size: 16 } },
      },
    },
  },
});

// R chart (bottom panel)
new Chart(botCanvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      refLine("±2σ Warning", ruwl, t.palette[3], [4, 4], 4),
      refLine("UCL",         rucl, OOC_CLR,      [8, 4], 3),
      refLine("Center (R̅ mean)", rBar, t.inkSoft,    null,   2),
      {
        label: "R (sample range)",
        data: sampleRanges.map(fmt),
        borderColor: RANG_CLR, borderWidth: 2,
        pointBackgroundColor: rPointBg, pointBorderColor: rPointBg,
        pointRadius: rPointR, pointHoverRadius: rPointR,
        fill: false, tension: 0, order: 1,
      },
    ],
  },
  options: {
    responsive: true, maintainAspectRatio: false, animation: false,
    plugins: {
      title: { display: false },
      legend: { labels: { color: t.inkSoft, font: { size: 16 }, boxWidth: 20, padding: 8, filter: legendFilter } },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        ticks:  { color: t.inkSoft, font: { size: 14 } },
        grid:   { color: t.grid },
        border: { display: false },
        title:  { display: true, text: SAMPLE, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: 0, max: rMax, afterFit: alignY,
        ticks:  { color: t.inkSoft, font: { size: 14 }, stepSize: R_STEP, callback: (v) => v.toFixed(2) },
        grid:   { color: t.grid },
        border: { display: false },
        title:  { display: true, text: RANGE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
