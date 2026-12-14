// anyplot.ai
// biplot-pca: PCA Biplot with Scores and Loading Vectors
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-01

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURES = ["Alcohol", "Malic Acid", "Ash", "Alkalinity", "Phenols", "Flavanoids"]; // role: feature_
const CULTIVAR = "Cultivar"; // role: labels

// Data: replace this block with your own records, one object per row
// (synthetic wine measurements: six correlated features driven by two latent factors)
const data = (() => {
  let seed = 42;
  const lcg = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const randNormal = () => {
    const u1 = Math.max(lcg(), 1e-9);
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * lcg());
  };
  const coefs = [
    { base: 13.0, c1: 0.9, c2: 0.15, noise: 0.35 },
    { base: 2.4, c1: -0.7, c2: 0.25, noise: 0.4 },
    { base: 2.3, c1: 0.05, c2: 0.35, noise: 0.25 },
    { base: 19.5, c1: -0.55, c2: 0.6, noise: 1.2 },
    { base: 2.3, c1: 0.8, c2: -0.15, noise: 0.3 },
    { base: 2.0, c1: 0.85, c2: -0.2, noise: 0.3 },
  ];
  const cultivars = [
    { name: "Cultivar A", latent1: 1.3, latent2: 0.4 },
    { name: "Cultivar B", latent1: 0.0, latent2: -0.7 },
    { name: "Cultivar C", latent1: -1.3, latent2: 0.3 },
  ];
  const rows = [];
  cultivars.forEach((g) => {
    for (let i = 0; i < 20; i++) {
      const latent1 = g.latent1 + randNormal() * 0.5;
      const latent2 = g.latent2 + randNormal() * 0.5;
      const row = { [CULTIVAR]: g.name };
      FEATURES.forEach((name, k) => {
        const f = coefs[k];
        row[name] = f.base + f.c1 * latent1 + f.c2 * latent2 + randNormal() * f.noise;
      });
      rows.push(row);
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
// Jacobi eigenvalue decomposition of a symmetric matrix (no PCA in the core bundle)
function jacobiEigen(matrix) {
  const n = matrix.length;
  const A = matrix.map((row) => row.slice());
  const V = Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => (i === j ? 1 : 0)));
  for (let sweep = 0; sweep < 100; sweep++) {
    let off = 0;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) off += A[p][q] * A[p][q];
    if (off < 1e-12) break;
    for (let p = 0; p < n; p++) {
      for (let q = p + 1; q < n; q++) {
        if (Math.abs(A[p][q]) < 1e-14) continue;
        const theta = (A[q][q] - A[p][p]) / (2 * A[p][q]);
        const tan = (theta >= 0 ? 1 : -1) / (Math.abs(theta) + Math.sqrt(theta * theta + 1));
        const c = 1 / Math.sqrt(tan * tan + 1);
        const s = tan * c;
        const app = A[p][p];
        const aqq = A[q][q];
        const apq = A[p][q];
        A[p][p] = c * c * app - 2 * s * c * apq + s * s * aqq;
        A[q][q] = s * s * app + 2 * s * c * apq + c * c * aqq;
        A[p][q] = 0;
        A[q][p] = 0;
        for (let i = 0; i < n; i++) {
          if (i !== p && i !== q) {
            const aip = A[i][p];
            const aiq = A[i][q];
            A[i][p] = c * aip - s * aiq;
            A[p][i] = A[i][p];
            A[i][q] = s * aip + c * aiq;
            A[q][i] = A[i][q];
          }
        }
        for (let i = 0; i < n; i++) {
          const vip = V[i][p];
          const viq = V[i][q];
          V[i][p] = c * vip - s * viq;
          V[i][q] = s * vip + c * viq;
        }
      }
    }
  }
  return { values: A.map((row, i) => row[i]), vectors: V };
}

// Complete cases only: a missing value drops its row from the decomposition
const rows = data.filter((d) => FEATURES.every((f) => d[f] != null));
const nObs = rows.length;
const cultivars = [...new Set(rows.map((d) => d[CULTIVAR]))];

// Standardize each feature (correlation-based PCA)
const means = FEATURES.map((f) => rows.reduce((s, r) => s + r[f], 0) / nObs);
const stds = FEATURES.map((f, k) => Math.sqrt(rows.reduce((s, r) => s + (r[f] - means[k]) ** 2, 0) / (nObs - 1)) || 1);
const standardized = rows.map((r) => FEATURES.map((f, k) => (r[f] - means[k]) / stds[k]));

const corr = FEATURES.map((_, i) =>
  FEATURES.map((_, j) => standardized.reduce((s, z) => s + z[i] * z[j], 0) / (nObs - 1))
);
const { values: eigenvalues, vectors: eigenvectors } = jacobiEigen(corr);
const order = eigenvalues.map((_, i) => i).sort((a, b) => eigenvalues[b] - eigenvalues[a]);
const eigen1 = eigenvalues[order[0]];
const eigen2 = eigenvalues[order[1]];
const pc1Vec = eigenvectors.map((row) => row[order[0]]);
const pc2Vec = eigenvectors.map((row) => row[order[1]]);
const totalVariance = eigenvalues.reduce((s, v) => s + v, 0);
const pc1Pct = (eigen1 / totalVariance) * 100;
const pc2Pct = (eigen2 / totalVariance) * 100;

// Scores: observations projected onto PC1 / PC2
const scores = standardized.map((z) => ({
  x: z.reduce((s, v, k) => s + v * pc1Vec[k], 0),
  y: z.reduce((s, v, k) => s + v * pc2Vec[k], 0),
}));

// Loadings: correlation of each variable with each component, one common scale factor
const loadings = FEATURES.map((name, k) => ({
  name,
  x: pc1Vec[k] * Math.sqrt(eigen1),
  y: pc2Vec[k] * Math.sqrt(eigen2),
}));
const maxScoreAbs = Math.max(...scores.flatMap((s) => [Math.abs(s.x), Math.abs(s.y)]));
const magnitudes = loadings.map((l) => Math.hypot(l.x, l.y));
const loadingScale = (maxScoreAbs * 0.85) / Math.max(...magnitudes);
const scaledLoadings = loadings.map((l) => ({ name: l.name, x: l.x * loadingScale, y: l.y * loadingScale }));
const axisMax = Math.max(maxScoreAbs, loadingScale) * 1.2;

// Callout: the dominant loading and the cultivar whose centroid lies furthest along it
const dominantIdx = magnitudes.indexOf(Math.max(...magnitudes));
const dominantUnit = { x: loadings[dominantIdx].x / magnitudes[dominantIdx], y: loadings[dominantIdx].y / magnitudes[dominantIdx] };
const alignedCultivar = cultivars
  .map((c) => {
    const own = scores.filter((_, i) => rows[i][CULTIVAR] === c);
    const mx = own.reduce((s, p) => s + p.x, 0) / own.length;
    const my = own.reduce((s, p) => s + p.y, 0) / own.length;
    return { name: c, proj: mx * dominantUnit.x + my * dominantUnit.y };
  })
  .reduce((best, c) => (c.proj > best.proj ? c : best));

// Unit circle of the correlation biplot, in the same scale as the arrows
const circle = Array.from({ length: 73 }, (_, i) => [
  loadingScale * Math.cos((i / 72) * 2 * Math.PI),
  loadingScale * Math.sin((i / 72) * 2 * Math.PI),
]);

const axisStyle = (title) => ({
  title: { text: title, style: { color: t.inkSoft, fontSize: "16px" } },
  min: -axisMax,
  max: axisMax,
  startOnTick: false,
  endOnTick: false,
  lineWidth: 0,
  tickLength: 0,
  gridLineColor: t.grid,
  gridLineWidth: 1,
  gridLineDashStyle: "Dot",
  labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  plotLines: [{ value: 0, color: t.inkSoft, width: 1.5, zIndex: 1 }],
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // Plot-area pixels are only known after layout: make one data unit the same length on both axes
      // (round unit circle, true arrow angles), then give each arrow its head and a non-colliding label.
      load: function () {
        const chart = this;
        const xAxis = chart.xAxis[0];
        const yAxis = chart.yAxis[0];
        const ratio = yAxis.len / xAxis.len;
        const xMax = ratio >= 1 ? axisMax : axisMax / ratio;
        const yMax = ratio >= 1 ? axisMax * ratio : axisMax;
        xAxis.setExtremes(-xMax, xMax, false);
        yAxis.setExtremes(-yMax, yMax, false);
        const pxPerUnit = xAxis.len / (2 * xMax);

        // Label slots in pixels, spread apart vertically per side of the origin
        const slots = scaledLoadings.map((l, idx) => ({ idx, side: l.x >= 0 ? 1 : -1, y: -l.y * 1.12 * pxPerUnit }));
        [1, -1].forEach((side) => {
          const sorted = slots.filter((s) => s.side === side).sort((a, b) => a.y - b.y);
          for (let i = 1; i < sorted.length; i++) sorted[i].y = Math.max(sorted[i].y, sorted[i - 1].y + 16);
        });

        scaledLoadings.forEach((l, idx) => {
          const series = chart.get("arrow-" + idx);
          const angle = Math.atan2(-l.y, l.x);
          const headLen = (idx === dominantIdx ? 14 : 11) / pxPerUnit;
          const head = [-0.45, 0.45].map((da) => [
            l.x - headLen * Math.cos(angle + da),
            l.y + headLen * Math.sin(angle + da),
          ]);
          const slot = slots[idx];
          const dy = slot.y + l.y * 1.12 * pxPerUnit;
          series.setData(
            [
              [0, 0],
              {
                x: l.x,
                y: l.y,
                dataLabels: {
                  enabled: true,
                  format: l.name,
                  align: slot.side > 0 ? "left" : "right",
                  verticalAlign: "middle",
                  x: slot.side * 8,
                  y: dy,
                  allowOverlap: true,
                  crop: false,
                  overflow: "allow",
                  style: {
                    color: idx === dominantIdx ? t.ink : t.inkSoft,
                    fontSize: "14px",
                    fontWeight: idx === dominantIdx ? "700" : "600",
                    textOutline: "none",
                  },
                },
              },
              head[0],
              [l.x, l.y],
              head[1],
            ],
            false
          );
        });
        chart.redraw(false);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "biplot-pca · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Points: standardized wine-cultivar scores · Arrows: variable loadings (scaled) · Dashed: unit circle",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  caption: {
    text: "Strongest signal: " + FEATURES[dominantIdx] + " loads most heavily, aligning most closely with " + alignedCultivar.name,
    align: "left",
    style: { color: t.inkSoft, fontSize: "14px", fontStyle: "italic" },
  },
  xAxis: axisStyle("PC1 (" + pc1Pct.toFixed(1) + "%)"),
  yAxis: axisStyle("PC2 (" + pc2Pct.toFixed(1) + "%)"),
  legend: {
    enabled: true,
    verticalAlign: "bottom",
    title: { text: CULTIVAR, style: { color: t.inkSoft, fontSize: "14px", fontWeight: "600" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    scatter: { animation: false, states: { hover: { enabled: false } } },
    series: { animation: false },
  },
  series: [
    ...cultivars.map((c, ci) => ({
      type: "scatter",
      name: c,
      color: t.palette[ci % t.palette.length],
      zIndex: 2,
      data: scores.filter((_, i) => rows[i][CULTIVAR] === c),
      marker: { radius: 6, symbol: "circle", lineWidth: 0 },
    })),
    {
      type: "line",
      name: "Unit circle",
      color: t.inkSoft,
      lineWidth: 1,
      dashStyle: "Dash",
      opacity: 0.6,
      zIndex: 1,
      showInLegend: false,
      enableMouseTracking: false,
      cropThreshold: Infinity,
      marker: { enabled: false },
      data: circle,
    },
    ...scaledLoadings.map((l, idx) => ({
      type: "line",
      id: "arrow-" + idx,
      name: l.name,
      color: idx === dominantIdx ? t.ink : t.inkSoft,
      lineWidth: idx === dominantIdx ? 3.5 : 2,
      zIndex: 3,
      showInLegend: false,
      enableMouseTracking: false,
      cropThreshold: Infinity,
      marker: { enabled: false },
      data: [[0, 0], [l.x, l.y]],
    })),
  ],
});
