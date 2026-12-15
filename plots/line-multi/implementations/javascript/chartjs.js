// anyplot.ai
// line-multi: Multi-Line Comparison Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Day of Month"; // role: x
const FEATURES = ["Search", "Dashboard", "Mobile App", "API Calls"]; // role: y

// Data: replace this block with your own records, one object per row
// Daily active users for 4 product features over a 30-day month.
let seed = 7;
function lcg() {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
}

function trendSeries(base, drift, wiggle) {
  let value = base;
  return Array.from({ length: 30 }, (_, i) => {
    value += drift + (lcg() - 0.5) * wiggle;
    return Math.max(0, Math.round(value + Math.sin(i / 4) * wiggle * 1.5));
  });
}

const columns = [trendSeries(1200, 18, 60), trendSeries(900, 10, 50), trendSeries(600, 22, 40), trendSeries(1500, -6, 70)];
const data = columns[0].map((_, i) => ({ [DAY]: i + 1, ...Object.fromEntries(FEATURES.map((name, k) => [name, columns[k][i]])) }));

// Plot: reads only data and the constants above
const days = data.map((d) => d[DAY]);

// Where the first series and its closest rival (the last) swap order, so the
// crossover can be called out with enlarged markers.
const first = data.map((d) => d[FEATURES[0]]);
const rival = data.map((d) => d[FEATURES[FEATURES.length - 1]]);
const crossIdx = days.findIndex((_, i) => i > 0 && (first[i - 1] - rival[i - 1]) * (first[i] - rival[i]) < 0);
const markerRadii = days.map((_, i) => (i === crossIdx ? 7 : 2.5));

// The first series is primary (thickest, solid); the rest use distinct dash
// patterns so the trends stay distinguishable without color alone.
const dashes = [[], [10, 5], [2, 4], [10, 4, 2, 4]];
const widths = [4, 2.5, 2.5, 3];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: days,
    datasets: FEATURES.map((name, i) => ({
      label: name,
      data: data.map((d) => d[name]),
      borderColor: t.palette[i],
      backgroundColor: t.palette[i],
      borderWidth: widths[i],
      borderDash: dashes[i],
      pointRadius: i === 0 || i === FEATURES.length - 1 ? markerRadii : 2.5,
      pointHoverRadius: 5,
      tension: 0.3,
      fill: false,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "line-multi · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 24, boxHeight: 3, usePointStyle: false },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10 },
        grid: { display: false },
        title: { display: true, text: DAY, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: "Daily Active Users (count)", color: t.ink, font: { size: 16 } },
        beginAtZero: false,
      },
    },
  },
});
