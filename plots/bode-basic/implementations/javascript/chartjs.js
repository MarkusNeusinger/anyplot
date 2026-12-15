// anyplot.ai
// bode-basic: Bode Plot for Frequency Response
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (rad/s)";  // role: frequency_hz
const MAGNITUDE = "Magnitude (dB)";  // role: magnitude_db
const PHASE = "Phase (°)";  // role: phase_deg

// Data: replace this block with your own records, one object per row
// Open-loop transfer function G(jω) = 1 / (jω · (1 + jω/p1) · ((jω/ωn)² + 2ζ(jω/ωn) + 1))
// Real pole at ω=1 rad/s, underdamped complex pair at ωn=5 rad/s (ζ=0.1) → resonance peak
const data = Array.from({ length: 500 }, (_, i) => {
  const p1 = 1, wn = 5, zeta = 0.1;
  const wLo = 0.01, wHi = 1000;
  const w = Math.pow(10, Math.log10(wLo) + (i / 499) * (Math.log10(wHi) - Math.log10(wLo)));
  // Underdamped second-order factor denominator: (1 - (ω/ωn)²) + j(2ζω/ωn)
  const re = 1 - (w / wn) ** 2;
  const im = 2 * zeta * w / wn;
  const mag = (1 / w) * (1 / Math.sqrt(1 + (w / p1) ** 2)) * (1 / Math.sqrt(re * re + im * im));
  const phase = -90 - (Math.atan(w / p1) * 180 / Math.PI) - (Math.atan2(im, re) * 180 / Math.PI);
  return { [FREQUENCY]: w, [MAGNITUDE]: 20 * Math.log10(mag), [PHASE]: phase };
});

// Plot: reads only data and the constants above
const freqs = data.map((d) => d[FREQUENCY]);
const wMin = Math.min(...freqs);
const wMax = Math.max(...freqs);

// First downward crossings: 0 dB (gain crossover) and -180° (phase crossover)
const gainCross = data.findIndex((d, i) => i > 0 && data[i - 1][MAGNITUDE] > 0 && d[MAGNITUDE] <= 0);
const phaseCross = data.findIndex((d, i) => i > 0 && data[i - 1][PHASE] > -180 && d[PHASE] <= -180);
const gainCrossFreq = gainCross >= 0 ? data[gainCross][FREQUENCY] : null;
const phaseCrossFreq = phaseCross >= 0 ? data[phaseCross][FREQUENCY] : null;
const phaseMargin = gainCross >= 0 ? 180 + data[gainCross][PHASE] : null;
const gainMargin = phaseCross >= 0 ? -data[phaseCross][MAGNITUDE] : null;

// Axis limits from the data: magnitude shows a 120 dB window below its peak, phase whole 90° steps
const magMax = Math.ceil(Math.max(...data.map((d) => d[MAGNITUDE])) / 20) * 20;
const magMin = magMax - 120;
const phaseMax = Math.ceil(Math.max(...data.map((d) => d[PHASE])) / 90) * 90;
const phaseMin = Math.floor(Math.min(...data.map((d) => d[PHASE])) / 90) * 90;

// Layout: flex column, top = magnitude, bottom = phase
const container = document.getElementById("container");
container.style.display = "flex";
container.style.flexDirection = "column";
container.style.background = t.pageBg;
container.style.boxSizing = "border-box";

// Log-axis tick formatter: show powers of 10 only
const logTickCallback = (val) => {
  const exp = Math.log10(val);
  const rounded = Math.round(exp);
  if (Math.abs(exp - rounded) < 0.02) {
    if (rounded >= 0) return String(Math.round(Math.pow(10, rounded)));
    return Math.pow(10, rounded).toFixed(-rounded);
  }
  return "";
};

// L-frame plugin: draw only left + bottom axis lines (remove default box)
const lFramePlugin = {
  id: "lFrame",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(chartArea.left, chartArea.top);
    ctx.lineTo(chartArea.left, chartArea.bottom);
    ctx.lineTo(chartArea.right, chartArea.bottom);
    ctx.stroke();
    ctx.restore();
  }
};

// Margin annotations drawn at data coordinates via the scale API
const marginLabelsPlugin = {
  id: "marginLabels",
  afterDraw(chart, args, opts) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "bold 16px sans-serif";
    ctx.textBaseline = "bottom";
    ctx.textAlign = "left";
    for (const ann of opts.annotations) {
      ctx.fillStyle = ann.color;
      ctx.fillText(ann.text, scales.x.getPixelForValue(ann.xValue) + 8, scales.y.getPixelForValue(ann.yValue));
    }
    ctx.restore();
  }
};

const lineStyle = { backgroundColor: "transparent", showLine: true, pointRadius: 0 };
const hasGain = gainCrossFreq !== null;
const hasPhase = phaseCrossFreq !== null;

const panels = [
  {
    curve: { label: MAGNITUDE, key: MAGNITUDE },
    refValue: 0,
    refLabel: "0 dB",
    min: magMin,
    max: magMax,
    yTitle: MAGNITUDE,
    annotations: [
      ...(hasGain ? [{ xValue: gainCrossFreq, yValue: 8, text: "PM = " + phaseMargin.toFixed(1) + "°", color: t.palette[1] }] : []),
      ...(hasPhase ? [{ xValue: phaseCrossFreq, yValue: -gainMargin / 2, text: "GM = " + gainMargin.toFixed(1) + " dB", color: t.palette[2] }] : []),
    ],
  },
  {
    curve: { label: PHASE, key: PHASE },
    refValue: -180,
    refLabel: "-180°",
    min: phaseMin,
    max: phaseMax,
    yTitle: PHASE,
    annotations: [
      ...(hasGain ? [{ xValue: gainCrossFreq, yValue: -225, text: "PM = " + phaseMargin.toFixed(1) + "°", color: t.palette[1] }] : []),
      ...(hasPhase ? [{ xValue: phaseCrossFreq, yValue: -120, text: "ω_pc = " + phaseCrossFreq.toFixed(1) + " rad/s", color: t.palette[2] }] : []),
    ],
  },
];

panels.forEach((panel, index) => {
  const wrap = document.createElement("div");
  wrap.style.cssText = "position:relative;flex:1;width:100%;min-height:0;overflow:hidden";
  container.appendChild(wrap);
  const canvas = document.createElement("canvas");
  wrap.appendChild(canvas);

  const vertical = (freq, color, label) => ({
    ...lineStyle,
    label,
    data: [{ x: freq, y: panel.min }, { x: freq, y: panel.max }],
    borderColor: color,
    borderWidth: 1.5,
    borderDash: [5, 5],
  });
  const datasets = [
    {
      ...lineStyle,
      label: panel.curve.label,
      data: data.map((d) => ({ x: d[FREQUENCY], y: d[panel.curve.key] })),
      borderColor: t.palette[0],
      borderWidth: 3,
    },
    {
      ...lineStyle,
      label: panel.refLabel,
      data: [{ x: wMin, y: panel.refValue }, { x: wMax, y: panel.refValue }],
      borderColor: t.inkSoft,
      borderWidth: 1,
      borderDash: [8, 5],
    },
    ...(hasGain ? [vertical(gainCrossFreq, t.palette[1], "Phase margin")] : []),
    ...(hasPhase ? [vertical(phaseCrossFreq, t.palette[2], "Gain margin")] : []),
  ];

  const isTop = index === 0;
  new Chart(canvas, {
    type: "scatter",
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      layout: { padding: { right: 24 } },
      animation: false,
      plugins: {
        title: isTop
          ? {
              display: true,
              text: "bode-basic · javascript · chartjs · anyplot.ai",
              color: t.ink,
              font: { size: 22, weight: "500" },
              padding: { top: 12, bottom: 4 },
            }
          : { display: false },
        legend: { display: false },
        tooltip: { enabled: false },
        marginLabels: { annotations: panel.annotations },
      },
      scales: {
        x: {
          type: "logarithmic",
          min: wMin,
          max: wMax,
          border: { display: false },
          grid: { color: t.grid },
          ticks: { color: t.inkSoft, font: { size: 14 }, callback: logTickCallback, display: !isTop, maxRotation: 0 },
          title: isTop ? { display: false } : { display: true, text: FREQUENCY, color: t.ink, font: { size: 16 } },
        },
        y: {
          min: panel.min,
          max: panel.max,
          border: { display: false },
          ticks: { color: t.inkSoft, font: { size: 14 }, ...(isTop ? {} : { stepSize: 90 }) },
          grid: { color: t.grid },
          afterFit(scale) { scale.width = 90; },
          title: { display: true, text: panel.yTitle, color: t.ink, font: { size: 16 } },
        },
      },
    },
    plugins: [lFramePlugin, marginLabelsPlugin],
  });
});
