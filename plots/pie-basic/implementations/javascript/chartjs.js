// anyplot.ai
// pie-basic: Basic Pie Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// --- Color helpers ----------------------------------------------------------
const hexToRgb = (h) => [
  parseInt(h.slice(1, 3), 16),
  parseInt(h.slice(3, 5), 16),
  parseInt(h.slice(5, 7), 16),
];
const relLuminance = ([r, g, b]) => {
  const norm = [r, g, b].map((c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * norm[0] + 0.7152 * norm[1] + 0.0722 * norm[2];
};

// Columns: set these to your data's column names
const CLOUD = "Provider"; // role: category
const SHARE = "Market share (%)"; // role: value

// Data — invented cloud-infrastructure market shares with invented provider
// names, in descending share, "Others" pinned at the end as the catch-all
// bucket.
const data = [
  { [CLOUD]: "Cumulane", [SHARE]: 31 },
  { [CLOUD]: "Ironvale", [SHARE]: 25 },
  { [CLOUD]: "Selbrook", [SHARE]: 11 },
  { [CLOUD]: "Duncaster", [SHARE]: 4 },
  { [CLOUD]: "Arbelline", [SHARE]: 3 },
  { [CLOUD]: "Others", [SHARE]: 26 },
];

// Plot
const labels = data.map((d) => d[CLOUD]);
const shares = data.map((d) => d[SHARE]);

// Imprint palette positions 1→6 — first slice (the leader) is brand green.
// Every slice keeps its own palette position, identical in both themes.
const sliceRgb = shares.map((_, i) => hexToRgb(t.palette[i % t.palette.length]));
const sliceColors = sliceRgb.map(([r, g, b]) => `rgb(${r}, ${g}, ${b})`);

// Per-slice label color: white on dark wedges, dark ink on light wedges.
// Threshold 0.3 routes the lavender and cyan wedges to dark ink.
const labelColors = sliceRgb.map((rgb) =>
  relLuminance(rgb) > 0.3 ? "#1A1A17" : "#FAF8F1",
);

// Spec invites a slight explode on the largest (or smallest) slice. Pulling
// the leader out by a constant pixel offset draws the eye without distorting
// angle. Chart.js moves a slice by a quarter of the offset, so 64 is ~16 px.
const maxIdx = shares.indexOf(Math.max(...shares));
const sliceOffsets = shares.map((_, i) => (i === maxIdx ? 64 : 0));
const HOVER_LIFT = 14;

const total = shares.reduce((a, b) => a + b, 0);

// Custom plugin — percent label at each slice's geometric midpoint. Slivers
// (< 5%) get their label outside the circle, joined to the wedge by a short
// leader line, so every slice carries its percentage without crowding.
const percentLabels = {
  id: "percentLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const meta = chart.getDatasetMeta(0);
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font =
      '600 26px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';
    meta.data.forEach((arc, i) => {
      const pct = (shares[i] / total) * 100;
      const mid = (arc.startAngle + arc.endAngle) / 2;
      const cos = Math.cos(mid);
      const sin = Math.sin(mid);
      if (pct < 5) {
        const edge = arc.outerRadius;
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(arc.x + cos * (edge - 4), arc.y + sin * (edge - 4));
        ctx.lineTo(arc.x + cos * (edge + 36), arc.y + sin * (edge + 36));
        ctx.stroke();
        ctx.fillStyle = t.ink;
        ctx.textAlign = cos < 0 ? "right" : "left";
        ctx.fillText(
          `${pct.toFixed(0)}%`,
          arc.x + cos * (edge + 46),
          arc.y + sin * (edge + 46),
        );
        ctx.textAlign = "center";
        return;
      }
      const r = (arc.innerRadius + arc.outerRadius) / 2;
      ctx.fillStyle = labelColors[i];
      ctx.fillText(`${pct.toFixed(0)}%`, arc.x + cos * r, arc.y + sin * r);
    });
    ctx.restore();
  },
};

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "pie",
  data: {
    labels,
    datasets: [
      {
        label: "Market share",
        data: shares,
        backgroundColor: sliceColors,
        borderColor: t.pageBg,
        borderWidth: 3,
        offset: sliceOffsets,
        // Hover replaces the offset, so add the lift to each slice's own offset
        // to keep the exploded slice moving outward.
        hoverOffset: (ctx) => sliceOffsets[ctx.dataIndex] + HOVER_LIFT,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 24, right: 24, bottom: 24, left: 110 } },
    plugins: {
      title: {
        display: true,
        text: "pie-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 34, weight: "500" },
        padding: { top: 4, bottom: 36 },
      },
      legend: {
        position: "right",
        align: "center",
        labels: {
          color: t.ink,
          font: { size: 24 },
          boxWidth: 26,
          boxHeight: 20,
          padding: 20,
          generateLabels: (chart) => {
            const data = chart.data;
            const arr = data.datasets[0].data;
            return data.labels.map((label, i) => ({
              text: `${label} — ${arr[i]}%`,
              fillStyle: data.datasets[0].backgroundColor[i],
              strokeStyle: data.datasets[0].backgroundColor[i],
              fontColor: t.ink,
              lineWidth: 0,
              index: i,
            }));
          },
        },
      },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        padding: 12,
        titleFont: { size: 14, weight: "600" },
        bodyFont: { size: 13 },
        displayColors: false,
        callbacks: {
          label: (ctx) => `${ctx.parsed}% of global spend`,
        },
      },
    },
  },
  plugins: [percentLabels],
});
