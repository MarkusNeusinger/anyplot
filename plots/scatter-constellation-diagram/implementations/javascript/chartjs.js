// anyplot.ai
// scatter-constellation-diagram: Digital Modulation Constellation Diagram
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const I = "In-Phase (I)";  // role: i
const Q = "Quadrature (Q)";  // role: q
const IDEAL_I = "Ideal I";  // role: ideal_i
const IDEAL_Q = "Ideal Q";  // role: ideal_q

// Data: replace this block with your own records, one object per received symbol
// 16-QAM on the {-3,-1,+1,+3}² grid, 800 symbols with Gaussian noise (sigma = 0.20)
const data = (() => {
  // Deterministic LCG (seed 42): no Math.random() in the render harness
  let seed = 42;
  const lcg = () => {
    seed = (1664525 * seed + 1013904223) >>> 0;
    return seed / 0x100000000;
  };
  const randn = () => Math.sqrt(-2 * Math.log(Math.max(lcg(), 1e-10))) * Math.cos(2 * Math.PI * lcg());
  const levels = [-3, -1, 1, 3];
  const grid = levels.flatMap((q) => levels.map((i) => ({ i, q })));
  const sigma = 0.2;
  return Array.from({ length: 800 }, () => {
    const p = grid[Math.floor(lcg() * grid.length)];
    return { [I]: p.i + randn() * sigma, [Q]: p.q + randn() * sigma, [IDEAL_I]: p.i, [IDEAL_Q]: p.q };
  });
})();

// Plot: reads only data and the constants above
const received = data.map((d) => ({ x: d[I], y: d[Q] }));
const seen = new Set();
const idealPoints = [];
for (const d of data) {
  const key = `${d[IDEAL_I]},${d[IDEAL_Q]}`;
  if (!seen.has(key)) {
    seen.add(key);
    idealPoints.push({ x: d[IDEAL_I], y: d[IDEAL_Q] });
  }
}

// Symmetric axis limits around the origin, 50% beyond the outermost ideal point
const extent = Math.max(...idealPoints.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y))));
const lim = extent * 1.5;

// Decision boundaries run midway between neighbouring ideal levels on each axis
const midpoints = (vals) => {
  const u = [...new Set(vals)].sort((a, b) => a - b);
  return u.slice(1).map((v, k) => (v + u[k]) / 2);
};
const boundaryLine = (a, b) => ({
  type: 'line',
  label: '',
  data: [a, b],
  borderColor: t.inkSoft,
  borderWidth: 1.5,
  borderDash: [8, 5],
  pointRadius: 0,
  fill: false,
  tension: 0,
});
const boundaries = [
  ...midpoints(idealPoints.map((p) => p.x)).map((v) => boundaryLine({ x: v, y: -lim }, { x: v, y: lim })),
  ...midpoints(idealPoints.map((p) => p.y)).map((v) => boundaryLine({ x: -lim, y: v }, { x: lim, y: v })),
];

// RMS EVM: error vector power against the mean ideal power
const errPower = data.reduce((s, d) => s + (d[I] - d[IDEAL_I]) ** 2 + (d[Q] - d[IDEAL_Q]) ** 2, 0) / data.length;
const refPower = data.reduce((s, d) => s + d[IDEAL_I] ** 2 + d[IDEAL_Q] ** 2, 0) / data.length;
const evmPct = (Math.sqrt(errPower / refPower) * 100).toFixed(1);

// Mount
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// Chart
new Chart(canvas, {
  type: 'scatter',
  data: {
    datasets: [
      {
        label: 'Received Symbols',
        data: received,
        backgroundColor: t.palette[0] + '80',
        borderColor: t.inkSoft,
        borderWidth: 0.5,
        pointRadius: 5,
        pointHoverRadius: 5,
      },
      {
        label: 'Ideal Points (16-QAM)',
        data: idealPoints,
        backgroundColor: '#AE3030',
        borderColor: '#AE3030',
        pointStyle: 'cross',
        pointRadius: 12,
        pointBorderWidth: 4,
        pointHoverRadius: 12,
      },
      ...boundaries,
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 20 },
    plugins: {
      title: {
        display: true,
        text: 'scatter-constellation-diagram · javascript · chartjs · anyplot.ai',
        color: t.ink,
        font: { size: 22 },
        padding: { top: 8, bottom: 14 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item) => item.text !== '',
          usePointStyle: true,
          pointStyleWidth: 14,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        type: 'linear',
        min: -lim,
        max: lim,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1 },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: I,
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        type: 'linear',
        min: -lim,
        max: lim,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1 },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: Q,
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
  plugins: [
    {
      id: 'bgFill',
      beforeDraw(chart) {
        const { ctx } = chart;
        ctx.save();
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(0, 0, chart.width, chart.height);
        ctx.restore();
      },
    },
    {
      // Force inner chartArea to a square so the I/Q geometry is preserved 1:1
      id: 'squareAspect',
      afterLayout(chart) {
        const ca = chart.chartArea;
        const w = ca.right - ca.left;
        const h = ca.bottom - ca.top;
        if (w > h) {
          const d = (w - h) / 2;
          ca.left += d;
          ca.right -= d;
        } else if (h > w) {
          const d = (h - w) / 2;
          ca.top += d;
          ca.bottom -= d;
        }
      },
    },
    {
      id: 'evmLabel',
      afterDraw(chart) {
        const { ctx, chartArea } = chart;
        const fontFamily = Chart.defaults.font.family || 'sans-serif';
        ctx.save();
        ctx.font = `bold 17px ${fontFamily}`;
        ctx.fillStyle = t.ink;
        ctx.textAlign = 'right';
        ctx.textBaseline = 'top';
        ctx.fillText(`EVM = ${evmPct}%`, chartArea.right - 12, chartArea.top + 12);
        ctx.restore();
      },
    },
  ],
});
