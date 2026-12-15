// anyplot.ai
// line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: season
const YEAR = "Year";  // role: cycle
const TEMP = "Avg Monthly Temperature (°C)";  // role: value

// Data: replace this block with your own records, one object per row
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const BASE_TEMPS = [2.1, 4.3, 8.7, 14.2, 19.1, 23.8, 26.2, 25.4, 20.3, 13.9, 7.8, 2.9];
const N_YEARS = 20;
const YEAR_START = 2000;

// Park-Miller LCG: deterministic, no Math.random
let seed = 12345;
const rng = () => { seed = (seed * 48271) % 2147483647; return seed / 2147483647; };

// Monthly average temperatures over 20 years: warming trend plus noise
const data = MONTH_NAMES.flatMap((month, m) =>
  Array.from({ length: N_YEARS }, (_, y) => ({
    [MONTH]: month,
    [YEAR]: YEAR_START + y,
    [TEMP]: +(BASE_TEMPS[m] + (y / (N_YEARS - 1)) * 1.8 + (rng() - 0.5) * 2.4).toFixed(2),
  }))
);

// Plot: reads only data and the constants above
const GAP = 3;
const months = [...new Set(data.map((d) => d[MONTH]))];
const years = [...new Set(data.map((d) => d[YEAR]))].sort((a, b) => a - b);
const span = years.length - 1;
const groupStart = (g) => g * (years.length + GAP);

// One subseries per month: x is the group offset plus the year's position
const subseries = months.map((month, g) =>
  years.map((yr, i) => ({
    x: groupStart(g) + i,
    y: data.find((d) => d[MONTH] === month && d[YEAR] === yr)?.[TEMP] ?? null,
  }))
);
const known = subseries.map((s) => s.filter((p) => p.y != null).map((p) => p.y));
const means = known.map((v) => v.reduce((a, b) => a + b, 0) / v.length);

// Average warming over the record: per-month least-squares slope times the span
const warming = subseries
  .map((s) => {
    const pts = s.filter((p) => p.y != null).map((p) => [p.x - s[0].x, p.y]);
    const mx = pts.reduce((a, p) => a + p[0], 0) / pts.length;
    const my = pts.reduce((a, p) => a + p[1], 0) / pts.length;
    const sxy = pts.reduce((a, p) => a + (p[0] - mx) * (p[1] - my), 0);
    const sxx = pts.reduce((a, p) => a + (p[0] - mx) ** 2, 0);
    return (sxy / sxx) * span;
  })
  .reduce((a, b) => a + b, 0) / months.length;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const subDatasets = subseries.map((pts, g) => ({
  label: months[g],
  data: pts,
  showLine: true,
  tension: 0,
  borderColor: t.palette[0],
  backgroundColor: t.palette[0],
  borderWidth: 2,
  pointRadius: 3.5,
  pointHoverRadius: 0,
}));

// One 2-point line per month for the horizontal mean reference
const meanDatasets = means.map((mean, g) => ({
  label: `${months[g]} mean`,
  data: [{ x: groupStart(g), y: mean }, { x: groupStart(g) + span, y: mean }],
  showLine: true,
  tension: 0,
  borderColor: t.inkSoft,
  backgroundColor: "transparent",
  borderWidth: 2.5,
  pointRadius: 0,
}));

const TITLE = "Monthly Temperature Cycles · line-cycle-seasonal · javascript · chartjs · anyplot.ai";
const titleSize = Math.max(13, Math.round(22 * 67 / TITLE.length));
const SUBTITLE = `Upward slopes in every group reveal consistent +${warming.toFixed(1)}°C warming across all seasons (${years[0]}–${years[span]})`;

// Plugin: min-max range bands behind the lines, light dividers between groups
const groupPlugin = {
  id: "cycleGroups",
  beforeDatasetsDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    ctx.save();
    ctx.fillStyle = t.palette[0] + "14";
    known.forEach((vals, g) => {
      const x0 = x.getPixelForValue(groupStart(g));
      const x1 = x.getPixelForValue(groupStart(g) + span);
      const yTop = y.getPixelForValue(Math.max(...vals));
      const yBot = y.getPixelForValue(Math.min(...vals));
      ctx.fillRect(x0, yTop, x1 - x0, yBot - yTop);
    });
    ctx.restore();
  },
  afterDraw(chart) {
    const { ctx, chartArea, scales: { x } } = chart;
    ctx.save();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    for (let g = 1; g < months.length; g++) {
      const sepX = (x.getPixelForValue(groupStart(g - 1) + span) + x.getPixelForValue(groupStart(g))) / 2;
      ctx.beginPath();
      ctx.moveTo(sepX, chartArea.top);
      ctx.lineTo(sepX, chartArea.bottom);
      ctx.stroke();
    }
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  plugins: [groupPlugin],
  data: { datasets: [...subDatasets, ...meanDatasets] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 16, right: 30, bottom: 20, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: titleSize, weight: "600" },
        padding: { top: 8, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: SUBTITLE,
        color: t.inkSoft,
        font: { size: Math.max(11, Math.round(titleSize * 0.78)), style: "italic" },
        padding: { bottom: 14 },
      },
      legend: {
        display: true,
        labels: {
          color: t.ink,
          font: { size: 13 },
          boxWidth: 30,
          padding: 16,
          usePointStyle: true,
          generateLabels: () => [
            { text: "Annual subseries", pointStyle: "line", fillStyle: t.palette[0], strokeStyle: t.palette[0], fontColor: t.ink, lineWidth: 3, hidden: false, datasetIndex: 0 },
            { text: "Monthly mean", pointStyle: "line", fillStyle: t.inkSoft, strokeStyle: t.inkSoft, fontColor: t.ink, lineWidth: 3, hidden: false, datasetIndex: subDatasets.length },
          ],
        },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: groupStart(0) - 1,
        max: groupStart(months.length - 1) + years.length,
        // One tick per group, centred under it and named by its season
        afterBuildTicks(scale) {
          scale.ticks = months.map((_, g) => ({ value: groupStart(g) + span / 2 }));
        },
        ticks: {
          color: t.ink,
          font: { size: 14, weight: "bold" },
          maxRotation: 0,
          callback: (value) => months[Math.round((value - span / 2) / (years.length + GAP))],
        },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        ticks: {
          color: t.inkSoft,
          font: { size: 13 },
          callback: (v) => `${v.toFixed(0)}°C`,
        },
        grid: { color: t.grid },
        title: { display: true, text: TEMP, color: t.ink, font: { size: 14 } },
        border: { display: false },
      },
    },
  },
});
