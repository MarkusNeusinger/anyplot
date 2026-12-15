// anyplot.ai
// heatmap-stripes-climate: Climate Warming Stripes
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: year
const ANOMALY = "Temperature anomaly (°C)"; // role: anomaly

// Data: replace this block with your own records, one object per row.
// Synthetic global-mean anomaly vs. a 1961-1990 baseline, 1850-2024, with an
// accelerating-warming shape and year-to-year noise (fixed-seed LCG).
const data = (() => {
  let state = 42;
  const random = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  return Array.from({ length: 175 }, (_, i) => ({
    [YEAR]: 1850 + i,
    [ANOMALY]: -0.4 + 1.65 * Math.pow(i / 174, 2.1) + (random() - 0.5) * 0.22,
  }));
})();

// Plot: reads only data and the constants above
// Symmetric limit around zero: equal anomalies get equal intensity.
const limit = Math.max(...data.map((d) => Math.abs(d[ANOMALY])).filter(Number.isFinite));

// Color at v (0..1) along [position, hex] stops, blended linearly in sRGB.
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
// Diverging ramp runs warm (low) to cool (high); flip so blue = cold on the left.
const stripeColors = data.map((d) => rampAt(t.divFields, 0.5 - d[ANOMALY] / (2 * limit)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels: data.map((d) => String(d[YEAR])),
    datasets: [
      {
        label: ANOMALY,
        data: data.map(() => 1),
        backgroundColor: stripeColors,
        borderColor: stripeColors,
        borderWidth: 1,
        borderSkipped: false,
        categoryPercentage: 1.0,
        barPercentage: 1.0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 4, bottom: 0, left: 0, right: 0 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-stripes-climate · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 10 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (items) => `${YEAR} ${data[items[0].dataIndex][YEAR]}`,
          label: (item) => `${ANOMALY}: ${data[item.dataIndex][ANOMALY].toFixed(2)}`,
        },
      },
    },
    scales: {
      x: { display: false, grid: { display: false } },
      y: { display: false, grid: { display: false }, min: 0, max: 1 },
    },
  },
});
