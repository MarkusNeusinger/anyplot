// anyplot.ai
// scatter-constellation-diagram: Digital Modulation Constellation Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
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

// Symmetric axis limits around the origin, about 50% beyond the outermost ideal point
const extent = Math.max(...idealPoints.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y))));
const lim = Math.ceil(extent * 1.5);

// Integer ticks, so the ideal levels and the decision boundaries each sit on a tick
const integerTicks = (scale) => {
  const ticks = [];
  for (let v = Math.ceil(scale.min); v <= Math.floor(scale.max); v++) ticks.push({ value: v });
  scale.ticks = ticks;
};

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
  order: 2,
  pointRadius: 0,
  fill: false,
  tension: 0,
});
const boundaries = [
  ...midpoints(idealPoints.map((p) => p.x)).map((v) => boundaryLine({ x: v, y: -3 * lim }, { x: v, y: 3 * lim })),
  ...midpoints(idealPoints.map((p) => p.y)).map((v) => boundaryLine({ x: -3 * lim, y: v }, { x: 3 * lim, y: v })),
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
        order: 1,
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
        order: 0,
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
          boxWidth: 16,
          boxHeight: 16,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        type: 'linear',
        min: -lim,
        max: lim,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        afterBuildTicks: integerTicks,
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
        ticks: { color: t.inkSoft, font: { size: 14 } },
        afterBuildTicks: integerTicks,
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
      // Equal aspect: widen the longer axis range until one unit spans the same pixels on x and y
      id: 'equalAspect',
      afterLayout(chart) {
        const { chartArea: ca, scales } = chart;
        const w = ca.right - ca.left;
        const h = ca.bottom - ca.top;
        const kx = Math.max(w / h, 1);
        const ky = Math.max(h / w, 1);
        if (Math.abs(scales.x.max - lim * kx) < 1e-6 && Math.abs(scales.y.max - lim * ky) < 1e-6) return;
        chart._fitRounds = (chart._fitRounds || 0) + 1;
        if (chart._fitRounds > 4) return;
        for (const [axis, k] of [['x', kx], ['y', ky]]) {
          scales[axis].options.min = -lim * k;
          scales[axis].options.max = lim * k;
        }
        chart.update('none');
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
