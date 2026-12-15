// anyplot.ai
// recurrence-basic: Recurrence Plot for Nonlinear Time Series
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-10

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time index"; // role: time
const STATE = "State"; // role: value
const SHARE = "Threshold (share of state range)"; // role: threshold

// Data: logistic map x_{n+1} = r * x_n * (1 - x_n) in its chaotic regime (r = 3.9), x_0 = 0.4
const data = Array.from({ length: 200 }, (_, i) => ({
  [TIME]: i,
  [STATE]: [...Array(i)].reduce((x) => 3.9 * x * (1 - x), 0.4),
  [SHARE]: 0.16,
}));

// Plot: a pair (i, j) recurs when |x_i - x_j| is below a threshold given as a share of the state range
const states = data.map((d) => d[STATE]);
const n = data.length;
const epsilon = data[0][SHARE] * (Math.max(...states) - Math.min(...states));
const pairs = [];
for (let i = 0; i < n; i++) {
  for (let j = 0; j < n; j++) {
    if (Math.abs(states[i] - states[j]) < epsilon) {
      // cell centre, so each square fills one unit cell of the axes
      pairs.push({ x: data[i][TIME] + 0.5, y: data[j][TIME] + 0.5 });
    }
  }
}

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        data: pairs,
        backgroundColor: t.palette[0],
        borderWidth: 0,
        pointStyle: "rect",
        // a "rect" point is 2 * radius / sqrt(2) wide; size it to one cell plus a hair to avoid seams
        radius: (c) => {
          const area = c.chart.chartArea; // undefined during the first layout pass
          return area ? ((area.right - area.left) / n + 0.5) / Math.SQRT2 : 2;
        },
        hoverRadius: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "recurrence-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 12, bottom: 18 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: n,
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 6 },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
        title: { display: true, text: `${TIME} i`, color: t.ink, font: { size: 16 }, padding: { top: 8 } },
      },
      y: {
        type: "linear",
        min: 0,
        max: n,
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 6 },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
        title: { display: true, text: `${TIME} j`, color: t.ink, font: { size: 16 }, padding: { bottom: 8 } },
      },
    },
  },
});
