// anyplot.ai
// andrews-curves: Andrews Curves for Multivariate Data
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: category
const VARIABLES = ["Acidity", "Sugar", "Alcohol", "pH", "Tannin"]; // role: variable_

// Data: replace this block with your own records, one object per row
// (one wine per row: its region and one numeric field per variable)
const data = (() => {
  // Deterministic PRNG (Box-Muller over a fixed-seed LCG)
  let seed = 42;
  const uniform = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const normal = (mean, std) => {
    const u1 = uniform() || 1e-9;
    const u2 = uniform();
    return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // [mean, std] per variable, in the order of VARIABLES
  const regions = [
    { name: "Bordeaux", params: [[6.5, 0.5], [2.2, 0.4], [12.8, 0.4], [3.3, 0.08], [7.4, 0.5]] },
    { name: "Rioja", params: [[7.8, 0.6], [3.0, 0.5], [13.5, 0.5], [3.5, 0.1], [5.6, 0.5]] },
    { name: "Chianti", params: [[7.1, 0.5], [4.4, 0.7], [12.2, 0.35], [3.4, 0.07], [6.5, 0.45]] },
  ];
  const winesPerRegion = 20;
  const rows = [];
  regions.forEach((region) => {
    for (let i = 0; i < winesPerRegion; i++) {
      const row = { [REGION]: region.name };
      VARIABLES.forEach((v, k) => {
        row[v] = normal(...region.params[k]);
      });
      rows.push(row);
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const regionNames = [...new Set(data.map((d) => d[REGION]))];
const regionColor = Object.fromEntries(regionNames.map((name, i) => [name, t.palette[i]]));

// Standardize each variable (z-score) so no dimension dominates the curve.
const stats = VARIABLES.map((v) => {
  const values = data.map((d) => d[v]).filter((x) => x != null);
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance = values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length;
  return { mean, std: Math.sqrt(variance) };
});
const standardized = data.map((d) => ({
  region: d[REGION],
  z: VARIABLES.map((v, k) => (d[v] == null ? null : (d[v] - stats[k].mean) / stats[k].std)),
}));

// Andrews curve: f(t) = z1/√2 + z2·sin(t) + z3·cos(t) + z4·sin(2t) + z5·cos(2t) + …
const N_POINTS = 121;
const T_MIN = -Math.PI;
const T_MAX = Math.PI;
const andrewsCurve = (z) => {
  const points = [];
  for (let i = 0; i < N_POINTS; i++) {
    const tt = T_MIN + ((T_MAX - T_MIN) * i) / (N_POINTS - 1);
    let f = 0;
    z.forEach((c, k) => {
      if (c == null) return;
      const harmonic = Math.ceil(k / 2);
      if (k === 0) f += c / Math.SQRT2;
      else f += c * (k % 2 === 1 ? Math.sin(harmonic * tt) : Math.cos(harmonic * tt));
    });
    points.push({ x: tt, y: f });
  }
  return points;
};

// Per-region mean of the standardized variables: the curve of a "typical" wine
// of that region, so cluster separation is an explicit visual claim.
const regionMeans = regionNames.map((name) => {
  const members = standardized.filter((w) => w.region === name);
  return {
    name,
    z: VARIABLES.map((_, k) => {
      const vals = members.map((w) => w.z[k]).filter((x) => x != null);
      return vals.reduce((a, b) => a + b, 0) / vals.length;
    }),
  };
});

const withAlpha = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

const individualDatasets = standardized.map((w) => ({
  label: w.region,
  data: andrewsCurve(w.z),
  borderColor: withAlpha(regionColor[w.region], 0.32),
  borderWidth: 1.1,
  pointRadius: 0,
  tension: 0,
  fill: false,
  order: 0,
}));

// Bold, fully-opaque region-mean curves drawn on top (higher `order`) of the
// translucent individual curves, and placed first so the legend-dedup filter
// below picks their solid swatch instead of a faint individual one.
const meanDatasets = regionMeans.map((m) => ({
  label: m.name,
  data: andrewsCurve(m.z),
  borderColor: regionColor[m.name],
  borderWidth: 3.5,
  pointStyle: "line",
  pointRadius: 0,
  tension: 0,
  fill: false,
  order: 1,
}));

const datasets = [...meanDatasets, ...individualDatasets];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "andrews-curves · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Bold lines trace each region's average wine — at t = -π/2 Rioja lies near 2, Bordeaux and Chianti near -1",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: {
        // A click on a region toggles the mean and all of its wines together.
        onClick: (e, item, legend) => {
          const chart = legend.chart;
          const label = item.text;
          const hide = chart.isDatasetVisible(item.datasetIndex);
          chart.data.datasets.forEach((d, i) => {
            if (d.label === label) chart.setDatasetVisibility(i, !hide);
          });
          chart.update();
        },
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item, chartData) =>
            chartData.datasets.findIndex((d) => d.label === item.text) === item.datasetIndex,
        },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: T_MIN,
        max: T_MAX,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: Math.PI / 2,
          callback: (value) => {
            const ratio = value / Math.PI;
            if (Math.abs(ratio) < 0.01) return "0";
            if (Math.abs(ratio - 1) < 0.01) return "π";
            if (Math.abs(ratio + 1) < 0.01) return "-π";
            if (Math.abs(ratio - 0.5) < 0.01) return "π/2";
            if (Math.abs(ratio + 0.5) < 0.01) return "-π/2";
            return "";
          },
        },
        grid: { color: t.grid },
        title: { display: true, text: "t (radians)", color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: "Andrews curve f(t)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
