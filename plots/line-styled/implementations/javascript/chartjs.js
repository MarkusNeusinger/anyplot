// anyplot.ai
// line-styled: Styled Line Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MINUTE = "Stress Test Duration (minutes)";  // role: x
const CORES = ["Core 1", "Core 2", "Core 3", "Core 4"];  // role: y_
const Y_TITLE = "Core Temperature (°C)";

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);

const params = [
  { baseline: 46, rampRate: 0.75, plateau: 82, noiseScale: 1.2 },
  { baseline: 45, rampRate: 0.58, plateau: 74, noiseScale: 1.0 },
  { baseline: 47, rampRate: 0.44, plateau: 66, noiseScale: 1.4 },
  { baseline: 44, rampRate: 0.3, plateau: 58, noiseScale: 0.9 },
];
const columns = params.map((c) =>
  Array.from({ length: 60 }, (_, minute) => {
    const ramp = Math.min(minute * c.rampRate, c.plateau - c.baseline);
    const noise = (rand() - 0.5) * c.noiseScale;
    return Math.round((c.baseline + ramp + noise) * 10) / 10;
  })
);
const data = columns[0].map((_, minute) => ({
  [MINUTE]: minute,
  ...Object.fromEntries(CORES.map((name, k) => [name, columns[k][minute]])),
}));

// Plot: reads only data and the constants above
const minutes = data.map((d) => d[MINUTE]);

// Dash patterns tuned so each style stays distinguishable even when the
// chart is scaled down: the dotted style uses a round cap with a wide gap
// (reads as separated dots, not a near-solid line) and the dash-dot gaps
// are enlarged so the dot doesn't merge into the dashes.
const styles = [
  { borderDash: [], cap: "butt", pointStyle: "circle" },
  { borderDash: [16, 8], cap: "butt", pointStyle: "rect" },
  { borderDash: [1, 9], cap: "round", pointStyle: "triangle" },
  { borderDash: [16, 8, 3, 8], cap: "butt", pointStyle: "rectRot" },
];

const series = CORES.map((name, i) => ({
  label: name,
  data: data.map((d) => d[name]),
  ...styles[i % styles.length],
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Annotates the hottest core's final reading, read from the drawn point.
const peakAnnotationPlugin = {
  id: "peakAnnotation",
  afterDatasetsDraw(chart) {
    const last = (s) => s.data[s.data.length - 1];
    const hottest = series.reduce((best, s, i) => (last(s) > last(series[best]) ? i : best), 0);
    const point = chart.getDatasetMeta(hottest).data[series[hottest].data.length - 1];
    if (!point) return;
    const { ctx } = chart;
    ctx.save();
    ctx.font = "600 15px sans-serif";
    ctx.fillStyle = t.palette[hottest];
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(`${series[hottest].label} hottest · ${last(series[hottest]).toFixed(1)}°C`, point.x + 12, point.y);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    labels: minutes,
    datasets: series.map((s, i) => ({
      label: s.label,
      data: s.data,
      borderColor: t.palette[i],
      backgroundColor: "transparent",
      borderDash: s.borderDash,
      borderCapStyle: s.cap,
      borderWidth: 3.5,
      // Sparse markers every 15 minutes: a distinct point shape per series
      pointStyle: s.pointStyle,
      pointRadius: (ctx) => (ctx.dataIndex % 15 === 0 ? 6 : 0),
      pointBackgroundColor: t.palette[i],
      pointBorderColor: t.palette[i],
      pointHoverRadius: 6,
      tension: 0.25,
    })),
  },
  plugins: [peakAnnotationPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { right: 260 },
    },
    plugins: {
      title: {
        display: true,
        text: "line-styled · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 24 },
      },
      legend: {
        position: "top",
        // boxHeight 0 collapses the swatch to a line sample that carries the dash pattern
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 64, boxHeight: 0 },
      },
    },
    scales: {
      x: {
        title: { display: true, text: MINUTE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10 },
        grid: { display: false },
      },
      y: {
        title: { display: true, text: Y_TITLE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
