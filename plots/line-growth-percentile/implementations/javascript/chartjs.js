// anyplot.ai
// line-growth-percentile: Pediatric Growth Chart with Percentile Curves
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
// Fill opacity of the band below each percentile curve after P3: darker at the extremes, lighter near the median
const BAND_ALPHA = [0.22, 0.14, 0.08, 0.08, 0.14, 0.22];
// Imprint blue (#4467A3 = rgb 68,103,163) for boys' WHO reference bands
const B = "68,103,163";

// Columns: set these to your data's column names
const AGE = "Age (months)"; // role: age_months
const WEIGHT = "Weight (kg)"; // role: measurement
const PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]; // role: percentile_
const PATIENT_AGE = "Patient age (months)"; // role: patient_age
const PATIENT_VALUE = "Patient weight (kg)"; // role: patient_value

// Data: replace this block with your own records, one object per row
// WHO-approximate weight-for-age reference curves for boys, 0–36 months:
// piecewise-linear interpolation of WHO Child Growth Standards medians + SDs
const medianKnots = [
  [0, 3.3], [3, 5.8], [6, 7.9], [9, 9.2], [12, 9.6],
  [15, 10.2], [18, 10.9], [21, 11.5], [24, 12.2],
  [27, 12.7], [30, 13.3], [33, 13.8], [36, 14.3],
];
const sdKnots = [[0, 0.42], [6, 0.95], [12, 1.1], [24, 1.2], [36, 1.3]];
const zScores = [-1.88, -1.28, -0.67, 0, 0.67, 1.28, 1.88];
const interp = (month, knots) => {
  for (let i = 0; i < knots.length - 1; i++) {
    const [x0, y0] = knots[i];
    const [x1, y1] = knots[i + 1];
    if (month >= x0 && month <= x1) return y0 + ((y1 - y0) * (month - x0)) / (x1 - x0);
  }
  return knots[knots.length - 1][1];
};
// Well-child visit weights: starts near P50, trends toward P75–P90 by 36 m
const visits = { 0: 3.5, 1: 4.3, 2: 5.5, 4: 7.0, 6: 8.5, 9: 10.0, 12: 10.6, 15: 11.4, 18: 12.1, 24: 13.4, 30: 14.7, 36: 15.8 };
const data = Array.from({ length: 37 }, (_, month) => {
  const row = { [AGE]: month };
  PERCENTILES.forEach((p, i) => {
    row[p] = +(interp(month, medianKnots) + zScores[i] * interp(month, sdKnots)).toFixed(2);
  });
  row[PATIENT_AGE] = month in visits ? month : null;
  row[PATIENT_VALUE] = month in visits ? visits[month] : null;
  return row;
});

// Plot: reads only data and the constants above
const curve = (p) => data.map((d) => ({ x: d[AGE], y: d[p] }));
const visitRows = data.filter((d) => d[PATIENT_VALUE] != null);
const minAge = Math.min(...data.map((d) => d[AGE]));
const maxAge = Math.max(...data.map((d) => d[AGE]));
const top = Math.max(...PERCENTILES.flatMap((p) => data.map((d) => d[p])), ...visitRows.map((d) => d[PATIENT_VALUE]));
const bottom = Math.min(...PERCENTILES.flatMap((p) => data.map((d) => d[p])), ...visitRows.map((d) => d[PATIENT_VALUE]));
const medianIndex = Math.floor(PERCENTILES.length / 2); // the middle curve is the median
const P50 = PERCENTILES[medianIndex];
const patientIndex = PERCENTILES.length;

// Inline plugin: page background fill + right-margin percentile labels
const growthExtras = {
  id: "growthExtras",
  beforeDraw({ ctx, width, height }) {
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, width, height);
    ctx.restore();
  },
  afterDraw(chart) {
    const { ctx, scales: { x: xSc, y: ySc } } = chart;
    const rx = xSc.right + 12;
    ctx.save();
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    [...PERCENTILES].reverse().forEach((name) => {
      const yPx = ySc.getPixelForValue(data[data.length - 1][name]);
      ctx.font = name === P50 ? "bold 14px system-ui,sans-serif" : "14px system-ui,sans-serif";
      ctx.fillStyle = name === P50 ? t.ink : t.inkSoft;
      ctx.fillText(name, rx, yPx);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const TITLE = "line-growth-percentile · javascript · chartjs · anyplot.ai";
const titleSize = Math.max(16, Math.round(22 * Math.min(1.0, 67 / TITLE.length)));

new Chart(canvas, {
  type: "line",
  plugins: [growthExtras],
  data: {
    datasets: [
      // Percentile reference curves, ordered so fill:'-1' creates the adjacent bands
      ...PERCENTILES.map((p, i) => ({
        label: p === P50 ? `${p} (Median)` : p,
        data: curve(p),
        borderColor: p === P50 ? t.palette[2] : `rgba(${B},${Math.abs(i - medianIndex) > 1 ? 0.45 : 0.35})`,
        borderWidth: p === P50 ? 2.5 : 1,
        pointRadius: 0,
        pointStyle: "line",
        fill: i === 0 ? false : "-1",
        backgroundColor: i === 0 ? undefined : `rgba(${B},${BAND_ALPHA[i - 1]})`,
        tension: 0.4,
      })),
      // Individual patient trajectory (Imprint green, first categorical series)
      {
        label: "Patient weight",
        data: visitRows.map((d) => ({ x: d[PATIENT_AGE], y: d[PATIENT_VALUE] })),
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 2.5,
        pointRadius: 6,
        pointHoverRadius: 8,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        fill: false,
        tension: 0.3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 56, top: 18, left: 18, bottom: 18 } },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: titleSize, weight: "600" },
        padding: { bottom: 16 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          filter: (item) => item.datasetIndex === medianIndex || item.datasetIndex === patientIndex,
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: minAge,
        max: maxAge,
        title: { display: true, text: AGE, color: t.ink, font: { size: 15 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 3, callback: (v) => `${v}m` },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        min: Math.floor(bottom / 2) * 2,
        max: Math.ceil(top / 2) * 2,
        title: { display: true, text: WEIGHT, color: t.ink, font: { size: 15 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${v} kg` },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
