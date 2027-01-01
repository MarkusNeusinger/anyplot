// anyplot.ai
// mohr-circle: Mohr's Circle for Stress Analysis
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SIGMA_X = "sigma_x"; // role: sigma_x
const SIGMA_Y = "sigma_y"; // role: sigma_y
const TAU_XY = "tau_xy"; // role: tau_xy

// Data: replace this block with your own stress state (one row)
const data = [{ [SIGMA_X]: 80, [SIGMA_Y]: 20, [TAU_XY]: 30 }];

// Plot: reads only data and the constants above
const sigmaX = data[0][SIGMA_X];
const sigmaY = data[0][SIGMA_Y];
const tauXY = data[0][TAU_XY];

const center = (sigmaX + sigmaY) / 2;
const radius = Math.sqrt(((sigmaX - sigmaY) / 2) ** 2 + tauXY ** 2);

const sigma1 = center + radius;
const sigma2 = center - radius;
const tauMax = radius;

const pointA = { x: sigmaX, y: tauXY };
const pointB = { x: sigmaY, y: -tauXY };

// Parametric circle outline, drawn as a line dataset.
const circlePoints = Array.from({ length: 145 }, (_, i) => {
  const angle = (i / 144) * 2 * Math.PI;
  return { x: center + radius * Math.cos(angle), y: radius * Math.sin(angle) };
});

const pad = radius * 0.4;
const axisMin = center - radius - pad;
const axisMax = center + radius + pad;
const axisHalfSpan = radius + pad;

// Round tick step (1, 2 or 5 x 10^n) giving about three steps per radius.
const rawStep = radius / 3;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const tickStep = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= rawStep);
// Ticks at every round multiple of the step inside the (padded, aspect-widened)
// range, so the axis ends add no odd labels and round values such as 0 and 100 show.
const roundTicks = (scale) => {
  const first = Math.ceil(scale.min / tickStep - 1e-9);
  const last = Math.floor(scale.max / tickStep + 1e-9);
  scale.ticks = Array.from({ length: Math.max(last - first + 1, 0) }, (_, i) => ({ value: (first + i) * tickStep }));
};

// Label text: unicode minus, one decimal for derived stresses, plain numbers for the input points.
const fmt = (v) => v.toFixed(1).replace("-", "−");
const num = (v) => String(+v.toFixed(1)).replace("-", "−");
const twoThetaP = (Math.atan2(tauXY, (sigmaX - sigmaY) / 2) * 180) / Math.PI;

const drawLabel = (ctx, text, x, y, align, baseline) => {
  ctx.textAlign = align;
  ctx.textBaseline = baseline;
  ctx.fillText(text, x, y);
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugins ----------------------------------------------------------
// Chart.js has no per-axis "equal aspect" option. Without one, a stress circle
// with different sigma/tau extents renders as an ellipse. This plugin measures
// pixels-per-unit on both axes after layout and expands the tighter axis's
// range to match, so the circle stays a true circle. Guarded by $aspectDone so
// the single corrective chart.update() it triggers doesn't recurse.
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

// Chart.js core has no chart type for labeled reference points or angle arcs,
// so this plugin draws the Mohr's-circle-specific reading aids (point labels,
// the center marker, and the 2*theta_p arc from the reference axis to point A)
// directly on the canvas via the public afterDatasetsDraw hook.
const annotationPlugin = {
  id: "mohrAnnotations",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (v) => scales.x.getPixelForValue(v);
    const py = (v) => scales.y.getPixelForValue(v);
    const cx = px(center);
    const cy = py(0);
    const unitPx = Math.abs(px(center + 1) - cx);

    ctx.save();

    // Center marker
    ctx.beginPath();
    ctx.arc(cx, cy, 5, 0, 2 * Math.PI);
    ctx.fillStyle = t.inkSoft;
    ctx.fill();

    // Angle arc: reference axis (toward sigma1) -> radius to point A
    const arcRadiusPx = radius * 0.32 * unitPx;
    const angleRef = Math.atan2(py(0) - cy, px(sigma1) - cx);
    const angleA = Math.atan2(py(tauXY) - cy, px(sigmaX) - cx);
    const ccw = angleA < angleRef;
    ctx.beginPath();
    ctx.setLineDash([4, 3]);
    ctx.lineWidth = 2;
    ctx.strokeStyle = t.inkSoft;
    ctx.arc(cx, cy, arcRadiusPx, angleRef, angleA, ccw);
    ctx.stroke();
    ctx.setLineDash([]);

    const midAngle = (angleRef + angleA) / 2;
    ctx.font = "500 15px -apple-system, sans-serif";
    ctx.fillStyle = t.inkSoft;
    drawLabel(
      ctx,
      `2θp = ${fmt(twoThetaP)}°`,
      cx + Math.cos(midAngle) * (arcRadiusPx + 16),
      cy + Math.sin(midAngle) * (arcRadiusPx + 16),
      "left",
      "middle",
    );

    // Point labels
    ctx.font = "600 17px -apple-system, sans-serif";
    ctx.fillStyle = t.ink;

    // A and B: pushed radially outward from the center, so they sit outside the
    // circle and switch sides with the sign of the shear stress.
    [
      [pointA, `A (${num(pointA.x)}, ${num(pointA.y)})`],
      [pointB, `B (${num(pointB.x)}, ${num(pointB.y)})`],
    ].forEach(([pt, text]) => {
      const dx = px(pt.x) - cx;
      const dy = py(pt.y) - cy;
      const len = Math.hypot(dx, dy) || 1;
      const ux = dx / len;
      const uy = dy / len;
      drawLabel(
        ctx,
        text,
        px(pt.x) + ux * 18,
        py(pt.y) + uy * 18,
        ux > 0.3 ? "left" : ux < -0.3 ? "right" : "center",
        uy > 0.3 ? "top" : uy < -0.3 ? "bottom" : "middle",
      );
    });

    // Principal stresses: beside the circle, above the horizontal axis line.
    drawLabel(ctx, `σ1 = ${fmt(sigma1)} MPa`, px(sigma1) + 14, cy - 10, "left", "bottom");
    drawLabel(ctx, `σ2 = ${fmt(sigma2)} MPa`, px(sigma2) - 14, cy - 10, "right", "bottom");

    // Shear extremes: beside the circle, off the vertical axis line.
    drawLabel(ctx, `τmax = ${fmt(tauMax)} MPa`, px(center) + 16, py(tauMax) - 10, "left", "bottom");
    drawLabel(ctx, `τmin = ${fmt(-tauMax)} MPa`, px(center) + 16, py(-tauMax) + 10, "left", "top");

    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Mohr's circle",
        order: 1,
        data: circlePoints,
        showLine: true,
        fill: false,
        tension: 0,
        borderColor: t.palette[0],
        borderWidth: 3,
        pointRadius: 0,
      },
      {
        label: "_diameter",
        order: 1,
        data: [pointA, pointB],
        showLine: true,
        borderColor: t.inkSoft,
        borderWidth: 1.5,
        borderDash: [6, 5],
        pointRadius: 0,
      },
      {
        label: "_axis-h",
        order: 2,
        data: [
          { x: axisMin, y: 0 },
          { x: axisMax, y: 0 },
        ],
        showLine: true,
        borderColor: t.grid,
        borderWidth: 1.5,
        pointRadius: 0,
      },
      {
        label: "_axis-v",
        order: 2,
        data: [
          { x: center, y: -axisHalfSpan },
          { x: center, y: axisHalfSpan },
        ],
        showLine: true,
        borderColor: t.grid,
        borderWidth: 1.5,
        pointRadius: 0,
      },
      {
        label: "Stress points A, B",
        data: [pointA, pointB],
        pointRadius: 9,
        pointHoverRadius: 9,
        backgroundColor: t.palette[1],
        borderColor: t.pageBg,
        borderWidth: 2,
      },
      {
        label: "Principal stresses σ1, σ2",
        data: [
          { x: sigma1, y: 0 },
          { x: sigma2, y: 0 },
        ],
        pointRadius: 9,
        pointHoverRadius: 9,
        backgroundColor: t.palette[2],
        borderColor: t.pageBg,
        borderWidth: 2,
      },
      {
        label: "Max/min shear τmax",
        data: [
          { x: center, y: tauMax },
          { x: center, y: -tauMax },
        ],
        pointRadius: 9,
        pointHoverRadius: 9,
        backgroundColor: t.palette[3],
        borderColor: t.pageBg,
        borderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 30, right: 40, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "mohr-circle · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 15 },
          usePointStyle: true,
          filter: (item) => !item.text.startsWith("_"),
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
        },
      },
      tooltip: {
        filter: (item) => !item.dataset.label.startsWith("_"),
      },
    },
    scales: {
      x: {
        type: "linear",
        min: axisMin,
        max: axisMax,
        title: { display: true, text: "Normal Stress σ (MPa)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        afterBuildTicks: roundTicks,
      },
      y: {
        type: "linear",
        min: -axisHalfSpan,
        max: axisHalfSpan,
        title: { display: true, text: "Shear Stress τ (MPa)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        afterBuildTicks: roundTicks,
      },
    },
  },
  plugins: [equalAspectPlugin, annotationPlugin],
});
