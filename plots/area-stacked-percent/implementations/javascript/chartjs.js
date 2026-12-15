// anyplot.ai
// area-stacked-percent: 100% Stacked Area Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: time
const PLATFORM = "Platform"; // role: category
const SHIPMENTS = "Shipments (million units)"; // role: value

// Data: smartphone OS shipments, 2015-2024, one row per year and platform;
// the plot normalizes each year to a percentage of its total.
const raw = {
  Android: [1160, 1250, 1320, 1335, 1295, 1120, 1130, 1000, 970, 980],
  iOS: [232, 216, 216, 218, 198, 200, 235, 226, 232, 235],
  "Windows Phone": [27, 6, 2, 0, 0, 0, 0, 0, 0, 0],
  BlackBerry: [5, 1, 0, 0, 0, 0, 0, 0, 0, 0],
  Other: [8, 6, 5, 4, 3, 3, 2, 2, 2, 2],
};
const data = Object.entries(raw).flatMap(([platform, units]) =>
  units.map((v, i) => ({ [YEAR]: 2015 + i, [PLATFORM]: platform, [SHIPMENTS]: v })),
);

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const platforms = [...new Set(data.map((d) => d[PLATFORM]))];
const yearlyTotals = years.map((y) =>
  data.filter((d) => d[YEAR] === y).reduce((sum, d) => sum + d[SHIPMENTS], 0),
);

const hexToRgba = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

const datasets = platforms.map((platform, i) => ({
  label: platform,
  data: years.map((y, j) => {
    const row = data.find((d) => d[YEAR] === y && d[PLATFORM] === platform);
    return row ? (row[SHIPMENTS] / yearlyTotals[j]) * 100 : null;
  }),
  backgroundColor: hexToRgba(t.palette[i], 0.75),
  borderColor: t.palette[i],
  // Dominant series (Android) gets a heavier stroke as the focal emphasis.
  borderWidth: i === 0 ? 3 : 1.5,
  pointRadius: 0,
  // Straight segments guarantee the 100%-stacked bands never overshoot
  // between the sampled years (a spline could dip below 0 or over 100).
  tension: 0,
  fill: i === 0 ? "origin" : "-1",
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title =
  "Smartphone OS Market Share · area-stacked-percent · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "line",
  data: { labels: years, datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { intersect: false, mode: "index" },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 6 },
      },
      subtitle: {
        display: true,
        text: `Annual global shipment share across ${platforms.length} platforms, ${years[0]}-${years[years.length - 1]}`,
        color: t.inkSoft,
        font: { size: 13, weight: "400", style: "italic" },
        padding: { bottom: 18 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 20, padding: 16 },
      },
      filler: { propagate: false },
    },
    scales: {
      x: {
        title: { display: true, text: YEAR, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
      y: {
        stacked: true,
        min: 0,
        max: 100,
        title: {
          display: true,
          text: "Market Share (%)",
          color: t.ink,
          font: { size: 16 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 20,
          callback: (value) => `${value}%`,
        },
        grid: { color: t.grid },
        border: { dash: [3, 4] },
      },
    },
  },
});
