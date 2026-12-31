// anyplot.ai
// andrews-curves: Andrews Curves for Multivariate Data
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CLUSTER = "Species"; // role: category
const MEASURES = ["Sepal length", "Sepal width", "Petal length", "Petal width"]; // role: variable_

// Data: replace this block with your own records, one object per row
// Three flower species modeled on the classic iris relationships:
// petals separate the clusters far more cleanly than sepals.
const data = (() => {
  // Fixed-seed LCG — the browser has no seeded RNG.
  let state = 42;
  const random = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const normal = (mean, std) => {
    const u1 = Math.max(random(), 1e-9);
    const u2 = random();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
  };
  const clusters = [
    { name: "Setosa", n: 20, means: [5.0, 3.4, 1.5, 0.25], stds: [0.35, 0.38, 0.17, 0.1] },
    { name: "Versicolor", n: 20, means: [5.9, 2.8, 4.3, 1.3], stds: [0.51, 0.31, 0.47, 0.2] },
    { name: "Virginica", n: 20, means: [6.6, 3.0, 5.6, 2.0], stds: [0.64, 0.32, 0.55, 0.27] },
  ];
  const rows = [];
  clusters.forEach((c) => {
    for (let i = 0; i < c.n; i++) {
      const row = { [CLUSTER]: c.name };
      MEASURES.forEach((m, j) => {
        row[m] = normal(c.means[j], c.stds[j]);
      });
      rows.push(row);
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[CLUSTER]))];

// Standardize each variable (z-score) across all rows so no single
// measurement dominates the Fourier expansion; a missing value sits at the mean.
const stats = MEASURES.map((m) => {
  const values = data.map((d) => d[m]).filter((v) => v != null);
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance = values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length;
  return { mean, std: Math.sqrt(variance) || 1 };
});
const zRows = data.map((d) => ({
  group: d[CLUSTER],
  z: MEASURES.map((m, j) => (d[m] == null ? 0 : (d[m] - stats[j].mean) / stats[j].std)),
}));

// Andrews curve: f(t) = z1/sqrt(2) + z2*sin(t) + z3*cos(t) + z4*sin(2t) + z5*cos(2t) + ...
function andrewsCurve(z, tt) {
  return z.reduce((sum, v, j) => {
    if (j === 0) return v / Math.SQRT2;
    const harmonic = Math.ceil(j / 2);
    return sum + v * (j % 2 === 1 ? Math.sin(harmonic * tt) : Math.cos(harmonic * tt));
  }, 0);
}

const numSamples = 100;
const tStep = (2 * Math.PI) / (numSamples - 1);
function curvePoints(z) {
  return Array.from({ length: numSamples }, (_, k) => {
    const tt = -Math.PI + k * tStep;
    return [tt, andrewsCurve(z, tt)];
  });
}

// Faint individual curves establish the density texture; each is linked to
// its group's bold centroid curve, so one legend click toggles all 21 curves.
const individualSeries = zRows.map((o) => ({
  type: "line",
  name: o.group,
  data: curvePoints(o.z),
  color: t.palette[groups.indexOf(o.group) % t.palette.length],
  opacity: 0.3,
  lineWidth: 1,
  linkedTo: `centroid-${groups.indexOf(o.group)}`,
  marker: { enabled: false },
  enableMouseTracking: false,
}));

// Bold per-cluster centroid curve keeps each group legible (and carries the
// legend) even where individual curves braid together in the densest band.
const centroidSeries = groups.map((group, groupIndex) => {
  const members = zRows.filter((o) => o.group === group);
  const centroidZ = MEASURES.map((_, j) => members.reduce((sum, o) => sum + o.z[j], 0) / members.length);
  return {
    type: "line",
    id: `centroid-${groupIndex}`,
    name: group,
    data: curvePoints(centroidZ),
    color: t.palette[groupIndex % t.palette.length],
    lineWidth: 3,
    zIndex: 5,
    showInLegend: true,
    marker: { enabled: false },
    enableMouseTracking: false,
  };
});

// y limits hug the drawn curves (with a small margin) instead of rounding out to the next tick
const allValues = [...individualSeries, ...centroidSeries].flatMap((s) => s.data.map((p) => p[1]));
const yLo = Math.min(...allValues);
const yHi = Math.max(...allValues);
const yPad = (yHi - yLo) * 0.04;

const piLabels = { [-Math.PI]: "-π", [-Math.PI / 2]: "-π/2", 0: "0", [Math.PI / 2]: "π/2", [Math.PI]: "π" };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    zooming: { type: "x" },
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "andrews-curves · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Standardized flower measurements as Fourier curves — similar observations trace similar shapes",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: {
      text: "t (Fourier parameter, -π to π)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: -Math.PI,
    max: Math.PI,
    startOnTick: false,
    endOnTick: false,
    tickPositions: Object.keys(piLabels)
      .map(Number)
      .sort((a, b) => a - b),
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return piLabels[this.value] ?? this.value.toFixed(2);
      },
    },
    lineWidth: 0,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
  },
  yAxis: {
    title: {
      text: "f(t) (curve value)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: yLo - yPad,
    max: yHi + yPad,
    startOnTick: false,
    endOnTick: false,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    lineWidth: 0,
    gridLineColor: t.grid,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false } } },
  },
  series: [...individualSeries, ...centroidSeries],
});
