// anyplot.ai
// line-basic: Basic Line Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-06

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: x
const TEMP = "Mean monthly temperature, Berlin";  // role: y

// Deterministic LCG so the monthly noise is reproducible across renders (seed = 42)
let seed = 42;
const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 0x100000000; };

// Data: Berlin monthly mean temperature, Jan 2024 - Dec 2025 (two full seasonal cycles)
const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const data = Array.from({ length: 24 }, (_, i) => {
  const seasonal = 10 + 12 * Math.cos((2 * Math.PI * (i - 6)) / 12);
  const noise = (rand() - 0.5) * 1.6;
  return {
    [MONTH]: `${monthNames[i % 12]} '${24 + Math.floor(i / 12)}`,
    [TEMP]: +(seasonal + noise).toFixed(1),
  };
});

// Plot: reads only data and the constants above
// Mount canvas into the harness container
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: data.map((d) => d[MONTH]),
    datasets: [{
      label: TEMP,
      data: data.map((d) => d[TEMP]),
      borderColor: t.palette[0],
      borderWidth: 3.5,
      pointRadius: 5,
      pointHoverRadius: 7,
      pointBackgroundColor: t.palette[0],
      pointBorderColor: t.pageBg,
      pointBorderWidth: 1.5,
      tension: 0,
      fill: false,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 16, right: 48, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "line-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 32, weight: "600" },
        padding: { top: 8, bottom: 28 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 18 },
          maxRotation: 0,
          autoSkip: true,
          autoSkipPadding: 24,
        },
        grid: { display: false },
        border: { display: false },
        title: {
          display: true,
          text: MONTH,
          color: t.ink,
          font: { size: 22 },
          padding: { top: 12 },
        },
      },
      y: {
        ticks: {
          color: t.inkSoft,
          font: { size: 18 },
          callback: (v) => `${v}°C`,
        },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: TEMP,
          color: t.ink,
          font: { size: 22 },
          padding: { bottom: 12 },
        },
      },
    },
  },
});
