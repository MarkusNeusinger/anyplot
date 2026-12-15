// anyplot.ai
// root-locus-basic: Root Locus Plot for Control Systems
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Horner evaluation of monic cubic s³ + p·s² + q·s + r at complex z = (zr + j·zi)
function evalCubic(p, q, r, zr, zi) {
  let re = 1, im = 0;
  for (const c of [p, q, r]) {
    const nr = re * zr - im * zi + c;
    const ni = re * zi + im * zr;
    re = nr; im = ni;
  }
  return { re, im };
}

// Durand–Kerner method: three roots of s³ + p·s² + q·s + r = 0
function cubicRoots(p, q, r) {
  let z = [{ re: 0.5, im: 0.6 }, { re: -0.7, im: 0.3 }, { re: 0.2, im: -0.8 }];
  for (let it = 0; it < 150; it++) {
    for (let i = 0; i < 3; i++) {
      const f = evalCubic(p, q, r, z[i].re, z[i].im);
      let dr = 1, di = 0;
      for (let j = 0; j < 3; j++) {
        if (j === i) continue;
        const nr = dr * (z[i].re - z[j].re) - di * (z[i].im - z[j].im);
        const ni = dr * (z[i].im - z[j].im) + di * (z[i].re - z[j].re);
        dr = nr; di = ni;
      }
      const d2 = dr * dr + di * di;
      if (d2 < 1e-28) continue;
      z[i].re -= (f.re * dr + f.im * di) / d2;
      z[i].im -= (f.im * dr - f.re * di) / d2;
    }
  }
  return z.sort((a, b) =>
    Math.abs(a.re - b.re) > 0.01 ? b.re - a.re : b.im - a.im
  );
}

// Columns: set these to your data's column names
const REAL = "Real Axis";  // role: real
const IMAG = "Imaginary Axis";  // role: imaginary
const GAIN = "gain";  // role: gain
const BRANCH = "branch";  // role: branch

// Constants: G(s) = K / [s(s+2)(s+4)]  ->  s^3 + 6s^2 + 8s + K = 0
const POLY_P = 6, POLY_Q = 8;
const K_MAX = 70, N_STEPS = 600;
const ZETAS = [0.3, 0.5, 0.7];
const OMEGAS = [1, 2, 3];

// Data: closed-loop roots for K = 0 ... K_MAX, one row per branch and gain
const data = Array.from({ length: N_STEPS + 1 }, (_, i) => (i / N_STEPS) * K_MAX).flatMap((K) =>
  cubicRoots(POLY_P, POLY_Q, K).map((r, b) => ({ [REAL]: r.re, [IMAG]: r.im, [GAIN]: K, [BRANCH]: `Branch ${b + 1}` }))
);

// Plot: reads only data and the constants above
const branchNames = [...new Set(data.map((d) => d[BRANCH]))];
const branches = branchNames.map((name) =>
  data.filter((d) => d[BRANCH] === name).map((d) => ({ x: d[REAL], y: d[IMAG], k: d[GAIN] }))
);
// Open-loop poles are the roots at the lowest gain
const openLoopPoles = branches.map((br) => ({ x: br[0].x, y: br[0].y }));
// Imaginary-axis crossings: where a branch changes sign of its real part away from the real axis
const stabMarkers = [];
const stabGain = [];
for (const br of branches) {
  for (let i = 1; i < br.length; i++) {
    const a = br[i - 1], b = br[i];
    if (a.x * b.x < 0 && Math.abs(a.y) > 0.5) {
      const f = a.x / (a.x - b.x);
      const y = a.y + f * (b.y - a.y);
      stabGain.push(a.k + f * (b.k - a.k));
      stabMarkers.push({ x: 0, y }, { x: 0, y: -y });
    }
  }
}
const kCross = stabGain.length ? Math.round(stabGain[0]) : null;

// Limits from the data, equal pixel-per-unit scaling on the 16:9 mount
const allX = data.map((d) => d[REAL]);
const Y_MAX = Math.ceil(Math.max(1, ...stabMarkers.map((m) => Math.abs(m.y)), ...branches.map((br) => Math.abs(br[Math.round(br.length * 0.3)].y))) * 1.15 * 10) / 10;
const Y_MIN = -Y_MAX;
const X_SPAN = 2 * Y_MAX * 16 / 9;
const X_MIN = Math.min(...allX) - 0.6;
const X_MAX = X_MIN + X_SPAN;

// Constant-zeta rays: slope omega / |sigma| = sqrt(1 - zeta^2) / zeta
const rayEnd = (zeta) => {
  const slope = Math.sqrt(1 - zeta * zeta) / zeta;
  const sigmaEnd = Math.max(X_MIN, -Y_MAX / slope);
  return { sigmaEnd, omegaEnd: Math.abs(sigmaEnd) * slope };
};
const zetaDatasets = ZETAS.map((zeta) => {
  const { sigmaEnd, omegaEnd } = rayEnd(zeta);
  return {
    label: `ζ = ${zeta}`,
    data: [{ x: sigmaEnd, y: -omegaEnd }, { x: 0, y: 0 }, { x: sigmaEnd, y: omegaEnd }],
    borderColor: t.grid,
    backgroundColor: "transparent",
    showLine: true,
    borderWidth: 1,
    borderDash: [5, 5],
    pointRadius: 0,
    tension: 0,
  };
});

// Constant-natural-frequency arcs (left half-plane semicircles)
const omegaNDatasets = OMEGAS.map((wn) => {
  const pts = [];
  for (let i = 0; i <= 80; i++) {
    const angle = Math.PI / 2 + (Math.PI * i) / 80;
    pts.push({ x: wn * Math.cos(angle), y: wn * Math.sin(angle) });
  }
  return {
    label: `ωₙ = ${wn}`,
    data: pts,
    borderColor: t.grid,
    backgroundColor: "transparent",
    showLine: true,
    borderWidth: 1,
    borderDash: [3, 5],
    pointRadius: 0,
    tension: 0,
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "root-locus-basic · javascript · chartjs · anyplot.ai";
const titleSize = title.length > 67 ? Math.round(22 * 67 / title.length) : 22;

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      // Reference overlays drawn first (behind branches)
      ...zetaDatasets,
      ...omegaNDatasets,
      // Locus branches
      ...branches.map((br, i) => ({
        label: `${branchNames[i]} (pole at ${openLoopPoles[i].x.toFixed(0)})`,
        data: br,
        borderColor: t.palette[i],
        backgroundColor: "transparent",
        showLine: true,
        borderWidth: 2.5,
        pointStyle: "line",
        pointRadius: 0,
        tension: 0,
      })),
      // Landmarks
      {
        label: "Open-loop poles",
        data: openLoopPoles,
        borderColor: t.ink,
        backgroundColor: "transparent",
        pointStyle: "crossRot",
        pointRadius: 12,
        pointBorderWidth: 3,
        showLine: false,
      },
      {
        label: `Stability boundary (K = ${kCross})`,
        data: stabMarkers,
        borderColor: t.amber,
        backgroundColor: t.amber,
        pointStyle: "triangle",
        pointRadius: 10,
        pointBorderWidth: 2,
        showLine: false,
      },
    ],
  },
  plugins: [
    {
      id: "bg",
      beforeDraw: (chart) => {
        const ctx = chart.ctx;
        ctx.save();
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(0, 0, chart.width, chart.height);
        ctx.restore();
      },
    },
    {
      // Gain-direction arrows: filled triangles at branch midpoints
      id: "gainArrows",
      afterDatasetsDraw: (chart) => {
        const ctx = chart.ctx;
        const xs = chart.scales.x;
        const ys = chart.scales.y;
        const arrowSpec = branches.map((branch, i) => ({
          branch,
          color: t.palette[i],
          midIdx: Math.abs(branch[branch.length - 1].y) < 0.1 ? 0.58 : 0.3,
        }));
        for (const { branch, color, midIdx } of arrowSpec) {
          const i0 = Math.round(midIdx * (branch.length - 1));
          const p0 = branch[i0];
          const p1 = branch[Math.min(i0 + 10, branch.length - 1)];
          const x0 = xs.getPixelForValue(p0.x);
          const y0 = ys.getPixelForValue(p0.y);
          const x1 = xs.getPixelForValue(p1.x);
          const y1 = ys.getPixelForValue(p1.y);
          const angle = Math.atan2(y1 - y0, x1 - x0);
          const sz = 18;
          ctx.save();
          ctx.translate(x0, y0);
          ctx.rotate(angle);
          ctx.fillStyle = color;
          ctx.beginPath();
          ctx.moveTo(sz, 0);
          ctx.lineTo(-sz * 0.6, sz * 0.45);
          ctx.lineTo(-sz * 0.6, -sz * 0.45);
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        }
      },
    },
    {
      // Label ζ and ωn reference lines directly on the chart
      id: "refLabels",
      afterDatasetsDraw: (chart) => {
        const ctx = chart.ctx;
        const xs = chart.scales.x;
        const ys = chart.scales.y;
        ctx.save();
        ctx.font = "600 22px sans-serif";
        ctx.fillStyle = t.inkSoft;
        ctx.textAlign = "right";
        ctx.textBaseline = "bottom";
        // ζ labels at upper ray endpoints
        ZETAS.forEach((zeta) => {
          const { sigmaEnd, omegaEnd } = rayEnd(zeta);
          const px = xs.getPixelForValue(sigmaEnd) - 4;
          const py = ys.getPixelForValue(omegaEnd) + 28;
          ctx.fillText(`ζ=${zeta}`, px, py);
        });
        // ωn labels at leftmost arc point (angle = π)
        ctx.textAlign = "right";
        ctx.textBaseline = "bottom";
        OMEGAS.forEach((wn) => {
          const px = xs.getPixelForValue(-wn) - 18;
          const py = ys.getPixelForValue(0) - 18;
          ctx.fillText(`ωₙ=${wn}`, px, py);
        });
        ctx.restore();
      },
    },
  ],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 16, right: 24, bottom: 16, left: 16 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleSize, weight: "500" },
        padding: { top: 8, bottom: 16 },
      },
      legend: {
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          usePointStyle: true,
          padding: 18,
          // Exclude reference overlay datasets from legend
          filter: (item) => !item.text.startsWith("ζ") && !item.text.startsWith("ω"),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: X_MIN,
        max: X_MAX,
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: REAL,
          color: t.ink,
          font: { size: 15, weight: "500" },
        },
      },
      y: {
        type: "linear",
        min: Y_MIN,
        max: Y_MAX,
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: IMAG,
          color: t.ink,
          font: { size: 15, weight: "500" },
        },
      },
    },
  },
});

// Equal pixels per unit on both axes: size the x range to the measured plot area
for (let pass = 0; pass < 3; pass++) {
  const { width, height } = chart.chartArea;
  chart.options.scales.x.max = X_MIN + (Y_MAX - Y_MIN) * (width / height);
  chart.update();
}
