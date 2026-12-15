// anyplot.ai
// quiver-basic: Basic Quiver Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Eastward distance (km)"; // role: x
const Y = "Northward distance (km)"; // role: y
const U = "Eastward current (km/h)"; // role: u
const V = "Northward current (km/h)"; // role: v

// Data: circular ocean-current rotation field, u = -y, v = x (rigid rotation)
const data = Array.from({ length: 9 }, (_, i) => i - 4).flatMap((y) =>
  Array.from({ length: 15 }, (_, j) => j - 7).map((x) => ({ [X]: x, [Y]: y, [U]: -y, [V]: x })),
);

// Plot: reads only data and the constants above
const speed = (d) => Math.hypot(d[U], d[V]);
const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const maxSpeed = Math.max(...data.map(speed));
// the longest arrow spans 0.8 of the grid spacing, so no arrow reaches its neighbor
const ARROW_SCALE = (0.8 * (xs.length > 1 ? xs[1] - xs[0] : 1)) / maxSpeed;

// the color at v (0..1) along the Imprint marks ramp stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorOf = (d) => rampAt(t.seqMarks, speed(d) / maxSpeed);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js has no arrow mark, so the datasets carry the arrows: one line dataset holds every shaft
// (tail, tip, gap), and one scatter dataset holds a rotated triangle point at every tip as the head
const quiverArrowsPlugin = {
  id: "quiverArrows",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;

    ctx.save();
    // color bar right of the plot area: low speed at the bottom, high speed at the top
    const barX = chartArea.right + 28;
    const barW = 22;
    const barTop = chartArea.top + 40;
    const barBottom = chartArea.bottom - 40;
    const gradient = ctx.createLinearGradient(0, barBottom, 0, barTop);
    t.seqMarks.forEach(([p, hex]) => gradient.addColorStop(p, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barTop, barW, barBottom - barTop);
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barTop, barW, barBottom - barTop);

    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    [0, 0.5, 1].forEach((f) => {
      ctx.fillText((f * maxSpeed).toFixed(1), barX + barW + 8, barBottom - f * (barBottom - barTop));
    });
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("Speed (km/h)", barX - 4, barTop - 12);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Shafts",
        type: "line",
        data: data.flatMap((d) => [
          { x: d[X], y: d[Y] },
          { x: d[X] + d[U] * ARROW_SCALE, y: d[Y] + d[V] * ARROW_SCALE },
          { x: null, y: null },
        ]),
        borderWidth: 3,
        borderCapStyle: "round",
        pointRadius: 0,
        pointHoverRadius: 0,
        spanGaps: false,
        segment: { borderColor: (c) => colorOf(data[Math.floor(c.p0DataIndex / 3)]) },
      },
      {
        label: "Heads",
        type: "scatter",
        data: data.map((d) => ({ x: d[X] + d[U] * ARROW_SCALE, y: d[Y] + d[V] * ARROW_SCALE })),
        pointStyle: "triangle",
        pointRadius: (c) => (speed(data[c.dataIndex]) > 0 ? 7 : 0),
        pointHoverRadius: 0,
        backgroundColor: data.map(colorOf),
        borderWidth: 0,
        // the triangle points up at 0°; turn it to the arrow's direction as drawn on screen
        pointRotation: (c) => {
          const { x, y } = c.chart.scales;
          const d = data[c.dataIndex];
          if (!x || !y) return 0;
          const dx = x.getPixelForValue(d[X] + d[U] * ARROW_SCALE) - x.getPixelForValue(d[X]);
          const dy = y.getPixelForValue(d[Y] + d[V] * ARROW_SCALE) - y.getPixelForValue(d[Y]);
          return (Math.atan2(dx, -dy) * 180) / Math.PI;
        },
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 130 } },
    plugins: {
      title: {
        display: true,
        text: "quiver-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Ocean current rotation field — arrow color encodes current speed (km/h)",
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 12 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        min: xs[0] - 2,
        max: xs[xs.length - 1] + 2,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: X, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: ys[0] - 1,
        max: ys[ys.length - 1] + 1,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: Y, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [quiverArrowsPlugin],
});
