// anyplot.ai
// smith-chart-basic: Smith Chart for RF/Impedance
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const Z0 = 50; // reference impedance in ohms, the normalization of every impedance
const resistanceCircleValues = [0, 0.2, 0.5, 1, 2, 5];
const reactanceArcValues = [0.2, 0.5, 1, 2, 5];
const vswrReferenceValue = 2;
const vswrReferenceRadius = (vswrReferenceValue - 1) / (vswrReferenceValue + 1);
const KEY_LABEL_COUNT = 6; // frequency labels along the locus, first and last point included

// Standard reflection-coefficient closed form: Gamma = (z - 1) / (z + 1),
// z the impedance normalized to the reference impedance z0.
function toReflectionCoefficient(resistance, reactance, z0) {
  const zReal = resistance / z0;
  const zImag = reactance / z0;
  const denominator = (zReal + 1) ** 2 + zImag ** 2;
  return {
    x: (zReal ** 2 + zImag ** 2 - 1) / denominator,
    y: (2 * zImag) / denominator,
  };
}

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const Z_REAL = "Resistance (ohm)"; // role: z_real
const Z_IMAG = "Reactance (ohm)"; // role: z_imag

// Data: replace this block with your own S11 sweep, one object per frequency point
// An antenna feed's impedance across 1-6 GHz: a short series inductor plus a
// parasitic capacitance models the reactance; resistance is a Gaussian bump
// that peaks at Z0 exactly at the self-resonant frequency, the way a real
// antenna's radiation resistance approaches a matched condition near resonance.
const seriesInductanceH = 3e-9; // 3 nH feed inductance
const parasiticCapacitanceF = 0.8e-12; // 0.8 pF parasitic capacitance
const selfResonantFreqHz = 1 / (2 * Math.PI * Math.sqrt(seriesInductanceH * parasiticCapacitanceF));
const sweepStartHz = 1e9;
const sweepEndHz = 6e9;
const sweepPointCount = 31;
const data = Array.from({ length: sweepPointCount }, (_, i) => {
  const frequencyHz = sweepStartHz + ((sweepEndHz - sweepStartHz) * i) / (sweepPointCount - 1);
  const omega = 2 * Math.PI * frequencyHz;
  const detuning = (frequencyHz - selfResonantFreqHz) / 0.9e9;
  return {
    [FREQUENCY]: frequencyHz,
    [Z_REAL]: 35 + 15 * Math.exp(-(detuning * detuning)),
    [Z_IMAG]: omega * seriesInductanceH - 1 / (omega * parasiticCapacitanceF),
  };
});

// Plot: reads only data and the constants above
const sweepPoints = data
  .filter((d) => d[FREQUENCY] != null && d[Z_REAL] != null && d[Z_IMAG] != null)
  .map((d) => ({
    frequencyHz: d[FREQUENCY],
    resistance: d[Z_REAL],
    reactance: d[Z_IMAG],
    ...toReflectionCoefficient(d[Z_REAL], d[Z_IMAG], Z0),
  }));

const labelStep = Math.max(1, Math.round((sweepPoints.length - 1) / (KEY_LABEL_COUNT - 1)));
const labeledIndices = sweepPoints.map((_, i) => i).filter((i) => i % labelStep === 0 || i === sweepPoints.length - 1);

// Smith chart grid geometry (normalized Gamma-plane, |Gamma| <= 1)
// Constant-resistance circles: center (r/(1+r), 0), radius 1/(1+r) — r=0
// degenerates to the |Gamma|=1 boundary itself.
// Constant-reactance arcs: center (1, 1/x), radius 1/|x| — x=0 degenerates
// to the real axis, drawn separately as a straight line.

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js has no per-axis "equal aspect" option; without one the Smith
// chart's circles render as ellipses whenever the title bar leaves the
// chart area taller or shorter than it is wide. This plugin measures
// pixels-per-unit on both axes after layout and expands the tighter axis's
// range to match, so the circles stay true circles. Guarded by $aspectDone
// so the single corrective chart.update() it triggers doesn't recurse.
const equalAspectPlugin = {
  id: "equalAspect",
  afterLayout(chart) {
    if (chart.$aspectDone) return;
    const { chartArea, scales } = chart;
    const xs = scales.x;
    const ys = scales.y;
    const pxPerUnitX = chartArea.width / (xs.max - xs.min);
    const pxPerUnitY = chartArea.height / (ys.max - ys.min);
    if (pxPerUnitX < pxPerUnitY) {
      const yCenter = (ys.min + ys.max) / 2;
      const halfRange = chartArea.height / pxPerUnitX / 2;
      ys.options.min = yCenter - halfRange;
      ys.options.max = yCenter + halfRange;
    } else {
      const xCenter = (xs.min + xs.max) / 2;
      const halfRange = chartArea.width / pxPerUnitY / 2;
      xs.options.min = xCenter - halfRange;
      xs.options.max = xCenter + halfRange;
    }
    chart.$aspectDone = true;
    chart.update("none");
  },
};

// Chart.js core ships no Smith-chart geometry, so the grid (resistance
// circles, reactance arcs, VSWR reference, value labels) is drawn directly
// on the canvas via the public plugin hooks — the documented way to extend
// core Chart.js rendering, same technique as the mohr-circle entry.
const smithChartPlugin = {
  id: "smithChart",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (v) => scales.x.getPixelForValue(v);
    const py = (v) => scales.y.getPixelForValue(v);
    const originX = px(0);
    const originY = py(0);
    const unitPx = Math.abs(px(1) - originX);

    ctx.save();
    ctx.beginPath();
    ctx.arc(originX, originY, unitPx, 0, 2 * Math.PI);
    ctx.clip();

    resistanceCircleValues.forEach((r) => {
      const centerX = px(r / (1 + r));
      const radiusPx = unitPx / (1 + r);
      ctx.beginPath();
      ctx.arc(centerX, originY, radiusPx, 0, 2 * Math.PI);
      ctx.lineWidth = r === 0 ? 2 : 1.25;
      ctx.strokeStyle = r === 0 ? t.inkSoft : t.grid;
      ctx.stroke();
    });

    reactanceArcValues.forEach((xValue) => {
      [xValue, -xValue].forEach((signedX) => {
        const centerY = py(1 / signedX);
        const radiusPx = unitPx / Math.abs(signedX);
        ctx.beginPath();
        ctx.arc(px(1), centerY, radiusPx, 0, 2 * Math.PI);
        ctx.lineWidth = 1.25;
        ctx.strokeStyle = t.grid;
        ctx.stroke();
      });
    });

    // Zero-reactance line: the x=0 arc degenerates to the real axis.
    ctx.beginPath();
    ctx.moveTo(px(-1), originY);
    ctx.lineTo(px(1), originY);
    ctx.lineWidth = 1.25;
    ctx.strokeStyle = t.grid;
    ctx.stroke();

    // Optional VSWR reference circle (constant |Gamma| boundary, dashed).
    ctx.beginPath();
    ctx.setLineDash([6, 5]);
    ctx.lineWidth = 1.75;
    ctx.strokeStyle = t.amber;
    ctx.arc(originX, originY, vswrReferenceRadius * unitPx, 0, 2 * Math.PI);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.restore();

    // Resistance-value labels, anchored where each circle crosses the real
    // axis on its low-|Gamma| side (same closed-form used for the data curve).
    // r=1 is skipped: its anchor is the origin itself, already marked by the
    // matched-condition crosshair below.
    ctx.save();
    ctx.font = "500 14px -apple-system, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "top";
    resistanceCircleValues
      .filter((r) => r > 0 && r !== 1)
      .forEach((r) => {
        const anchor = toReflectionCoefficient(r, 0, 1);
        // beside the circle's crossing, not on it, so the VSWR circle never cuts a value
        ctx.textAlign = r > 1 ? "left" : "right";
        ctx.fillText(String(r), px(anchor.x) + (r > 1 ? 6 : -6), originY + 8);
      });
    ctx.restore();

    // Reactance-value labels, anchored on the |Gamma|=1 boundary via the same
    // reflection formula with resistance=0 (a pure reactance always maps to
    // the boundary), nudged further out for legibility.
    ctx.save();
    ctx.font = "500 14px -apple-system, sans-serif";
    ctx.fillStyle = t.inkSoft;
    reactanceArcValues.forEach((xValue) => {
      [xValue, -xValue].forEach((signedX) => {
        const boundary = toReflectionCoefficient(0, signedX, 1);
        const labelX = px(boundary.x * 1.09);
        const labelY = py(boundary.y * 1.09);
        ctx.textAlign = boundary.x >= 0 ? "left" : "right";
        ctx.textBaseline = boundary.y >= 0 ? "bottom" : "top";
        ctx.fillText(`${signedX > 0 ? "+" : "−"}j${Math.abs(signedX)}`, labelX, labelY);
      });
    });
    ctx.restore();

    // Matched-condition crosshair (Gamma = 0, Z = Z0) at the chart's center.
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(originX - 8, originY);
    ctx.lineTo(originX + 8, originY);
    ctx.moveTo(originX, originY - 8);
    ctx.lineTo(originX, originY + 8);
    ctx.stroke();
    ctx.font = "500 14px -apple-system, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText("Z0 matched", originX - 12, originY - 10);
    ctx.restore();

    // Direct label for the dashed VSWR circle, on its upper-left arc.
    ctx.save();
    ctx.font = "500 14px -apple-system, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    const vswrAngle = (Math.PI * 3) / 4;
    ctx.fillText(
      `VSWR ${vswrReferenceValue}`,
      originX + Math.cos(vswrAngle) * vswrReferenceRadius * unitPx - 4,
      originY - Math.sin(vswrAngle) * vswrReferenceRadius * unitPx - 4,
    );
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (v) => scales.x.getPixelForValue(v);
    const py = (v) => scales.y.getPixelForValue(v);

    ctx.save();
    ctx.font = "500 14px -apple-system, sans-serif";
    ctx.fillStyle = t.ink;
    labeledIndices.forEach((index) => {
      const point = sweepPoints[index];
      const cx = px(point.x);
      const cy = py(point.y);
      // Offset along the normal of the locus (neighbour-to-neighbour tangent),
      // so a label never lies on the curve: inward near the boundary, to the
      // outer side elsewhere.
      const before = sweepPoints[Math.max(0, index - 1)];
      const after = sweepPoints[Math.min(sweepPoints.length - 1, index + 1)];
      const tangentLength = Math.hypot(after.x - before.x, after.y - before.y) || 1;
      let nx = -(after.y - before.y) / tangentLength;
      let ny = (after.x - before.x) / tangentLength;
      const radial = nx * point.x + ny * point.y;
      const wantOutward = Math.hypot(point.x, point.y) < 0.6;
      const nearCenter = Math.hypot(point.x, point.y) < 0.3;
      if (nearCenter ? nx < 0 : (radial >= 0) !== wantOutward) {
        nx = -nx;
        ny = -ny;
      }
      const labelX = cx + nx * 22;
      const labelY = cy - ny * 22;
      ctx.textAlign = nx >= 0 ? "left" : "right";
      ctx.textBaseline = ny >= 0 ? "bottom" : "top";
      ctx.fillText(`${(point.frequencyHz / 1e9).toFixed(1)} GHz`, labelX, labelY);
    });

    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Impedance locus (Gamma)",
        data: sweepPoints,
        showLine: true,
        fill: false,
        tension: 0.3,
        borderColor: t.palette[0],
        borderWidth: 3.5,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        pointRadius: (context) => (labeledIndices.includes(context.dataIndex) ? 6 : 3.5),
        pointHoverRadius: 9,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 20, right: 30, bottom: 20, left: 30 } },
    plugins: {
      title: {
        display: true,
        text: "smith-chart-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label(context) {
            const point = sweepPoints[context.dataIndex];
            const freqGHz = (point.frequencyHz / 1e9).toFixed(2);
            const reactanceSign = point.reactance >= 0 ? "+" : "−";
            const gammaMagnitude = Math.hypot(point.x, point.y).toFixed(2);
            return `${freqGHz} GHz — Z = ${point.resistance.toFixed(1)} ${reactanceSign} j${Math.abs(point.reactance).toFixed(1)} Ω, |Gamma| = ${gammaMagnitude}`;
          },
        },
      },
    },
    scales: {
      x: { type: "linear", min: -1.3, max: 1.3, display: false },
      y: { type: "linear", min: -1.3, max: 1.3, display: false },
    },
  },
  plugins: [equalAspectPlugin, smithChartPlugin],
});
