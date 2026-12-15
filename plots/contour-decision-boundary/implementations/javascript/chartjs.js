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

// Mesh grid over the feature space, classified to paint decision regions
const pad = 0.5;
const xMin = Math.min(...px) - pad;
const xMax = Math.max(...px) + pad;
const yMin = Math.min(...py) - pad;
const yMax = Math.max(...py) + pad;
const nx = 200;
const ny = 200;
const stepX = (xMax - xMin) / (nx - 1);
const stepY = (yMax - yMin) / (ny - 1);

// Each mesh point becomes an exact cell-sized rectangle so the plugin below
// tiles the decision regions with no gaps and no overlap.
const cells = classes.map(() => []);
for (let i = 0; i < nx; i++) {
  const x = xMin + stepX * i;
  for (let j = 0; j < ny; j++) {
    const y = yMin + stepY * j;
    cells[knnPredict(x, y)].push({
      x0: x - stepX / 2,
      x1: x + stepX / 2,
      y0: y - stepY / 2,
      y1: y + stepY / 2,
    });
  }
}

const hexToRgba = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};
// Past the eighth class the palette is used up; the rest take the neutral ink
const colors = classes.map((_, i) => t.palette[i] ?? t.inkSoft);
const fills = colors.map((c) => hexToRgba(c, 0.25));

// Chart.js has no filled-contour type: painting exact pixel rectangles from
// the scales at draw time gives a seamless region fill beneath the points.
const decisionRegionPlugin = {
  id: "decisionRegions",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.beginPath();
    ctx.rect(chartArea.left, chartArea.top, chartArea.right - chartArea.left, chartArea.bottom - chartArea.top);
    ctx.clip();
    cells.forEach((group, k) => {
      ctx.fillStyle = fills[k];
      for (const c of group) {
        const x0 = scales.x.getPixelForValue(c.x0);
        const x1 = scales.x.getPixelForValue(c.x1);
        const y0 = scales.y.getPixelForValue(c.y0);
        const y1 = scales.y.getPixelForValue(c.y1);
        ctx.fillRect(Math.min(x0, x1), Math.min(y0, y1), Math.abs(x1 - x0), Math.abs(y1 - y0));
      }
    });
    ctx.restore();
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
