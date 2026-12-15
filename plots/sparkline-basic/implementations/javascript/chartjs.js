// anyplot.ai
// sparkline-basic: Basic Sparkline
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SESSIONS = "Daily sessions"; // role: values

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  let level = 8200;
  return Array.from({ length: 45 }, () => {
    level = Math.max(level + (rand() - 0.42) * 260, 4000);
    return { [SESSIONS]: Math.round(level) };
  });
})();

// Plot: reads only data and the constants above
const values = data.map((d) => d[SESSIONS]).filter((v) => v != null);
const dataMin = Math.min(...values);
const dataMax = Math.max(...values);
const lastIndex = data.length - 1;
const minIndex = data.findIndex((d) => d[SESSIONS] === dataMin);
const maxIndex = data.findIndex((d) => d[SESSIONS] === dataMax);
const isMark = (i) => i === lastIndex || i === minIndex || i === maxIndex;
const yPad = (dataMax - dataMin) * 0.12;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: data.map((_, i) => i + 1),
    datasets: [
      {
        label: SESSIONS,
        data: data.map((d) => d[SESSIONS]),
        borderColor: t.palette[0],
        borderWidth: 3,
        fill: false,
        tension: 0,
        pointRadius: data.map((_, i) => (isMark(i) ? 10 : 0)),
        pointHoverRadius: data.map((_, i) => (isMark(i) ? 10 : 0)),
        pointBackgroundColor: data.map((_, i) => (i === lastIndex ? t.palette[0] : t.amber)),
        pointBorderColor: data.map((_, i) => (i === lastIndex ? t.pageBg : t.ink)),
        pointBorderWidth: 3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 40, bottom: 20, left: 30 } },
    plugins: {
      title: {
        display: true,
        text: "sparkline-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 30 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { display: false },
      y: { display: false, min: dataMin - yPad, max: dataMax + yPad },
    },
  },
});
