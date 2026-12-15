// anyplot.ai
// scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REAL = "Real"; // role: real
const IMAG = "Imaginary"; // role: imaginary
const LABEL = "Label"; // role: label
const GROUP = "Category"; // role: extra

// Data: replace this block with your own records, one object per row
// Cube roots of unity (radius 1, 120° apart) tie into z^3 = 1 factorization;
// two arbitrary numbers plus their sum illustrate the parallelogram law.
const roots = [0, 1, 2].map((k) => {
  const theta = (k * 2 * Math.PI) / 3;
  return {
    [REAL]: Math.cos(theta),
    [IMAG]: Math.sin(theta),
    [LABEL]: ["1", "ω", "ω²"][k],
    [GROUP]: "Cube roots of unity",
  };
});
const data = [
  ...roots,
  { [REAL]: 1.8, [IMAG]: 1.2, [LABEL]: "z₁", [GROUP]: "Arbitrary points & sum" },
  { [REAL]: 0.6, [IMAG]: -1.5, [LABEL]: "z₂", [GROUP]: "Arbitrary points & sum" },
  { [REAL]: 1.8 + 0.6, [IMAG]: 1.2 - 1.5, [LABEL]: "z₁+z₂", [GROUP]: "Arbitrary points & sum" },
];

// Plot: reads only data and the constants above
const MARKERS = ["circle", "rectRot", "triangle", "rect", "star", "crossRot", "circle", "rectRot"];
const points = data.filter((d) => d[REAL] != null && d[IMAG] != null);
const groups = [...new Set(points.map((d) => d[GROUP]))];

// Symmetric axis range with headroom for the annotations, ticks at a round step.
const axisLimit = Math.max(...points.map((d) => Math.max(Math.abs(d[REAL]), Math.abs(d[IMAG])))) * 1.25 || 1;
const tickStep = 10 ** Math.floor(Math.log10(axisLimit / 3));

// Grid already sits at 15% alpha (the theme-token ceiling); shave it down a
// touch further so it stays firmly behind the vectors and unit circle.
const softGrid = t.grid.replace(/[\d.]+\)$/, "0.09)");

// Parallelogram law: a point equal to the sum of two other points gets dashed
// edges from each summand, found by a rule over the data.
const sumTriples = [];
points.forEach((p, k) => {
  points.forEach((a, i) => {
    points.forEach((b, j) => {
      if (i < j && i !== k && j !== k && Math.hypot(a[REAL] + b[REAL] - p[REAL], a[IMAG] + b[IMAG] - p[IMAG]) < 1e-9) {
        sumTriples.push([a, b, p]);
      }
    });
  });
});

// --- Formatting helpers ------------------------------------------------------
function formatRectangular(p) {
  const sign = p.y >= 0 ? "+" : "−";
  return `${p.x.toFixed(2)} ${sign} ${Math.abs(p.y).toFixed(2)}i`;
}

function formatPolar(p) {
  const r = Math.hypot(p.x, p.y);
  const theta = (Math.atan2(p.y, p.x) * 180) / Math.PI;
  return `r=${r.toFixed(2)}, θ=${theta.toFixed(0)}°`;
}

// --- Mount --------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugin: origin vectors, unit circle, point annotations ----------
// Chart.js ships no annotation/arrow plugin, so the Argand-diagram furniture
// (vectors from the origin, the unit-circle reference, rectangular/polar
// labels) is drawn with a small inline plugin using the scatter controller's
// own pixel geometry — the documented way to extend core Chart.js rendering.
const argandFurniture = {
  id: "argandFurniture",
  beforeDraw(chart) {
    // Unit circle — dashed reference for |z| = 1. Drawn before the scales so
    // the tick labels (with their page-colored backdrop) sit on top of it.
    const { ctx, scales } = chart;
    const ox = scales.x.getPixelForValue(0);
    const oy = scales.y.getPixelForValue(0);
    const unitPx = Math.abs(scales.x.getPixelForValue(1) - ox);
    ctx.save();
    ctx.setLineDash([6, 6]);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = t.inkSoft;
    ctx.globalAlpha = 0.6;
    ctx.beginPath();
    ctx.arc(ox, oy, unitPx, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  },
  beforeDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    const ox = scales.x.getPixelForValue(0);
    const oy = scales.y.getPixelForValue(0);

    // Parallelogram guide: dashed edges from z1 to z1+z2 and from z2 to
    // z1+z2 (each edge is a translated copy of the *other* vector, since
    // zSum - z1 = z2 and zSum - z2 = z1) — makes the addition law visible
    // as a shape, not just three separate arrows.
    const pixelOf = (row) => {
      const di = groups.indexOf(row[GROUP]);
      const ri = chart.data.datasets[di].data.findIndex((r) => r.row === row);
      return chart.getDatasetMeta(di).data[ri];
    };
    sumTriples.forEach(([a, b, sum]) => {
      const [pa, pb, pSum] = [a, b, sum].map(pixelOf);
      ctx.save();
      ctx.setLineDash([5, 5]);
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = chart.data.datasets[groups.indexOf(sum[GROUP])].borderColor;
      ctx.globalAlpha = 0.35;
      ctx.beginPath();
      ctx.moveTo(pa.x, pa.y);
      ctx.lineTo(pSum.x, pSum.y);
      ctx.moveTo(pb.x, pb.y);
      ctx.lineTo(pSum.x, pSum.y);
      ctx.stroke();
      ctx.restore();
    });

    // Vectors from the origin to every point, arrowhead at the tip.
    chart.data.datasets.forEach((dataset, di) => {
      const meta = chart.getDatasetMeta(di);
      meta.data.forEach((point) => {
        const dx = point.x - ox;
        const dy = point.y - oy;
        const len = Math.hypot(dx, dy);
        if (len < 1e-6) return;
        const ux = dx / len;
        const uy = dy / len;
        const head = 14;

        ctx.save();
        ctx.strokeStyle = dataset.borderColor;
        ctx.fillStyle = dataset.borderColor;
        ctx.lineWidth = 2.5;
        ctx.globalAlpha = 0.85;
        ctx.beginPath();
        ctx.moveTo(ox, oy);
        ctx.lineTo(point.x - ux * head * 0.6, point.y - uy * head * 0.6);
        ctx.stroke();

        const perpX = -uy;
        const perpY = ux;
        ctx.beginPath();
        ctx.moveTo(point.x, point.y);
        ctx.lineTo(point.x - ux * head + perpX * head * 0.4, point.y - uy * head + perpY * head * 0.4);
        ctx.lineTo(point.x - ux * head - perpX * head * 0.4, point.y - uy * head - perpY * head * 0.4);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      });
    });

    // Real / Imaginary axis-end labels, drawn manually near the axis tips.
    // A `scale.title` would work for edge-positioned axes, but these axes are
    // centered on the origin (position: {x:0}/{y:0}) — its title tracks the
    // axis line itself and would land under the chart title at the top edge.
    ctx.save();
    ctx.font = "600 16px -apple-system, Helvetica, Arial, sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "bottom";
    ctx.textAlign = "right";
    ctx.fillText(REAL, chartArea.right, oy - 10);
    ctx.textAlign = "left";
    ctx.fillText(IMAG,ox + 10, chartArea.top + 18);
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    chart.data.datasets.forEach((dataset, di) => {
      const meta = chart.getDatasetMeta(di);
      meta.data.forEach((point, i) => {
        const raw = dataset.data[i];
        const above = raw.y >= 0;
        const lineHeight = 18;
        const baseY = above ? point.y - 16 : point.y + 16;
        const dir = above ? -1 : 1;

        ctx.save();
        ctx.textAlign = "center";
        ctx.textBaseline = above ? "bottom" : "top";

        // Page-colored halo keeps the unit circle's dashes out of the text.
        ctx.strokeStyle = t.pageBg;
        ctx.lineWidth = 6;
        ctx.lineJoin = "round";
        const lines = [
          ["600 16px -apple-system, Helvetica, Arial, sans-serif", dataset.borderColor, raw.label],
          ["14px -apple-system, Helvetica, Arial, sans-serif", t.inkSoft, formatRectangular(raw)],
          ["14px -apple-system, Helvetica, Arial, sans-serif", t.inkSoft, formatPolar(raw)],
        ];
        lines.forEach(([font, color, text], n) => {
          ctx.font = font;
          ctx.fillStyle = color;
          const y = baseY + dir * lineHeight * n;
          ctx.strokeText(text, point.x, y);
          ctx.fillText(text, point.x, y);
        });
        ctx.restore();
      });
    });
  },
  afterRender(chart) {
    // Chart.js lays scales out independently, so an initial pass rarely
    // yields equal pixels-per-unit on x and y. Once real layout pixels are
    // known, tighten one axis' range to match the other's scale exactly (the
    // unit circle must render as a circle, per the spec's equal-aspect rule),
    // then redraw once. A guard flag keeps this to a single extra pass.
    if (chart.$argandAspectFixed) {
      window.__anyplotReady = true;
      return;
    }
    const { chartArea, scales } = chart;
    const { x, y } = scales;
    const xCenter = (x.max + x.min) / 2;
    const yCenter = (y.max + y.min) / 2;
    const pxPerUnitX = chartArea.width / (x.max - x.min);
    const pxPerUnitY = chartArea.height / (y.max - y.min);
    const pxPerUnit = Math.min(pxPerUnitX, pxPerUnitY);
    const halfX = chartArea.width / pxPerUnit / 2;
    const halfY = chartArea.height / pxPerUnit / 2;

    x.options.min = xCenter - halfX;
    x.options.max = xCenter + halfX;
    y.options.min = yCenter - halfY;
    y.options.max = yCenter + halfY;
    chart.$argandAspectFixed = true;
    chart.update("none");
  },
};

// --- Chart --------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: groups.map((g, i) => ({
      label: g,
      data: points
        .filter((d) => d[GROUP] === g)
        .map((d) => ({ x: d[REAL], y: d[IMAG], label: d[LABEL] ?? "", row: d })),
      backgroundColor: t.palette[i],
      borderColor: t.palette[i],
      pointStyle: MARKERS[i],
      pointRadius: 9,
      pointHoverRadius: 9,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    plugins: {
      title: {
        display: true,
        text: "scatter-complex-plane · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, boxWidth: 10, padding: 20 },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        position: { y: 0 },
        min: -axisLimit,
        max: axisLimit,
        ticks: { stepSize: tickStep, includeBounds: false, color: t.inkSoft, font: { size: 14 }, showLabelBackdrop: true, backdropColor: t.pageBg, backdropPadding: 2 },
        grid: { color: softGrid },
        border: { color: t.inkSoft, width: 1.5 },
      },
      y: {
        type: "linear",
        position: { x: 0 },
        min: -axisLimit,
        max: axisLimit,
        // The x-axis already renders the "0" tick at the origin; suppress
        // the y-axis' own "0" so the two labels don't land on the same pixel.
        ticks: {
          stepSize: tickStep,
          includeBounds: false,
          color: t.inkSoft,
          font: { size: 14 },
          showLabelBackdrop: true,
          backdropColor: t.pageBg,
          backdropPadding: 2,
          callback: (value) => (value === 0 ? "" : value),
        },
        grid: { color: softGrid },
        border: { color: t.inkSoft, width: 1.5 },
      },
    },
  },
  plugins: [argandFurniture],
});
