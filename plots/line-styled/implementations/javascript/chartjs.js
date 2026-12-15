// anyplot.ai
// line-styled: Styled Line Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MINUTE = "Stress Test Duration (minutes)"; // role: x
const CORE = "Core"; // role: extra
const TEMPERATURE = "Core Temperature (°C)"; // role: y_

// Data: synthetic CPU core temperatures, deterministic
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);

// One record per core and minute: baseline, ramp rate, plateau and noise scale per core
const coreSpecs = [
  { name: "Core 1", baseline: 46, rampRate: 0.75, plateau: 82, noiseScale: 1.2 },
  { name: "Core 2", baseline: 45, rampRate: 0.58, plateau: 74, noiseScale: 1.0 },
  { name: "Core 3", baseline: 47, rampRate: 0.44, plateau: 66, noiseScale: 1.4 },
  { name: "Core 4", baseline: 44, rampRate: 0.3, plateau: 58, noiseScale: 0.9 },
];
const data = coreSpecs.flatMap((c) =>
  Array.from({ length: 60 }, (_, minute) => {
    const ramp = Math.min(minute * c.rampRate, c.plateau - c.baseline);
    const noise = (rand() - 0.5) * c.noiseScale;
    return { [MINUTE]: minute, [CORE]: c.name, [TEMPERATURE]: Math.round((c.baseline + ramp + noise) * 10) / 10 };
  }),
);

// Plot
const minutes = [...new Set(data.map((d) => d[MINUTE]))];
const cores = [...new Set(data.map((d) => d[CORE]))];

// Dash patterns tuned so each style stays distinguishable even when the
// chart is scaled down to a mobile thumbnail: the dotted style uses a round
// cap with a wide gap (reads as separated dots, not a near-solid line) and
// the dash-dot gaps are enlarged so the dot doesn't merge into the dashes.
const styles = [
  { borderDash: [], cap: "butt", pointStyle: "circle" },
  { borderDash: [16, 8], cap: "butt", pointStyle: "rect" },
  { borderDash: [1, 9], cap: "round", pointStyle: "triangle" },
  { borderDash: [16, 8, 3, 8], cap: "butt", pointStyle: "rectRot" },
];
const series = cores.map((core, i) => ({
  label: core,
  data: minutes.map((m) => data.find((d) => d[CORE] === core && d[MINUTE] === m)?.[TEMPERATURE] ?? null),
  ...styles[i],
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Custom Chart.js plugin (afterDatasetsDraw) that annotates the hottest
// core's final reading as a focal point.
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

// --- Chart -----------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    labels: minutes,
    datasets: series.map((s, i) => ({
      label: s.label,
      data: s.data,
      borderColor: t.palette[i],
      backgroundColor: t.palette[i],
      borderDash: s.borderDash,
      borderCapStyle: s.cap,
      borderWidth: 3.5,
      // Sparse markers every 15 minutes reinforce the dash pattern with a
      // distinct point shape per series, so style stays legible even when
      // the dash pattern itself compresses at small thumbnail scales.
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
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 40 },
      },
    },
    scales: {
      x: {
        title: { display: true, text: MINUTE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10 },
        grid: { display: false },
      },
      y: {
        title: { display: true, text: TEMPERATURE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
