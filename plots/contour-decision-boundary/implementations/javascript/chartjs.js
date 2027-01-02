// anyplot.ai
// contour-decision-boundary: Decision Boundary Classifier Visualization
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X1 = "Vibration amplitude (z-score)"; // role: X1
const X2 = "Vibration frequency (z-score)"; // role: X2
const CLASS = "Class"; // role: y

// Seeded LCG + Gaussian via Box-Muller, so the sample is reproducible
let lcgState = 42;
const rand = () => {
  lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
  return lcgState / 4294967296;
};
const gaussian = () => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};

// Data: two interleaving crescents (make_moons-style), 220 points
const perMoon = 110;
const noiseStd = 0.18;
const moon = (i) => (Math.PI * i) / (perMoon - 1);
const data = [
  ...Array.from({ length: perMoon }, (_, i) => ({
    [X1]: Math.cos(moon(i)) + gaussian() * noiseStd,
    [X2]: Math.sin(moon(i)) + gaussian() * noiseStd,
    [CLASS]: "Normal",
  })),
  ...Array.from({ length: perMoon }, (_, i) => ({
    [X1]: 1 - Math.cos(moon(i)) + gaussian() * noiseStd,
    [X2]: 0.5 - Math.sin(moon(i)) + gaussian() * noiseStd,
    [CLASS]: "Faulty",
  })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[X1] != null && d[X2] != null && d[CLASS] != null);
const classes = [...new Set(rows.map((d) => d[CLASS]))];
const labelIdx = rows.map((d) => classes.indexOf(d[CLASS]));
const px = rows.map((d) => d[X1]);
const py = rows.map((d) => d[X2]);

// k-NN classifier (majority vote on squared Euclidean distance)
const K = Math.min(15, rows.length);
const knnPredict = (x, y) => {
  const dists = px.map((v, i) => ({ d: (x - v) ** 2 + (y - py[i]) ** 2, c: labelIdx[i] }));
  dists.sort((a, b) => a.d - b.d);
  const votes = new Array(classes.length).fill(0);
  for (let i = 0; i < K; i++) votes[dists[i].c]++;
  return votes.indexOf(Math.max(...votes));
};
const trainPred = px.map((x, i) => knnPredict(x, py[i]));

// Vote share of every class on a mesh over the feature space; the plugin below
// interpolates it per pixel, so the boundary is a smooth curve, not mesh steps.
const pad = 0.5;
const xMin = Math.min(...px) - pad;
const xMax = Math.max(...px) + pad;
const yMin = Math.min(...py) - pad;
const yMax = Math.max(...py) + pad;
const nx = 160;
const ny = 160;
const share = classes.map(() => new Float32Array(nx * ny));
for (let j = 0; j < ny; j++) {
  const y = yMin + ((yMax - yMin) * j) / (ny - 1);
  for (let i = 0; i < nx; i++) {
    const x = xMin + ((xMax - xMin) * i) / (nx - 1);
    const dists = px.map((v, n) => ({ d: (x - v) ** 2 + (y - py[n]) ** 2, c: labelIdx[n] }));
    dists.sort((a, b) => a.d - b.d);
    for (let n = 0; n < K; n++) share[dists[n].c][j * nx + i] += 1 / K;
  }
}

// A few 3x3 box-blur passes turn the 1/K vote steps into a smooth field, so the
// 0.5 level set between classes is a smooth curve.
for (let pass = 0; pass < 4; pass++) {
  share.forEach((g, k) => {
    const src = Float32Array.from(g);
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        let sum = 0;
        for (let dj = -1; dj <= 1; dj++) {
          for (let di = -1; di <= 1; di++) {
            const jj = Math.min(Math.max(j + dj, 0), ny - 1);
            const ii = Math.min(Math.max(i + di, 0), nx - 1);
            sum += src[jj * nx + ii];
          }
        }
        share[k][j * nx + i] = sum / 9;
      }
    }
  });
}

const hexToRgb =(hex) => [1, 3, 5].map((s) => parseInt(hex.slice(s, s + 2), 16));
// Past the eighth class the palette is used up; the rest take the neutral ink
const colors = classes.map((_, i) => t.palette[i] ?? t.inkSoft);
const regionAlpha = Math.round(0.25 * 255);

// Chart.js has no filled-contour type: this plugin paints the predicted class of
// every device pixel (bilinear vote shares, argmax) beneath the points.
const decisionRegionPlugin = {
  id: "decisionRegions",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    const ratio = ctx.canvas.width / chart.width;
    const w = Math.round((chartArea.right - chartArea.left) * ratio);
    const h = Math.round((chartArea.bottom - chartArea.top) * ratio);
    const off = document.createElement("canvas");
    off.width = w;
    off.height = h;
    const octx = off.getContext("2d");
    const img = octx.createImageData(w, h);
    const rgb = colors.map(hexToRgb);
    for (let r = 0; r < h; r++) {
      const gy = Math.min(Math.max((1 - (r + 0.5) / h) * (ny - 1), 0), ny - 1 - 1e-9);
      const j = Math.floor(gy);
      const fy = gy - j;
      for (let c = 0; c < w; c++) {
        const gx = Math.min(Math.max(((c + 0.5) / w) * (nx - 1), 0), nx - 1 - 1e-9);
        const i = Math.floor(gx);
        const fx = gx - i;
        let best = 0;
        let bestV = -1;
        for (let k = 0; k < classes.length; k++) {
          const g = share[k];
          const v =
            g[j * nx + i] * (1 - fx) * (1 - fy) +
            g[j * nx + i + 1] * fx * (1 - fy) +
            g[(j + 1) * nx + i] * (1 - fx) * fy +
            g[(j + 1) * nx + i + 1] * fx * fy;
          if (v > bestV) {
            bestV = v;
            best = k;
          }
        }
        const o = (r * w + c) * 4;
        img.data[o] = rgb[best][0];
        img.data[o + 1] = rgb[best][1];
        img.data[o + 2] = rgb[best][2];
        img.data[o + 3] = regionAlpha;
      }
    }
    octx.putImageData(img, 0, 0);
    ctx.drawImage(off, chartArea.left, chartArea.top, chartArea.right - chartArea.left, chartArea.bottom - chartArea.top);
  },
};

// Misclassified triangles get the lower `order`, which Chart.js draws last (on top)
const pointsOf = (k, wrong) =>
  rows.flatMap((d, i) => (labelIdx[i] === k && (trainPred[i] !== k) === wrong ? [{ x: px[i], y: py[i] }] : []));
const datasets = [
  ...classes.map((c, k) => ({
    label: c,
    data: pointsOf(k, false),
    backgroundColor: colors[k],
    borderColor: t.pageBg,
    borderWidth: 1.5,
    pointStyle: "circle",
    order: 1,
    pointRadius: 9,
    pointHoverRadius: 9,
  })),
  ...classes.map((c, k) => ({
    label: `${c} (misclassified)`,
    data: pointsOf(k, true),
    backgroundColor: colors[k],
    borderColor: t.ink,
    borderWidth: 2,
    pointStyle: "triangle",
    order: 0,
    pointRadius: 10,
    pointHoverRadius: 10,
  })),
];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [decisionRegionPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "contour-decision-boundary · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 16 },
      },
      legend: { position: "top", labels: { color: t.ink, font: { size: 15 }, usePointStyle: true, pointStyleWidth: 16 } },
    },
    scales: {
      x: {
        min: xMin,
        max: xMax,
        title: { display: true, text: X1, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        min: yMin,
        max: yMax,
        title: { display: true, text: X2, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
