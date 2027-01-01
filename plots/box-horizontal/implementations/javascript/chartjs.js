// anyplot.ai
// box-horizontal: Horizontal Box Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Deterministic PRNG (LCG) + Box-Muller normal sampling
let seed = 7;
function lcg() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function randNormal(mean, sd) {
  const u1 = Math.max(lcg(), 1e-9);
  const u2 = lcg();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
}
function quantile(sorted, q) {
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  const next = sorted[base + 1] !== undefined ? sorted[base + 1] : sorted[base];
  return sorted[base] + (pos - base) * (next - sorted[base]);
}

// Columns: set these to your data's column names
const ENDPOINT = "Endpoint"; // role: categories
const RESPONSE = "Response Time (ms)"; // role: values

// Data: API response times by endpoint, one object per request
const endpointSpecs = [
  { label: "User Authentication API", mean: 45, sd: 8, n: 60 },
  { label: "Notification Dispatch Queue", mean: 60, sd: 12, n: 70 },
  { label: "Search Indexing Service", mean: 85, sd: 15, n: 65 },
  { label: "Payment Processing Gateway", mean: 120, sd: 25, n: 55 },
  { label: "Image Upload Handler", mean: 210, sd: 40, n: 50 },
  { label: "Legacy Report Generation", mean: 380, sd: 60, n: 45 },
];
const data = endpointSpecs.flatMap((spec) =>
  Array.from({ length: spec.n }, () => ({
    [ENDPOINT]: spec.label,
    [RESPONSE]: Math.max(1, randNormal(spec.mean, spec.sd)),
  }))
);

// Plot: box statistics per category, sorted by median (fastest first)
const endpoints = [...new Set(data.map((d) => d[ENDPOINT]))]
  .map((label) => {
    const times = data
      .filter((d) => d[ENDPOINT] === label && d[RESPONSE] != null)
      .map((d) => d[RESPONSE])
      .sort((a, b) => a - b);
    const q1 = quantile(times, 0.25);
    const q3 = quantile(times, 0.75);
    const lowerFence = q1 - 1.5 * (q3 - q1);
    const upperFence = q3 + 1.5 * (q3 - q1);
    const inRange = times.filter((v) => v >= lowerFence && v <= upperFence);
    return {
      label,
      q1,
      median: quantile(times, 0.5),
      q3,
      whiskerMin: inRange[0],
      whiskerMax: inRange[inRange.length - 1],
      outliers: times.filter((v) => v < lowerFence || v > upperFence),
    };
  })
  .sort((a, b) => a.median - b.median);

const allValues = endpoints.flatMap((e) => [e.whiskerMin, e.whiskerMax, ...e.outliers]);
const dataMin = Math.min(...allValues);
const dataMax = Math.max(...allValues);
const pad = (dataMax - dataMin) * 0.05;
const xMin = Math.max(0, Math.floor((dataMin - pad) / 20) * 20);
const xMax = Math.ceil((dataMax + pad) / 20) * 20;

// Whiskers, caps, median line and outlier points drawn over the floating bars
const boxPlotExtras = {
  id: "boxPlotExtras",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const meta = chart.getDatasetMeta(0);
    const xScale = chart.scales.x;
    ctx.save();
    ctx.lineCap = "round";

    endpoints.forEach((ep, i) => {
      const bar = meta.data[i];
      if (!bar) return;
      const centerY = bar.y;
      const capHalf = bar.height * 0.4;
      const xWhiskerMin = xScale.getPixelForValue(ep.whiskerMin);
      const xWhiskerMax = xScale.getPixelForValue(ep.whiskerMax);
      const xQ1 = xScale.getPixelForValue(ep.q1);
      const xQ3 = xScale.getPixelForValue(ep.q3);
      const xMedian = xScale.getPixelForValue(ep.median);

      // Whiskers and caps
      ctx.strokeStyle = t.ink;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(xWhiskerMin, centerY);
      ctx.lineTo(xQ1, centerY);
      ctx.moveTo(xQ3, centerY);
      ctx.lineTo(xWhiskerMax, centerY);
      ctx.moveTo(xWhiskerMin, centerY - capHalf);
      ctx.lineTo(xWhiskerMin, centerY + capHalf);
      ctx.moveTo(xWhiskerMax, centerY - capHalf);
      ctx.lineTo(xWhiskerMax, centerY + capHalf);
      ctx.stroke();

      // Median line in the page color for contrast against the saturated fill
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(xMedian, centerY - bar.height / 2);
      ctx.lineTo(xMedian, centerY + bar.height / 2);
      ctx.stroke();

      // Outliers
      ep.outliers.forEach((value) => {
        ctx.beginPath();
        ctx.arc(xScale.getPixelForValue(value), centerY, 6, 0, Math.PI * 2);
        ctx.fillStyle = t.palette[i];
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = t.pageBg;
        ctx.stroke();
      });
    });

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Horizontal floating bars (Q1 to Q3), the plugin draws the rest
new Chart(canvas, {
  type: "bar",
  data: {
    labels: endpoints.map((e) => e.label),
    datasets: [
      {
        label: "Interquartile range",
        data: endpoints.map((e) => [e.q1, e.q3]),
        backgroundColor: endpoints.map((_, i) => t.palette[i]),
        borderColor: t.ink,
        borderWidth: 2,
        borderRadius: 4,
        barPercentage: 0.5,
        categoryPercentage: 0.7,
      },
    ],
  },
  plugins: [boxPlotExtras],
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "box-horizontal · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label(item) {
            const ep = endpoints[item.dataIndex];
            const ms = (v) => `${Number(v.toFixed(2))} ms`;
            return [
              `Median: ${ms(ep.median)}`,
              `Interquartile range: ${ms(ep.q1)} to ${ms(ep.q3)}`,
              `Whiskers: ${ms(ep.whiskerMin)} to ${ms(ep.whiskerMax)}`,
              `Outliers: ${ep.outliers.length}`,
            ];
          },
        },
      },
    },
    scales: {
      x: {
        min: xMin,
        max: xMax,
        title: { display: true, text: RESPONSE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        title: { display: true, text: ENDPOINT, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
    },
  },
});
