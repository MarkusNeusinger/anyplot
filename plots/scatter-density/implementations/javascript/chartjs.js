// anyplot.ai
// scatter-density: Scatter Plot Colored by Point Density
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Columns: set these to your data's column names
const METERED = "Utility meter reading (kWh per day)";  // role: x
const ESTIMATED = "Smart-plug estimate (kWh per day)";  // role: y

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261223;
  const uniform = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const normal = () => Math.sqrt(-2 * Math.log(1 - uniform())) * Math.cos(2 * Math.PI * uniform());
  const rows = [];
  for (let i = 0; i < 3000; i++) {
    // daily household use: most homes near 9-14 kWh, a long tail of large homes
    const meter = Math.exp(2.4 + 0.38 * normal());
    const draw = uniform();
    let estimate;
    if (draw < 0.86) estimate = meter * (1 + 0.05 * normal());  // plugs cover nearly every load
    else if (draw < 0.97) estimate = meter * (0.55 + 0.3 * uniform());  // unmonitored circuits (oven, heat pump)
    else estimate = meter * (1.15 + 0.4 * uniform());  // a plug double-counting a power strip
    rows.push({ [METERED]: Math.round(meter * 100) / 100, [ESTIMATED]: Math.round(estimate * 100) / 100 });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const points = data.filter((d) => Number.isFinite(d[METERED]) && Number.isFinite(d[ESTIMATED]));
const xs = points.map((d) => d[METERED]);
const ys = points.map((d) => d[ESTIMATED]);
const n = points.length;
const sd = (v) => {
  const m = v.reduce((a, b) => a + b, 0) / v.length;
  return Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / Math.max(1, v.length - 1)) || 1;
};

// 2-D Gaussian KDE on axes scaled by their standard deviation; a third of Scott's
// bandwidth, so isolated points beside the core stay near the sparse end of the ramp
const sx = sd(xs);
const sy = sd(ys);
const h = (n ** (-1 / 6)) / 3;
const density = xs.map((xi, i) => {
  let sum = 0;
  for (let j = 0; j < n; j++) {
    const dx = (xi - xs[j]) / sx / h;
    const dy = (ys[i] - ys[j]) / sy / h;
    sum += Math.exp(-0.5 * (dx * dx + dy * dy));
  }
  return sum;
});
const peak = Math.max(...density);
const order = density.map((_, i) => i).sort((a, b) => density[a] - density[b]);
const scatter = order.map((i) => ({ x: xs[i], y: ys[i], share: density[i] / peak }));

// one shared scale for both axes, a little outside the data
const lo = Math.min(...xs, ...ys);
const hi = Math.max(...xs, ...ys);
const pad = (hi - lo) * 0.03;
const rawStep = (hi - lo + 2 * pad) / 8 || 1;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 5, 10].map((k) => k * mag).find((s) => s >= rawStep);
const axisMin = Math.floor((lo - pad) / step) * step;
const axisMax = Math.ceil((hi + pad) / step) * step;

// color bar beside the plot area: the Imprint marks ramp from sparse to dense
const colorBar = {
  id: "densityColorBar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barX = chartArea.right + 34;
    const barW = 22;
    const gradient = ctx.createLinearGradient(0, chartArea.bottom, 0, chartArea.top);
    t.seqMarks.forEach(([p, c]) => gradient.addColorStop(p, c));
    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, chartArea.top, barW, chartArea.bottom - chartArea.top);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, chartArea.top, barW, chartArea.bottom - chartArea.top);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    [0, 0.25, 0.5, 0.75, 1].forEach((v) => {
      const y = chartArea.bottom - v * (chartArea.bottom - chartArea.top);
      ctx.fillText(v.toFixed(2), barX + barW + 8, y);
    });
    ctx.translate(barX + barW + 58,(chartArea.top + chartArea.bottom) / 2);
    ctx.rotate(Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.fillText("Point density (2-D KDE, share of peak)", 0, 0);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "1:1 line (estimate equals meter)",
        type: "line",
        data: [{ x: axisMin, y: axisMin }, { x: axisMax, y: axisMax }],
        borderColor: t.inkSoft,
        borderWidth: 2,
        borderDash: [10, 6],
        pointRadius: 0,
        fill: false,
        order: 0,
      },
      {
        label: `Household-days (n = ${n.toLocaleString("en-US")})`,
        data: scatter,
        pointBackgroundColor: scatter.map((p) => rampAt(t.seqMarks, p.share)),
        pointBorderWidth: 0,
        pointRadius: 2.6,
        pointHoverRadius: 5,
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 140, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "scatter-density · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { bottom: 12 },
      },
      legend: {
        position: "top",
        align: "start",
        labels: {
          color: t.ink,
          font: { size: 15 },
          usePointStyle: true,
          pointStyle: "line",
          filter: (item) => item.datasetIndex === 0,
        },
      },
      tooltip: {
        filter: (item) => item.datasetIndex === 1,
        callbacks: {
          label: (ctx) => `meter ${ctx.raw.x.toFixed(1)} kWh, estimate ${ctx.raw.y.toFixed(1)} kWh, density ${ctx.raw.share.toFixed(2)}`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: axisMin,
        max: axisMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: step },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
        title: { display: true, text: METERED, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: axisMin,
        max: axisMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: step },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
        title: { display: true, text: ESTIMATED, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [colorBar],
});

// equal aspect: pad the longer side of the plot area until it is square
const area = chart.chartArea;
const excess = (area.right - area.left) - (area.bottom - area.top);
const padding = chart.options.layout.padding;
if (excess > 0) {
  padding.left += excess / 2;
  padding.right += excess / 2;
} else {
  padding.top += -excess / 2;
  padding.bottom += -excess / 2;
}
chart.update();
