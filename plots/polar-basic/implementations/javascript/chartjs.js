// anyplot.ai
// polar-basic: Basic Polar Chart
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ANGLE = "Bearing θ (°)"; // role: theta
const RADIUS = "Field strength (mV/m)"; // role: radius

// Data: replace this block with your own records, one object per row
// Field strength of a four-lobe antenna, one reading every 2° over a full turn
const data = Array.from({ length: 181 }, (_, i) => ({
  [ANGLE]: 2 * i,
  [RADIUS]: 3 * Math.abs(Math.sin((2 * (2 * i) * Math.PI) / 180)),
}));

// Plot: reads only data and the constants above
// Angles run counterclockwise from the right; each row becomes an (x, y) point
// at its own angle and radius, a missing value leaves a gap in the line.
const points = data.map((d) => {
  const theta = d[ANGLE];
  const r = d[RADIUS];
  const ok = Number.isFinite(theta) && Number.isFinite(r);
  const a = (theta * Math.PI) / 180;
  return { x: ok ? r * Math.cos(a) : NaN, y: ok ? r * Math.sin(a) : NaN, theta, r };
});

// Rings: a round step, the last ring at or just beyond the largest radius
const radii = data.map((d) => d[RADIUS]).filter((v) => Number.isFinite(v));
const rMax = Math.max(...radii, 0) || 1;
const rawStep = rMax / 3;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= rawStep - 1e-9);
const ringMax = Math.ceil(rMax / step - 1e-9) * step;
const rings = Array.from({ length: Math.round(ringMax / step) }, (_, i) => (i + 1) * step);
const LIMIT = ringMax * 1.15; // leaves room for the angle labels outside the last ring
const fontFamily = Chart.defaults.font.family;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const polarGrid = {
  id: "polarGrid",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    const unit = scales.x.getPixelForValue(1) - cx;
    ctx.save();
    ctx.lineWidth = 2;
    ctx.strokeStyle = t.grid;
    for (const ring of rings) {
      ctx.beginPath();
      ctx.arc(cx, cy, ring * unit, 0, 2 * Math.PI);
      ctx.stroke();
    }
    ctx.font = `16px ${fontFamily}`;
    ctx.fillStyle = t.ink;
    for (let deg = 0; deg < 360; deg += 45) {
      const dx = Math.cos((deg * Math.PI) / 180);
      const dy = -Math.sin((deg * Math.PI) / 180);
      const outer = ringMax * unit;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + dx * outer, cy + dy * outer);
      ctx.stroke();
      ctx.textAlign = dx > 0.3 ? "left" : dx < -0.3 ? "right" : "center";
      ctx.textBaseline = dy > 0.3 ? "top" : dy < -0.3 ? "bottom" : "middle";
      ctx.fillText(`${deg}°`, cx + dx * (outer + 14), cy + dy * (outer + 14));
    }
    // ring values stand upright on the 90° line, just inside each ring, clear of the 90° label
    ctx.font = `14px ${fontFamily}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    for (const ring of rings) {
      const label = String(+ring.toFixed(6));
      const w = ctx.measureText(label).width;
      const y = cy - ring * unit + 4;
      ctx.fillStyle = t.pageBg;
      ctx.fillRect(cx - w / 2 - 4, y - 1, w + 8, 19);
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(label, cx, y);
    }
    ctx.restore();
  },
};

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: RADIUS,
        data: points,
        parsing: false,
        showLine: true,
        tension: 0,
        borderColor: t.palette[0],
        borderWidth: 5,
        borderJoinStyle: "round",
        pointRadius: 0,
        pointHoverRadius: 6,
        pointHoverBackgroundColor: t.palette[0],
        pointHoverBorderColor: t.pageBg,
        pointHoverBorderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: false },
    layout: { padding: 0 },
    plugins: {
      title: {
        display: true,
        text: "polar-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
      },
      subtitle: {
        display: true,
        text: "Field strength (mV/m) of a four-lobe antenna at each bearing θ",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: { display: false },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        bodyFont: { size: 16 },
        displayColors: false,
        callbacks: {
          title: () => "",
          label: (ctx) => `${ctx.raw.theta}°: ${ctx.raw.r.toFixed(2)} mV/m`,
        },
      },
    },
    scales: {
      x: { type: "linear", min: -LIMIT, max: LIMIT, display: false, grid: { display: false } },
      y: { type: "linear", min: -LIMIT, max: LIMIT, display: false, grid: { display: false } },
    },
  },
  plugins: [polarGrid],
});

// Equal units on both axes keep the rings round: trim the longer side of the plot area to a square.
const area = chart.chartArea;
const extra = Math.abs(area.width - area.height) / 2;
chart.options.layout.padding = area.width > area.height ? { left: extra, right: extra } : { top: extra, bottom: extra };
chart.update();
