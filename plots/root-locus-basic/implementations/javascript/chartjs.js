// anyplot.ai
// root-locus-basic: Root Locus Plot for Control Systems
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REAL = "Real Axis";  // role: real
const IMAG = "Imaginary Axis";  // role: imaginary
const GAIN = "gain";  // role: gain
const BRANCH = "branch";  // role: branch

// Constants: G(s) = K / [s(s+2)(s+4)]  ->  s^3 + 6s^2 + 8s + K = 0
const POLES = [0, -2, -4];
const POLY_P = 6, POLY_Q = 8;
const K_MAX = 70, N_REAL = 150, N_COMPLEX = 300;
const ZETAS = [0.3, 0.5, 0.7];
const OMEGAS = [1, 2, 3];

// Gain K that puts a closed-loop root at the real point s
const gainAt = (s) => -s * (s * s + POLY_P * s + POLY_Q);
// Breakaway point: dK/ds = 0 between the poles at 0 and -2
const SIGMA_B = (-POLY_P + Math.sqrt(POLY_P * POLY_P - 3 * POLY_Q)) / 3;
const K_B = gainAt(SIGMA_B);
// The third root stays real left of the last pole (f is increasing there): bisection
const farRoot = (K) => {
  let lo = -(POLY_P + K_MAX), hi = Math.min(...POLES);
  for (let i = 0; i < 80; i++) {
    const mid = (lo + hi) / 2;
    if (mid * (mid * (mid + POLY_P) + POLY_Q) + K < 0) lo = mid; else hi = mid;
  }
  return (lo + hi) / 2;
};
// Complex pair left after factoring out the real root r: s^2 + a s + b
const pairAt = (K) => {
  const r = farRoot(K), a = POLY_P + r, b = POLY_Q + a * r;
  return { re: -a / 2, im: Math.sqrt(Math.max(0, b - (a * a) / 4)) };
};

// Data: closed-loop roots, one row per branch and gain, each branch in order of rising gain.
// The branches from 0 and -2 run along the real axis to the breakaway point, then leave it
// as a conjugate pair; gain is sampled with K - K_B ~ u^2 so the leaving curve stays smooth.
const rows = (name, pts) => pts.map((p) => ({ [REAL]: p.re, [IMAG]: p.im, [GAIN]: p.K, [BRANCH]: name }));
const onRealAxis = (pole) =>
  Array.from({ length: N_REAL + 1 }, (_, i) => {
    const s = pole + ((SIGMA_B - pole) * i) / N_REAL;
    return { re: s, im: 0, K: Math.max(0, gainAt(s)) };
  });
const leaving = (sign) =>
  Array.from({ length: N_COMPLEX }, (_, i) => {
    const K = K_B + (K_MAX - K_B) * ((i + 1) / N_COMPLEX) ** 2;
    const { re, im } = pairAt(K);
    return { re, im: sign * im, K };
  });
const data = [
  ...rows("Branch 1", [...onRealAxis(POLES[0]), ...leaving(1)]),
  ...rows("Branch 2", [...onRealAxis(POLES[1]), ...leaving(-1)]),
  ...rows(
    "Branch 3",
    Array.from({ length: 301 }, (_, i) => {
      const K = (K_MAX * i) / 300;
      return { re: farRoot(K), im: 0, K };
    })
  ),
];

// Plot: reads only data and the constants above
const branchNames = [...new Set(data.map((d) => d[BRANCH]))];
const branches = branchNames.map((name) =>
  data.filter((d) => d[BRANCH] === name).map((d) => ({ x: d[REAL], y: d[IMAG], k: d[GAIN], b: name }))
);
// Open-loop poles are the roots at the lowest gain
const openLoopPoles = branches.map((br) => ({ ...br[0], k: 0 }));
// Imaginary-axis crossings: where a branch changes the sign of its real part
const stabMarkers = [];
for (const br of branches) {
  for (let i = 1; i < br.length; i++) {
    const a = br[i - 1], b = br[i];
    if (a.x * b.x < 0) {
      const f = a.x / (a.x - b.x);
      stabMarkers.push({ x: 0, y: a.y + f * (b.y - a.y), k: a.k + f * (b.k - a.k), b: a.b });
    }
  }
}
const kCross = stabMarkers.length ? Math.round(stabMarkers[0].k) : null;

// Limits from the data, equal pixel-per-unit scaling on the 16:9 mount
const allX = data.map((d) => d[REAL]);
const Y_MAX = Math.ceil(Math.max(1, ...data.map((d) => Math.abs(d[IMAG]))) * 1.005 * 10) / 10;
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
    pointHitRadius: 0,
    pointHoverRadius: 0,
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
    pointHitRadius: 0,
    pointHoverRadius: 0,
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
        borderCapStyle: "round",
        borderJoinStyle: "round",
        pointStyle: "line",
        pointRadius: 0,
        pointHitRadius: 14,
        pointHoverRadius: 6,
        pointHoverBackgroundColor: t.palette[i],
        tension: 0,
        tip: true,
      })),
      // Landmarks
      {
        label: "Open-loop poles",
        data: openLoopPoles,
        borderColor: t.ink,
        backgroundColor: "transparent",
        pointStyle: "crossRot",
        pointRadius: 12,
        pointHoverRadius: 12,
        pointBorderWidth: 3,
        showLine: false,
        tip: true,
      },
      {
        label: `Stability boundary (K = ${kCross})`,
        data: stabMarkers,
        borderColor: t.pageBg,
        backgroundColor: t.palette[4],
        pointStyle: "rectRot",
        pointRadius: 11,
        pointHoverRadius: 11,
        pointBorderWidth: 2,
        showLine: false,
        tip: true,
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
        const kTop = Math.max(...data.map((d) => d[GAIN]));
        const arrowSpec = branches.map((branch, i) => ({
          branch,
          color: t.palette[i],
          visible: chart.isDatasetVisible(zetaDatasets.length + omegaNDatasets.length + i),
          // Real-axis-only branch: arrow further along; complex branches: earlier in gain
          atK: (branch.every((p) => Math.abs(p.y) < 0.1) ? 0.58 : 0.3) * kTop,
        }));
        for (const { branch, color, visible, atK } of arrowSpec) {
          if (!visible) continue;
          const i0 = Math.max(0, branch.findIndex((p) => p.k >= atK));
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
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      tooltip: {
        filter: (item) => item.dataset.tip === true,
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        displayColors: false,
        callbacks: {
          title: (items) => items[0].raw.b,
          label: (item) => [
            `Real part: ${item.raw.x.toFixed(3)}`,
            `Imaginary part: ${item.raw.y.toFixed(3)}`,
            `Gain K: ${item.raw.k.toFixed(2)}`,
          ],
        },
      },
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
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: REAL,
          color: t.ink,
          font: { size: 16, weight: "500" },
        },
      },
      y: {
        type: "linear",
        min: Y_MIN,
        max: Y_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: IMAG,
          color: t.ink,
          font: { size: 16, weight: "500" },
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
