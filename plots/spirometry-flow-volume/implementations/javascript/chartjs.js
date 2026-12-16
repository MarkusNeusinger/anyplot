// anyplot.ai
// spirometry-flow-volume: Spirometry Flow-Volume Loop
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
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

// Columns: one name per spec role, used everywhere below
const VOLUME = "volume"; // role: volume
const FLOW_EXP = "flow_expiratory"; // role: flow_expiratory
const FLOW_INSP = "flow_inspiratory"; // role: flow_inspiratory
const VOLUME_PRED = "volume_predicted"; // role: volume_predicted
const FLOW_PRED_EXP = "flow_predicted_expiratory"; // role: flow_predicted_expiratory
const FLOW_PRED_INSP = "flow_predicted_inspiratory"; // role: flow_predicted_inspiratory

// Data
// A forced-expiration/inspiration flow-volume test. Volume (L) on x, flow (L/s)
// on y: the expiratory limb rises sharply to Peak Expiratory Flow then declines
// roughly linearly; the inspiratory limb is a symmetric half-ellipse below zero.
const makeLimbs = ({ fvc, pef, vPef, pif }, n = 170) =>
  Array.from({ length: n + 1 }, (_, i) => {
    const v = (fvc * i) / n;
    const half = fvc / 2;
    // Sharp rise to PEF (sqrt edge), then near-linear effort-independent decline
    const exp =
      v < vPef ? pef * Math.sqrt(v / vPef) : (pef * (fvc - v)) / (fvc - vPef);
    return {
      v,
      exp: Math.max(0, exp),
      insp: -pif * Math.sqrt(Math.max(0, 1 - ((v - half) / half) ** 2)),
    };
  });

// Predicted normal reference and a measured patient with mildly reduced flows.
const predictedSpec = { fvc: 5.2, pef: 10.2, vPef: 0.5, pif: 6.4 };
const measuredSpec = { fvc: 4.6, pef: 8.6, vPef: 0.6, pif: 5.5 };

const measuredLimbs = makeLimbs(measuredSpec);
const predictedLimbs = makeLimbs(predictedSpec);
const data = measuredLimbs.map((m, i) => ({
  [VOLUME]: m.v,
  [FLOW_EXP]: m.exp,
  [FLOW_INSP]: m.insp,
  [VOLUME_PRED]: predictedLimbs[i].v,
  [FLOW_PRED_EXP]: predictedLimbs[i].exp,
  [FLOW_PRED_INSP]: predictedLimbs[i].insp,
}));

// Plot: closed loops in draw order (expiratory out, inspiratory back)
const loop = (volCol, expCol, inspCol) =>
  data
    .map((d) => ({ x: d[volCol], y: d[expCol] }))
    .concat(data.map((d) => ({ x: d[volCol], y: d[inspCol] })).reverse());
const measuredLoop = loop(VOLUME, FLOW_EXP, FLOW_INSP);
const predictedLoop = loop(VOLUME_PRED, FLOW_PRED_EXP, FLOW_PRED_INSP);

// Clinical values read off the columns; FEV1 needs timed flow, which the
// volume-flow table does not carry, so it is a measured constant.
const summarize = (volCol, expCol, fev1) => {
  const peak = data.reduce((a, d) => (d[expCol] > a[expCol] ? d : a));
  return {
    fvc: Math.max(...data.map((d) => d[volCol])),
    pef: peak[expCol],
    vPef: peak[volCol],
    fev1,
  };
};
const measured = summarize(VOLUME, FLOW_EXP, 3.8);
const predicted = summarize(VOLUME_PRED, FLOW_PRED_EXP, 4.2);
const pefPoint = [{ x: measured.vPef, y: measured.pef }];

// --- Mount -----------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Annotation plugin: zero-flow rule, PEF marker label, clinical values ---
const annotate = {
  id: "annotate",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();

    // PEF marker label
    const px = scales.x.getPixelForValue(measured.vPef);
    const py = scales.y.getPixelForValue(measured.pef);
    ctx.font = '700 16px -apple-system, "Segoe UI", Roboto, sans-serif';
    ctx.fillStyle = INK;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("PEF", px + 14, py - 2);

    // Clinical-values card (top-right corner of the plot area)
    const rows = [
      ["", "Meas.", "Pred."],
      ["FVC (L)", measured.fvc.toFixed(1), predicted.fvc.toFixed(1)],
      ["FEV₁ (L)", measured.fev1.toFixed(1), predicted.fev1.toFixed(1)],
      ["PEF (L/s)", measured.pef.toFixed(1), predicted.pef.toFixed(1)],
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

// Legend key: a short line sample that repeats the dataset's own dash pattern
const legendSample = (color, width, dash) => {
  const key = document.createElement("canvas");
  key.width = 44; // 32 px line + clear gap before the label
  key.height = 8;
  const kctx = key.getContext("2d");
  kctx.strokeStyle = color;
  kctx.lineWidth = width;
  kctx.setLineDash(dash);
  kctx.beginPath();
  kctx.moveTo(0, 4);
  kctx.lineTo(32, 4);
  kctx.stroke();
  return key;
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
        pointStyle: "line",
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
        pointStyle: "line",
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
        max: 5.6,
        title: {
          display: true,
          text: "Volume (L)",
          color: INK,
          font: { size: 17 },
        },
        ticks: { color: INK_SOFT, font: { size: 14 } },
        grid: { color: GRID },
      },
      y: {
        type: "linear",
        min: -7.5,
        max: 11,
        title: {
          display: true,
          text: "Flow (L/s)",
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
          usePointStyle: true,
          filter: (item) => item.text !== "PEF",
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels
              .generateLabels(chart)
              .map((item) => {
                const ds = chart.data.datasets[item.datasetIndex];
                return ds.showLine
                  ? {
                      ...item,
                      pointStyle: legendSample(
                        ds.borderColor,
                        ds.borderWidth,
                        (ds.borderDash || []).map((v) => v / 2),
                      ),
                    }
                  : item;
              }),
        },
      },
      tooltip: { enabled: false },
    },
  },
  plugins: [annotate],
});
