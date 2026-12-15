// anyplot.ai
// calibration-beer-lambert: Beer-Lambert Calibration Curve
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

const t = window.ANYPLOT_TOKENS;

// Constants
const T_CRIT = 2.571;  // t_{0.975, df=5} for the 95% prediction interval of 7 standards

// Columns: set these to your data's column names
const CONC = "Concentration (mg/L)";  // role: concentration
const ABS = "Absorbance";  // role: absorbance

// Data: replace this block with your own standards, one object per row
const data = [
  { [CONC]: 0, [ABS]: 0.003 },
  { [CONC]: 2, [ABS]: 0.103 },
  { [CONC]: 4, [ABS]: 0.196 },
  { [CONC]: 6, [ABS]: 0.301 },
  { [CONC]: 8, [ABS]: 0.397 },
  { [CONC]: 10, [ABS]: 0.499 },
  { [CONC]: 12, [ABS]: 0.601 },
];

// Plot: reads only data and the constants above
const concentrations = data.map((d) => d[CONC]);
const absorbances = data.map((d) => d[ABS]);

const n     = concentrations.length;
const sumX  = concentrations.reduce((a, b) => a + b, 0);
const sumY  = absorbances.reduce((a, b) => a + b, 0);
const xMean = sumX / n;
const yMean = sumY / n;
const sumXY = concentrations.reduce((acc, x, i) => acc + x * absorbances[i], 0);
const sumX2 = concentrations.reduce((acc, x) => acc + x * x, 0);
const ssXX  = sumX2 - n * xMean * xMean;

const slope     = (sumXY - n * xMean * yMean) / ssXX;
const intercept = yMean - slope * xMean;
const ssRes     = absorbances.reduce((acc, y, i) => acc + (y - (slope * concentrations[i] + intercept)) ** 2, 0);
const ssTot     = absorbances.reduce((acc, y) => acc + (y - yMean) ** 2, 0);
const r2        = 1 - ssRes / ssTot;
const se        = Math.sqrt(ssRes / (n - 2));

// Axis ranges and round tick values from the data
const xDataMax = Math.max(...concentrations);
const yDataMax = Math.max(...absorbances);
const xMin = -0.04 * xDataMax;
const xMax = 1.08 * xDataMax;
const yMin = -0.033 * yDataMax;
const yMax = 1.13 * yDataMax;
const niceStep = (span) => {
  const raw = span / 6;
  const mag = 10 ** Math.floor(Math.log10(raw));
  return mag * ([1, 2, 5, 10].find((m) => m >= (raw / mag) * 0.95));
};
const ticksFor = (top) => {
  const step = niceStep(top);
  return Array.from({ length: Math.floor(top / step + 0.01) + 1 }, (_, i) => Number((i * step).toPrecision(10)));
};

// Dense grid for smooth regression + PI curves
const gridX    = Array.from({ length: 60 }, (_, i) => xMin + i * (xMax - xMin) / 59);
const gridY    = gridX.map(x => slope * x + intercept);
const piMargin = gridX.map(x =>
  T_CRIT * se * Math.sqrt(1 + 1 / n + (x - xMean) ** 2 / ssXX)
);

// Unknown sample: measured absorbance → determined concentration
const unknownAbs  = 0.350;
const unknownConc = (unknownAbs - intercept) / slope;

// Annotation strings
const intSign = intercept >= 0 ? '+' : '−';
const eqLine  = `A = ${slope.toFixed(4)}c ${intSign} ${Math.abs(intercept).toFixed(4)}`;
const r2Line  = `R² = ${r2.toFixed(5)}`;

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Plugins ----------------------------------------------------------------
const bgPlugin = {
  id: 'bg',
  beforeDraw(chart) {
    const { ctx, width, height } = chart;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, width, height);
    ctx.restore();
  }
};

const annotPlugin = {
  id: 'annot',
  afterDraw(chart) {
    const { ctx, chartArea: { left, top, bottom }, scales } = chart;
    ctx.save();

    // Regression equation (top-left of plot area)
    ctx.fillStyle = t.ink;
    ctx.textAlign = 'left';
    ctx.font = `bold 16px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`;
    ctx.fillText(eqLine, left + 20, top + 34);
    ctx.font = `16px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`;
    ctx.fillText(r2Line, left + 20, top + 56);

    // Axis readouts for the unknown sample
    const xPx = scales.x.getPixelForValue(unknownConc);
    const yPx = scales.y.getPixelForValue(unknownAbs);
    ctx.fillStyle = t.palette[1];
    ctx.font = `bold 15px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`;
    ctx.textAlign = 'left';
    ctx.fillText(`A = ${unknownAbs.toFixed(3)}`, left + 16, yPx - 8);
    ctx.fillText(`c = ${unknownConc.toFixed(1)} mg/L`, xPx + 10, bottom - 28);

    ctx.restore();
  }
};

// --- Chart ------------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "95% Prediction Band",
        data: gridX.map((x, i) => ({ x, y: gridY[i] + piMargin[i] })),
        borderColor: t.palette[0] + "66",
        backgroundColor: t.palette[0] + "33",
        fill: "+1",
        pointRadius: 0,
        tension: 0,
        borderWidth: 1,
        showLine: true,
        order: 6,
      },
      {
        label: "_pi_lower",
        data: gridX.map((x, i) => ({ x, y: gridY[i] - piMargin[i] })),
        borderColor: t.palette[0] + "66",
        backgroundColor: "transparent",
        fill: false,
        pointRadius: 0,
        tension: 0,
        borderWidth: 1,
        showLine: true,
        order: 6,
      },
      {
        label: "Linear Fit",
        data: gridX.map((x, i) => ({ x, y: gridY[i] })),
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        fill: false,
        pointRadius: 0,
        tension: 0,
        borderWidth: 3,
        pointStyle: "line",
        showLine: true,
        order: 4,
      },
      {
        label: "Calibration Standards",
        data: concentrations.map((x, i) => ({ x, y: absorbances[i] })),
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2,
        pointRadius: 10,
        showLine: false,
        order: 2,
      },
      {
        label: "Unknown Sample",
        data: [{ x: unknownConc, y: unknownAbs }],
        backgroundColor: t.palette[1],
        borderColor: t.pageBg,
        borderWidth: 2,
        pointRadius: 13,
        pointStyle: "triangle",
        showLine: false,
        order: 1,
      },
      {
        label: "_h_dash",
        data: [{ x: xMin, y: unknownAbs }, { x: unknownConc, y: unknownAbs }],
        borderColor: t.palette[1],
        borderDash: [8, 5],
        borderWidth: 2,
        pointRadius: 0,
        fill: false,
        showLine: true,
        order: 3,
      },
      {
        label: "_v_dash",
        data: [{ x: unknownConc, y: yMin }, { x: unknownConc, y: unknownAbs }],
        borderColor: t.palette[1],
        borderDash: [8, 5],
        borderWidth: 2,
        pointRadius: 0,
        fill: false,
        showLine: true,
        order: 3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "calibration-beer-lambert · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 20, bottom: 16 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: item => !item.text.startsWith("_"),
          usePointStyle: true,
          padding: 24,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        afterBuildTicks: (s) => { s.ticks = ticksFor(xDataMax).map((value) => ({ value })); },
        title: {
          display: true,
          text: CONC,
          color: t.ink,
          font: { size: 18 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          
        },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        min: yMin,
        max: yMax,
        afterBuildTicks: (s) => { s.ticks = ticksFor(yDataMax).map((value) => ({ value })); },
        title: {
          display: true,
          text: ABS,
          color: t.ink,
          font: { size: 18 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          
        },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
  plugins: [bgPlugin, annotPlugin],
});
