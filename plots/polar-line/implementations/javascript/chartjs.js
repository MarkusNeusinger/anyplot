// anyplot.ai
// polar-line: Polar Line Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const THETA = "Direction (°)"; // role: theta
const RADII = ["Morning avg (mph)", "Afternoon avg (mph)"]; // role: radius

// Data: average wind speed (mph) by compass direction, morning vs afternoon
// Tiny fixed-seed LCG for deterministic jitter (browser has no seeded RNG).
let seed = 42;
const nextRandom = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const data = Array.from({ length: 36 }, (_, i) => {
  const degrees = i * 10;
  const morningJitter = (nextRandom() - 0.5) * 1;
  const afternoonJitter = (nextRandom() - 0.5) * 1;
  return {
    [THETA]: degrees,
    [RADII[0]]: Math.max(2, 6 + 3 * Math.cos((degrees - 225) * (Math.PI / 180)) + morningJitter),
    [RADII[1]]: Math.max(2, 7.5 + 3.5 * Math.cos((degrees - 90) * (Math.PI / 180)) + afternoonJitter),
  };
});

// Plot: reads only data and the constants above
// Chart.js has no continuous polar-line primitive; the "radar" chart type is a
// line plot in polar coordinates with evenly spaced angular axes: theta =
// direction, radius = magnitude, the line connects points in theta order.
const rows = data.filter((d) => d[THETA] != null).sort((a, b) => a[THETA] - b[THETA]);
const labelEvery = Math.max(1, Math.round(rows.length / 12));
const pointStyles = ["circle", "triangle", "rect", "rectRot", "star", "crossRot", "cross", "rectRounded"];

const datasets = RADII.map((name, i) => ({
  label: name,
  data: rows.map((d) => d[name] ?? null),
  borderColor: t.palette[i],
  pointBackgroundColor: t.palette[i],
  pointStyle: pointStyles[i % pointStyles.length],
  pointRadius: 4 + i,
  borderWidth: 3,
  backgroundColor: `${t.palette[i]}26`,
  fill: "origin",
  tension: 0,
}));

const peakAngle = (name) => {
  const valid = rows.filter((d) => d[name] != null);
  return valid.reduce((best, d) => (d[name] > best[name] ? d : best))[THETA];
};
const peakText = RADII.map((name) => `${String(name).split(" ")[0].toLowerCase()} ${peakAngle(name)}°`).join(", ");

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "radar",
  data: { labels: rows.map((d) => `${d[THETA]}°`), datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "polar-line · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: `Peak winds: ${peakText}`,
        color: t.inkSoft,
        font: { size: 15, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
        },
      },
    },
    scales: {
      r: {
        beginAtZero: true,
        angleLines: { color: t.grid },
        grid: { color: t.grid, circular: true },
        pointLabels: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (label, index) => (index % labelEvery === 0 ? label : ""),
        },
        ticks: {
          color: t.inkSoft,
          backdropColor: t.pageBg,
          backdropPadding: 2,
          z: 1,
          font: { size: 12 },
          callback: (value) => `${value} mph`,
        },
      },
    },
  },
});
