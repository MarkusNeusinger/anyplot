// anyplot.ai
// spirometry-flow-volume: Spirometry Flow-Volume Loop
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Theme-adaptive chrome (data colours stay constant; only chrome flips)
const PAGE = t.pageBg;
const ELEV = t.elevatedBg;
const INK = t.ink;
const INK_SOFT = t.inkSoft;
const GRID = t.grid;

// Imprint palette — measured loop = brand green (first series)
const MEASURED = t.palette[0]; // #009E73
const PREDICTED = INK_SOFT; // dashed neutral reference overlay

// Columns: set these to your data's column names
const VOLUME = "Volume (L)"; // role: volume
const FLOW_EXP = "Flow (L/s)"; // role: flow_expiratory
const FLOW_INSP = "Inspiratory flow (L/s)"; // role: flow_inspiratory
const VOLUME_PRED = "Predicted volume (L)"; // role: volume_predicted
const FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"; // role: flow_predicted_expiratory
const FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"; // role: flow_predicted_inspiratory
const FEV1 = "FEV₁ (L)"; // role: extra
const FEV1_PRED = "Predicted FEV₁ (L)"; // role: extra

// Data: replace this block with your own records, one object per row
// A forced-expiration/inspiration flow-volume loop. Volume (L) on x, flow (L/s)
// on y: the expiratory limb rises sharply to Peak Expiratory Flow then declines
// roughly linearly; the inspiratory limb is a symmetric half-ellipse below zero.
const limb = ({ fvc, pef, vPef, pif }, i, n) => {
  const v = (fvc * i) / n;
  // Sharp rise to PEF (sqrt edge), then near-linear effort-independent decline
  const exp = v < vPef ? pef * Math.sqrt(v / vPef) : (pef * (fvc - v)) / (fvc - vPef);
  const half = fvc / 2;
  const insp = -pif * Math.sqrt(Math.max(0, 1 - ((v - half) / half) ** 2));
  return [v, Math.max(0, exp), insp];
};
// Predicted normal reference and a measured patient with mildly reduced flows.
const measured = { fvc: 4.6, pef: 8.6, vPef: 0.6, pif: 5.5, fev1: 3.8 };
const predicted = { fvc: 5.2, pef: 10.2, vPef: 0.5, pif: 6.4, fev1: 4.2 };
const N = 170;
const data = Array.from({ length: N + 1 }, (_, i) => {
  const [v, fe, fi] = limb(measured, i, N);
  const [vp, fpe, fpi] = limb(predicted, i, N);
  return {
    [VOLUME]: v,
    [FLOW_EXP]: fe,
    [FLOW_INSP]: fi,
    [VOLUME_PRED]: vp,
    [FLOW_PRED_EXP]: fpe,
    [FLOW_PRED_INSP]: fpi,
    [FEV1]: measured.fev1,
    [FEV1_PRED]: predicted.fev1,
  };
});

// Plot: reads only data and the constants above
// Closed loop in draw order: expiration out to FVC, inspiration back to zero
const loop = (vol, exp, insp) => [
  ...data.map((d) => ({ x: d[vol], y: d[exp] })),
  ...data.map((d) => ({ x: d[vol], y: d[insp] })).reverse(),
];
const measuredLoop = loop(VOLUME, FLOW_EXP, FLOW_INSP);
const predictedLoop = loop(VOLUME_PRED, FLOW_PRED_EXP, FLOW_PRED_INSP);

// Clinical values read off the loops (FVC = loop width, PEF = highest expiratory point)
const peak = (col) => Math.max(...data.map((d) => d[col]));
const pefIdx = data.findIndex((d) => d[FLOW_EXP] === peak(FLOW_EXP));
const pefPoint = [{ x: data[pefIdx][VOLUME], y: data[pefIdx][FLOW_EXP] }];
const clinical = {
  fvc: [peak(VOLUME), peak(VOLUME_PRED)],
  fev1: [data[0][FEV1], data[0][FEV1_PRED]],
  pef: [peak(FLOW_EXP), peak(FLOW_PRED_EXP)],
};
const xMax = Math.max(peak(VOLUME), peak(VOLUME_PRED)) * 1.08;
const yMax = Math.max(peak(FLOW_EXP), peak(FLOW_PRED_EXP)) * 1.08;
const yMin = -Math.max(...data.map((d) => -d[FLOW_INSP]), ...data.map((d) => -d[FLOW_PRED_INSP])) * 1.2;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Annotation plugin: zero-flow rule, PEF marker label, clinical values ---
const annotate = {
  id: "annotate",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();

    // PEF marker label
    const px = scales.x.getPixelForValue(pefPoint[0].x);
    const py = scales.y.getPixelForValue(pefPoint[0].y);
    ctx.font = '700 16px -apple-system, "Segoe UI", Roboto, sans-serif';
    ctx.fillStyle = INK;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("PEF", px + 14, py - 2);

    // Clinical-values card (top-right corner of the plot area)
    const rows = [
      ["", "Meas.", "Pred."],
      ["FVC (L)", ...clinical.fvc.map((v) => v.toFixed(1))],
      [FEV1, ...clinical.fev1.map((v) => v.toFixed(1))],
      ["PEF (L/s)", ...clinical.pef.map((v) => v.toFixed(1))],
    ];
    const padX = 16;
    const padY = 14;
    const lineH = 26;
    const colW = [110, 64, 64];
    const cardW = padX * 2 + colW[0] + colW[1] + colW[2];
    const cardH = padY * 2 + lineH * rows.length;
    const cardX = chartArea.right - cardW - 18;
    const cardY = chartArea.top + 16;

    ctx.fillStyle = ELEV;
    ctx.strokeStyle = GRID;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(cardX, cardY, cardW, cardH, 10);
    ctx.fill();
    ctx.stroke();

    ctx.textBaseline = "middle";
    rows.forEach((row, r) => {
      const ty = cardY + padY + lineH * r + lineH / 2;
      const header = r === 0;
      row.forEach((cell, c) => {
        ctx.font = header
          ? '700 15px -apple-system, "Segoe UI", Roboto, sans-serif'
          : '500 16px -apple-system, "Segoe UI", Roboto, sans-serif';
        ctx.fillStyle = header || c === 0 ? INK : c === 1 ? MEASURED : INK_SOFT;
        let tx = cardX + padX;
        for (let k = 0; k < c; k++) tx += colW[k];
        ctx.textAlign = c === 0 ? "left" : "right";
        const anchor = c === 0 ? tx : tx + colW[c] - 8;
        ctx.fillText(cell, anchor, ty);
      });
    });

    ctx.restore();
  },
};

// --- Chart -----------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Measured",
        data: measuredLoop,
        showLine: true,
        borderColor: MEASURED,
        backgroundColor: MEASURED,
        borderWidth: 3.5,
        pointRadius: 0,
        tension: 0.15,
        order: 1,
      },
      {
        label: "Predicted normal",
        data: predictedLoop,
        showLine: true,
        borderColor: PREDICTED,
        backgroundColor: PREDICTED,
        borderWidth: 2.5,
        borderDash: [10, 7],
        pointRadius: 0,
        tension: 0.15,
        order: 2,
      },
      {
        label: "PEF",
        data: pefPoint,
        showLine: false,
        backgroundColor: MEASURED,
        borderColor: PAGE,
        borderWidth: 2,
        pointRadius: 7,
        pointHoverRadius: 7,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 6, right: 12, bottom: 6, left: 6 } },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: xMax,
        title: {
          display: true,
          text: VOLUME,
          color: INK,
          font: { size: 17 },
        },
        ticks: { color: INK_SOFT, font: { size: 14 } },
        grid: { color: GRID },
      },
      y: {
        type: "linear",
        min: yMin,
        max: yMax,
        title: {
          display: true,
          text: FLOW_EXP,
          color: INK,
          font: { size: 17 },
        },
        ticks: { color: INK_SOFT, font: { size: 14 } },
        grid: {
          color: (c) => (c.tick.value === 0 ? INK_SOFT : GRID),
          lineWidth: (c) => (c.tick.value === 0 ? 2 : 1),
        },
      },
    },
    plugins: {
      title: {
        display: true,
        text: "spirometry-flow-volume · javascript · chartjs · anyplot.ai",
        color: INK,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 2 },
      },
      subtitle: {
        display: true,
        text: "Forced expiration (above) and inspiration (below) · measured vs predicted normal",
        color: INK_SOFT,
        font: { size: 14 },
        padding: { bottom: 12 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: INK,
          font: { size: 16 },
          padding: 18,
          boxWidth: 28,
          usePointStyle: false,
          filter: (item) => item.text !== "PEF",
        },
      },
      tooltip: { enabled: false },
    },
  },
  plugins: [annotate],
});
