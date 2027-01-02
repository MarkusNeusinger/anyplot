// anyplot.ai
// gauge-activity-rings: Activity Rings Progress Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === "dark";

// A hex colour as an rgba() string with the given alpha
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: metric
const VALUE = "Value"; // role: value
const GOAL = "Goal"; // role: goal
const UNIT = "Unit";

// Data: replace this block with your own records, one object per row (daily fitness summary)
const data = [
  { [METRIC]: "Move", [VALUE]: 420, [GOAL]: 600, [UNIT]: "kcal" },
  { [METRIC]: "Exercise", [VALUE]: 38, [GOAL]: 30, [UNIT]: "min" },
  { [METRIC]: "Stand", [VALUE]: 9, [GOAL]: 12, [UNIT]: "hr" },
];

// Plot: reads only data and the constants above
// Theme-adaptive track opacity: the dark page absorbs translucent colours
const trackAlpha = isDark ? 0.28 : 0.15;
const fractionOf = (d) => d[VALUE] / d[GOAL];
// One Imprint colour per ring; rings past the eighth fall back to the soft ink
const ringColors = data.map((_, i) => t.palette[i] ?? t.inkSoft);

const datasets = data.map((d, i) => {
  const fraction = Math.min(fractionOf(d), 1);
  return {
    label: d[METRIC],
    data: [fraction, 1 - fraction],
    backgroundColor: [ringColors[i], hexToRgba(ringColors[i], trackAlpha)],
    borderWidth: 0,
  };
});

// Plain average of the shares the legend prints (a ring beyond its goal counts in full)
const avgPct = Math.round((data.reduce((sum, d) => sum + fractionOf(d), 0) / data.length) * 100);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Plugin: center summary + round caps
const centerTextPlugin = {
  id: "centerText",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const cx = (chartArea.left + chartArea.right) / 2;
    const cy = (chartArea.top + chartArea.bottom) / 2;

    // Soft radial glow behind the percentage, sized to the hole of the innermost ring
    const inner = chart.getDatasetMeta(data.length - 1).data[0];
    const glowR = inner.innerRadius * 0.95;
    ctx.save();
    const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, glowR);
    grad.addColorStop(0, hexToRgba(t.palette[0], isDark ? 0.22 : 0.14));
    grad.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, glowR, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Center percentage and sub-label
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "bold 62px system-ui, sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText(`${avgPct}%`, cx, cy - 28);
    ctx.font = "20px system-ui, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.fillText("avg. complete", cx, cy + 30);
    ctx.restore();

    // Half-round caps of the full ring width, centred on each partial ring's start and end angle.
    // A ring at or beyond its goal stays a closed ring with no caps, so it has no seam.
    data.forEach((d, i) => {
      if (fractionOf(d) >= 1) return;
      const arc = chart.getDatasetMeta(i).data[0];
      if (!arc) return;
      const capR = (arc.outerRadius - arc.innerRadius) / 2;
      const midR = (arc.outerRadius + arc.innerRadius) / 2;
      ctx.save();
      ctx.fillStyle = ringColors[i];
      [arc.startAngle, arc.endAngle].forEach((angle) => {
        ctx.beginPath();
        ctx.arc(arc.x + midR * Math.cos(angle), arc.y + midR * Math.sin(angle), capR, 0, Math.PI * 2);
        ctx.fill();
      });
      ctx.restore();
    });
  },
};

new Chart(canvas, {
  type: "doughnut",
  plugins: [centerTextPlugin],
  data: {
    labels: ["Progress", "Remaining"],
    datasets,
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    rotation: 0,
    circumference: 360,
    cutout: "42%",
    layout: { padding: { left: 36, right: 36, top: 4, bottom: 8 } },
    plugins: {
      title: {
        display: true,
        text: "gauge-activity-rings · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 16, bottom: 16 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 19 },
          padding: 24,
          usePointStyle: true,
          pointStyle: "circle",
          generateLabels() {
            return data.map((d, i) => {
              const fraction = fractionOf(d);
              return {
                text: `${d[METRIC]} · ${d[VALUE]}/${d[GOAL]} ${d[UNIT]} · ${Math.round(fraction * 100)}%`,
                fillStyle: ringColors[i],
                fontColor: t.ink,
                strokeStyle: "transparent",
                lineWidth: 0,
                hidden: false,
                datasetIndex: i,
                pointStyle: "circle",
              };
            });
          },
        },
      },
      tooltip: {
        backgroundColor: t.elevated ?? t.bg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        titleFont: { size: 18 },
        bodyFont: { size: 16 },
        callbacks: {
          title: (items) => data[items[0].datasetIndex][METRIC],
          label: (item) => {
            const d = data[item.datasetIndex];
            return `${d[VALUE]}/${d[GOAL]} ${d[UNIT]} · ${Math.round(fractionOf(d) * 100)}%`;
          },
        },
      },
    },
  },
});
