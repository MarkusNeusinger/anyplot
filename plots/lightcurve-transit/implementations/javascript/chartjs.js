// anyplot.ai
// lightcurve-transit: Astronomical Light Curve
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PHASE = "Orbital Phase";  // role: time
const PERIOD = "Orbital Period (days)";  // role: period
const FLUX = "Relative Flux";  // role: flux
const FLUX_ERR = "Flux Error";  // role: flux_err
const MODEL = "Transit Model";  // role: model_flux

// Data: 320 phase-folded photometric measurements plus a dense model grid (rows with no flux)
const data = (() => {
  // Deterministic 31-bit LCG (seed 1337) with Box-Muller Gaussian noise
  let seed = 1337;
  const rand = () => {
    seed = (seed * 214013 + 2531011) & 0x7fffffff;
    return seed / 0x80000000;
  };
  const randn = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-10))) * Math.cos(2 * Math.PI * rand());
  // Quadratic limb-darkened transit profile: 1.08% deep, ingress/egress 0.015 wide
  const depth = 0.0108, half = 0.042, ing = 0.015;
  const model = (ph) => {
    const a = Math.abs(ph);
    if (a >= half) return 1.0;
    if (a <= half - ing) return 1.0 - depth * (1.0 - 0.07 * (a / (half - ing)) ** 2);
    const u = (a - (half - ing)) / ing;
    return 1.0 - 0.93 * depth * (1.0 - u * u);
  };
  const nObs = 320;
  const obs = Array.from({ length: nObs }, (_, i) => {
    const ph = Math.max(-0.499, Math.min(0.499, -0.5 + i / nObs + (rand() - 0.5) * 0.5 / nObs));
    const err = 0.0016 + rand() * 0.0012;
    return { [PHASE]: ph, [PERIOD]: 3.52, [FLUX]: model(ph) + randn() * err, [FLUX_ERR]: err, [MODEL]: model(ph) };
  });
  const grid = Array.from({ length: 800 }, (_, i) => {
    const ph = -0.5 + i / 799;
    return { [PHASE]: ph, [PERIOD]: 3.52, [FLUX]: null, [FLUX_ERR]: null, [MODEL]: model(ph) };
  });
  return obs.concat(grid);
})();

// Plot: reads only data and the constants above
const obsData = data
  .filter((d) => d[FLUX] != null)
  .map((d) => ({ x: d[PHASE], y: d[FLUX], err: d[FLUX_ERR] ?? 0 }))
  .sort((a, b) => a.x - b.x);
const modelData = data
  .filter((d) => d[MODEL] != null)
  .map((d) => ({ x: d[PHASE], y: d[MODEL] }))
  .sort((a, b) => a.x - b.x);
const phases = data.map((d) => d[PHASE]);
const xMin = Math.min(...phases);
const xMax = Math.max(...phases);
const baseline = Math.max(...modelData.map((p) => p.y));
const inTransit = modelData.filter((p) => p.y < baseline);
const winLo = Math.min(...inTransit.map((p) => p.x));
const winHi = Math.max(...inTransit.map((p) => p.x));

// Plugin: canvas background + transit region shading + per-point error bars
Chart.register({
  id: 'lightcurveExtras',
  beforeDraw({ ctx, width, height }) {
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, width, height);
    ctx.restore();
  },
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales: { x: xSc, y: ySc } } = chart;
    ctx.save();
    ctx.beginPath();
    ctx.rect(chartArea.left, chartArea.top, chartArea.width, chartArea.height);
    ctx.clip();

    // Semi-transparent transit window shading (the model's in-transit phase range)
    const x1 = xSc.getPixelForValue(winLo);
    const x2 = xSc.getPixelForValue(winHi);
    ctx.fillStyle = t.palette[0] + (window.ANYPLOT_THEME === 'dark' ? '40' : '1a');
    ctx.fillRect(x1, chartArea.top, x2 - x1, chartArea.height);

    // Dashed baseline at out-of-transit flux = 1.0
    const y0 = ySc.getPixelForValue(baseline);
    ctx.strokeStyle = t.inkSoft + '60';
    ctx.lineWidth = 1;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(chartArea.left, y0);
    ctx.lineTo(chartArea.right, y0);
    ctx.stroke();

    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales: { y: ySc } } = chart;
    const meta = chart.getDatasetMeta(0);
    if (meta.hidden) return;

    ctx.save();
    ctx.beginPath();
    ctx.rect(chartArea.left, chartArea.top, chartArea.width, chartArea.height);
    ctx.clip();
    ctx.strokeStyle = t.inkSoft + 'a0';
    ctx.lineWidth   = 1.5;
    const CAP = 3.5;

    obsData.forEach((d, i) => {
      const pt = meta.data[i];
      if (!pt) return;
      const px  = pt.x;
      const py1 = ySc.getPixelForValue(d.y + d.err);
      const py2 = ySc.getPixelForValue(d.y - d.err);
      ctx.beginPath(); ctx.moveTo(px, py1);       ctx.lineTo(px, py2);       ctx.stroke();
      ctx.beginPath(); ctx.moveTo(px - CAP, py1); ctx.lineTo(px + CAP, py1); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(px - CAP, py2); ctx.lineTo(px + CAP, py2); ctx.stroke();
    });

    ctx.restore();
  },
});

// Mount canvas into harness-provided #container
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

const TITLE    = 'lightcurve-transit · javascript · chartjs · anyplot.ai';
const titleSize = Math.max(16, Math.round(22 * Math.min(1.0, 67 / TITLE.length)));

new Chart(canvas, {
  type: 'scatter',
  data: {
    datasets: [
      {
        label: 'Photometric data',
        data: obsData,
        type: 'scatter',
        backgroundColor: t.palette[0] + 'bb',
        borderColor:     t.palette[0],
        borderWidth: 0.5,
        pointRadius: 3,
        pointHoverRadius: 4,
        order: 2,
      },
      {
        label: 'Transit model',
        data: modelData,
        type: 'line',
        borderColor:     t.palette[1],
        backgroundColor: 'transparent',
        borderWidth: 3.5,
        pointRadius: 0,
        pointStyle: 'line',
        tension: 0.2,
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 20, top: 10 } },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: titleSize, weight: '500' },
        padding: { bottom: 16 },
      },
      legend: {
        position: 'top',
        align: 'end',
        labels: {
          color: t.ink,
          font: { size: 14 },
          usePointStyle: true,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        type: 'linear',
        title: {
          display: true,
          text: PHASE,
          color: t.ink,
          font: { size: 15 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { display: false },
        min: xMin,
        max: xMax,
      },
      y: {
        type: 'linear',
        title: {
          display: true,
          text: FLUX,
          color: t.ink,
          font: { size: 15 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: v => v.toFixed(3),
        },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
