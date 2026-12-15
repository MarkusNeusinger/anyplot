// anyplot.ai
// scatter-categorical: Categorical Scatter Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Imprint palette colour with transparency, so overlapping points stay visible
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Columns: set these to your data's column names
const SPEND = "Monthly Spend ($)"; // role: x
const VISITS = "Visit Frequency (visits/month)"; // role: y
const SEGMENT = "Segment"; // role: category

// Data: replace this block with your own records, one object per row
// Customer segments: monthly spend vs. visit frequency, deterministic fixed-seed LCG
const data = (() => {
  let seed = 20260905;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const gauss = (mean, spread) => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * spread;
  };
  const segments = [
    { name: "Budget", spend: 35, spendSpread: 12, visits: 2.2, visitSpread: 0.9 },
    { name: "Regular", spend: 85, spendSpread: 18, visits: 4.5, visitSpread: 1.2 },
    { name: "Premium", spend: 160, spendSpread: 25, visits: 6.8, visitSpread: 1.4 },
    { name: "VIP", spend: 260, spendSpread: 30, visits: 9.5, visitSpread: 1.6 },
  ];
  const rows = [];
  for (const seg of segments) {
    for (let p = 0; p < 35; p++) {
      rows.push({
        [SPEND]: Math.max(5, gauss(seg.spend, seg.spendSpread)),
        [VISITS]: Math.max(0.2, gauss(seg.visits, seg.visitSpread)),
        [SEGMENT]: seg.name,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const shapes = ["circle", "triangle", "rect", "rectRot"]; // redundant, colourblind-safe channel
const groups = [...new Set(data.map((d) => d[SEGMENT]))];
const datasets = groups.map((group, i) => ({
  label: group,
  data: data.filter((d) => d[SEGMENT] === group).map((d) => ({ x: d[SPEND], y: d[VISITS] })),
  backgroundColor: hexToRgba(t.palette[i % t.palette.length], 0.8),
  borderColor: "#FFFFFF",
  borderWidth: 1,
  pointStyle: shapes[i % shapes.length],
  pointRadius: 9,
  pointHoverRadius: 11,
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "scatter-categorical · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true },
      },
    },
    scales: {
      x: {
        title: { display: true, text: SPEND, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        title: { display: true, text: VISITS, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        beginAtZero: true,
      },
    },
  },
});
