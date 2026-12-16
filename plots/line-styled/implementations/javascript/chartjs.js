// anyplot.ai
// line-styled: Styled Line Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MINUTE = "Stress Test Duration (minutes)"; // role: x
const CORE = "Core"; // one series per value
const TEMP = "Core Temperature (°C)"; // role: y_

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);

// Each core ramps from a baseline to a plateau, with a little noise.
const coreSpecs = [
  { name: "Core 1", baseline: 46, rampRate: 0.75, plateau: 82, noiseScale: 1.2 },
  { name: "Core 2", baseline: 45, rampRate: 0.58, plateau: 74, noiseScale: 1.0 },
  { name: "Core 3", baseline: 47, rampRate: 0.44, plateau: 66, noiseScale: 1.4 },
  { name: "Core 4", baseline: 44, rampRate: 0.3, plateau: 58, noiseScale: 0.9 },
];
const data = coreSpecs.flatMap((s) =>
  Array.from({ length: 60 }, (_, minute) => {
    const ramp = Math.min(minute * s.rampRate, s.plateau - s.baseline);
    const noise = (rand() - 0.5) * s.noiseScale;
    return { [MINUTE]: minute, [CORE]: s.name, [TEMP]: Math.round((s.baseline + ramp + noise) * 10) / 10 };
  }),
);

// Plot: reads only data and the constants above
const minutes = [...new Set(data.map((d) => d[MINUTE]))];
const cores = [...new Set(data.map((d) => d[CORE]))];
const series = cores.map((core) => ({
  label: core,
  data: minutes.map((m) => data.find((d) => d[CORE] === core && d[MINUTE] === m)?.[TEMP] ?? null),
}));

// One style per core in order: solid, dashed, dotted, dash-dot. The dotted
// style uses a round cap with a wide gap so it reads as separate dots.
const styles = [
  { dash: [], cap: "butt", pointStyle: "circle" },
  { dash: [16, 8], cap: "butt", pointStyle: "rect" },
  { dash: [1, 9], cap: "round", pointStyle: "triangle" },
  { dash: [16, 8, 3, 8], cap: "butt", pointStyle: "rectRot" },
];
const LINE_WIDTH = 3.5;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Annotates the hottest core's final reading, a focal point for the story.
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
      backgroundColor: t.palette[i],
      borderDash: styles[i % styles.length].dash,
      borderCapStyle: styles[i % styles.length].cap,
      borderWidth: LINE_WIDTH,
      // Sparse markers every 15 minutes reinforce the dash pattern with a
      // distinct point shape per series.
      pointStyle: styles[i % styles.length].pointStyle,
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
        labels: {
          color: t.ink,
          font: { size: 16 },
          // Line samples long enough to show three periods of each pattern.
          usePointStyle: true,
          pointStyle: "line",
          pointStyleWidth: 90,
          generateLabels: (chart) =>
            chart.data.datasets.map((ds, i) => ({
              text: ds.label,
              datasetIndex: i,
              fillStyle: ds.borderColor,
              strokeStyle: ds.borderColor,
              fontColor: t.ink,
              lineWidth: LINE_WIDTH,
              lineDash: ds.borderDash,
              lineCap: ds.borderCapStyle,
              pointStyle: "line",
              pointStyleWidth: 90,
              hidden: !chart.isDatasetVisible(i),
            })),
        },
      },
    },
    scales: {
      x: {
        title: { display: true, text: MINUTE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10 },
        grid: { display: false },
      },
      y: {
        title: { display: true, text: TEMP, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
