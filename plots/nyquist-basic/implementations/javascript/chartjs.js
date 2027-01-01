// anyplot.ai
// nyquist-basic: Nyquist Plot for Control Systems
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REAL = "Real";  // role: real
const IMAGINARY = "Imaginary";  // role: imaginary
const FREQUENCY = "Frequency (rad/s)";  // role: frequency

// --- Complex arithmetic ---
function cmul(a, b) { return { re: a.re * b.re - a.im * b.im, im: a.re * b.im + a.im * b.re }; }
function cdiv(a, b) {
  const d = b.re * b.re + b.im * b.im;
  return { re: (a.re * b.re + a.im * b.im) / d, im: (a.im * b.re - a.re * b.im) / d };
}

// G(s) = 6 / ((s+1)(s+2)(s+3)) — stable third-order plant
// DC gain = 1.0, phase crossover ω_pc ≈ 3.32 rad/s, gain margin = 10 (20 dB)
function evalG(w) {
  return cdiv(
    { re: 6, im: 0 },
    cmul(cmul({ re: 1, im: w }, { re: 2, im: w }), { re: 3, im: w })
  );
}

// Data: 600 log-spaced frequencies, 0.01 to 100 rad/s, one record per frequency
const data = Array.from({ length: 600 }, (_, i) => {
  const w = Math.pow(10, -2 + (i * 4) / 599);
  const G = evalG(w);
  return { [REAL]: G.re, [IMAGINARY]: G.im, [FREQUENCY]: w };
});

// Plot: reads only data and the constants above
// Negative-frequency curve is the complex conjugate (mirror about the real axis)
const posFreqData = data.map((d) => ({ x: d[REAL], y: d[IMAGINARY] }));
const negFreqData = [...posFreqData].reverse().map((p) => ({ x: p.x, y: -p.y }));

// Unit circle for stability reference
const unitCircle = Array.from({ length: 101 }, (_, i) => {
  const theta = (2 * Math.PI * i) / 100;
  return { x: Math.cos(theta), y: Math.sin(theta) };
});

// Key frequency annotation points: the record nearest each target frequency,
// and the phase crossover, where the curve first crosses the real axis
const nearest = (target) =>
  data.reduce((best, d) => (Math.abs(Math.log(d[FREQUENCY] / target)) < Math.abs(Math.log(best[FREQUENCY] / target)) ? d : best));
const crossover = data.find((d) => d[IMAGINARY] >= 0) ?? data[data.length - 1];
const annotPts = [
  ...[0.5, 1, 2].map((w) => ({ d: nearest(w), label: `ω = ${w}`, dx: -10, dy: w === 0.5 ? -18 : 18 })),
  { d: crossover, label: `ω ≈ ${crossover[FREQUENCY].toFixed(1)} (φ×)`, dx: -18, dy: -4 },
].map(({ d, label, dx, dy }) => ({ x: d[REAL], y: d[IMAGINARY], label, dx, dy }));

// Indices along the positive-frequency curve where direction arrows are drawn
const arrowIndices = [35, 100, 175, 265, 370].map((i) => Math.round((i / 600) * data.length));

// Square window around the curve, the unit circle and the critical point
const lim = 1.5 * Math.max(1, ...data.map((d) => Math.abs(d[REAL])), ...data.map((d) => Math.abs(d[IMAGINARY])));

// --- Background plugin ---
const bgPlugin = {
  id: "bg",
  beforeDraw(chart) {
    const ctx = chart.ctx;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, chart.width, chart.height);
    ctx.restore();
  },
};

// --- Arrows + frequency-label plugin ---
const nyquistPlugin = {
  id: "nyquist",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const xs = chart.scales.x;
    const ys = chart.scales.y;
    const toPx = (x, y) => ({ cx: xs.getPixelForValue(x), cy: ys.getPixelForValue(y) });

    ctx.save();

    // Direction arrows on positive-frequency curve
    ctx.fillStyle = t.palette[0];
    for (const idx of arrowIndices) {
      if (idx + 8 >= posFreqData.length) continue;
      const { cx: x0, cy: y0 } = toPx(posFreqData[idx].x, posFreqData[idx].y);
      const { cx: x1, cy: y1 } = toPx(posFreqData[idx + 8].x, posFreqData[idx + 8].y);
      const dx = x1 - x0, dy = y1 - y0;
      const len = Math.hypot(dx, dy);
      if (len < 1) continue;
      const nx = dx / len, ny = dy / len;
      const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
      const as = 13; // arrowhead half-size in logical canvas px
      ctx.beginPath();
      ctx.moveTo(mx + nx * as,                      my + ny * as);
      ctx.lineTo(mx - ny * (as * 0.5) - nx * (as * 0.5), my + nx * (as * 0.5) - ny * (as * 0.5));
      ctx.lineTo(mx + ny * (as * 0.5) - nx * (as * 0.5), my - nx * (as * 0.5) - ny * (as * 0.5));
      ctx.closePath();
      ctx.fill();
    }

    // Frequency annotation dots and labels
    ctx.font = "bold 15px sans-serif";
    for (const { x, y, label, dx, dy } of annotPts) {
      const { cx, cy } = toPx(x, y);
      // Ochre dot at the annotated point
      ctx.beginPath();
      ctx.arc(cx, cy, 5, 0, 2 * Math.PI);
      ctx.fillStyle = t.palette[3]; // Imprint ochre
      ctx.fill();
      // Label — offset away from curve
      const offX = dx;
      const offY = dy;
      ctx.fillStyle = t.inkSoft;
      ctx.textAlign = offX < 0 ? "right" : "left";
      ctx.textBaseline = "middle";
      ctx.fillText(label, cx + offX, cy + offY);
    }

    ctx.restore();
  },
};

// --- Mount ---
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Legend sample of the critical point: a red cross, drawn at 2x and shown at 24 CSS px so it stays crisp
const crossSample = new Image();
{
  const c = document.createElement("canvas");
  c.width = c.height = 48;
  const cx = c.getContext("2d");
  cx.strokeStyle = "#AE3030";
  cx.lineWidth = 6;
  cx.beginPath();
  cx.moveTo(6, 6); cx.lineTo(42, 42);
  cx.moveTo(42, 6); cx.lineTo(6, 42);
  cx.stroke();
  crossSample.width = crossSample.height = 24;
  crossSample.onload = () => chart.draw();
  crossSample.src = c.toDataURL();
}

// --- Chart ---
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Unit circle",
        data: unitCircle,
        borderColor: t.inkSoft,
        backgroundColor: "transparent",
        showLine: true,
        borderWidth: 1.5,
        borderDash: [4, 6],
        pointStyle: "line",
        pointRadius: 0,
        tension: 0,
      },
      {
        label: "G(jω), ω < 0",
        data: negFreqData,
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        showLine: true,
        borderWidth: 2,
        borderDash: [6, 5],
        pointStyle: "line",
        pointRadius: 0,
        tension: 0,
      },
      {
        label: "G(jω), ω ≥ 0",
        data: posFreqData,
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        showLine: true,
        borderWidth: 2.5,
        pointStyle: "line",
        pointRadius: 0,
        tension: 0,
      },
      {
        label: "Critical point (−1, 0)",
        data: [{ x: -1, y: 0 }],
        borderColor: "#AE3030",
        backgroundColor: "#AE3030",
        pointStyle: "crossRot",
        pointRadius: 12,
        pointBorderWidth: 3,
        showLine: false,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "nyquist-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 14 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 14 },
          usePointStyle: true,
          pointStyleWidth: 64,
          boxWidth: 64,
          boxHeight: 14,
          // Line samples keep their dash pattern; the critical point's cross stays unstretched
          generateLabels: (c) =>
            Chart.defaults.plugins.legend.labels.generateLabels(c).map((item) => {
              const ds = c.data.datasets[item.datasetIndex];
              return ds.showLine === false ? { ...item, pointStyle: crossSample } : { ...item, lineDash: ds.borderDash ?? [] };
            }),
        },
      },
      tooltip: {
        callbacks: {
          label: (c) => `${c.dataset.label}: ${c.parsed.x.toFixed(3)} ${c.parsed.y < 0 ? "−" : "+"} j${Math.abs(c.parsed.y).toFixed(3)}`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        title: { display: true, text: REAL, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        border: { display: false },
        min: -lim,
        max: lim,
      },
      y: {
        type: "linear",
        title: { display: true, text: IMAGINARY, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        border: { display: false },
        min: -lim,
        max: lim,
      },
    },
  },
  plugins: [bgPlugin, nyquistPlugin],
});

// Equal aspect: pad the wider side of the plot area once, so one unit spans the same pixels on both axes
{
  const { left, right, top, bottom } = chart.chartArea;
  const pad = Math.max(0, (right - left - (bottom - top)) / 2);
  chart.options.layout = { padding: { left: pad, right: pad } };
  chart.update("none");
}
