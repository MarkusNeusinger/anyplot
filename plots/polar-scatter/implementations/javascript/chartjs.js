// anyplot.ai
// polar-scatter: Polar Scatter Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const THETA = "Wind direction (°)"; // role: theta
const RADIUS = "Wind speed (m/s)"; // role: radius
const PERIOD = "Time of day"; // role: category

// Data: replace this block with your own records, one object per observation.
// Wind direction (compass convention: 0=N, 90=E, clockwise) and wind speed,
// grouped by time of day. Each period has its own prevailing direction and
// typical speed, like a small wind rose; Afternoon carries two modes.
const data = (() => {
  let s = 42;
  const rand = () => {
    s = (1103515245 * s + 12345) >>> 0;
    return s / 4294967296;
  };
  const periods = [
    { label: "Morning", modes: [{ prevailing: 45, spread: 30, speedMean: 6, speedSpread: 4, n: 44 }] },
    {
      label: "Afternoon",
      modes: [
        { prevailing: 200, spread: 22, speedMean: 10, speedSpread: 4, n: 22 },
        { prevailing: 258, spread: 22, speedMean: 13, speedSpread: 5, n: 21 },
      ],
    },
    { label: "Evening", modes: [{ prevailing: 285, spread: 45, speedMean: 7, speedSpread: 4, n: 43 }] },
  ];
  const rows = [];
  for (const period of periods) {
    for (const m of period.modes) {
      for (let i = 0; i < m.n; i++) {
        // Sum of 3 uniforms approximates a bell-shaped jitter around the prevailing direction.
        const jitter = (rand() + rand() + rand() - 1.5) * m.spread;
        const theta = (((m.prevailing + jitter) % 360) + 360) % 360;
        const radius = Math.max(0.5, m.speedMean + (rand() + rand() - 1) * m.speedSpread);
        rows.push({ [THETA]: theta, [RADIUS]: radius, [PERIOD]: period.label });
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[PERIOD]))];
const datasetsRaw = categories.map((label, i) => ({
  label,
  color: t.palette[i],
  observations: data
    .filter((d) => d[PERIOD] === label)
    .map((d) => ({ theta: d[THETA], radius: d[RADIUS] })),
}));

const maxSpeed = Math.max(...data.map((d) => d[RADIUS]).filter((v) => v != null));
const ringMax = Math.ceil(maxSpeed / 5) * 5;
const ringFractions = [0.25, 0.5, 0.75, 1];

// Compass polar -> cartesian: 0 deg (N) is up, angle grows clockwise.
function toXY(thetaDeg, radius) {
  const rad = (thetaDeg * Math.PI) / 180;
  return { x: radius * Math.sin(rad), y: radius * Math.cos(rad) };
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chrome layout constants (CSS px, symmetric so the plot area stays square) ---
const PAD_X = 40;
const title = "polar-scatter · javascript · chartjs · anyplot.ai";
const subtitle = "Prevailing wind direction rotates clockwise through the day";

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Custom plugin: draws the polar grid behind the points, then cardinal labels on top — Chart.js's own plugin hooks
// (beforeDraw/afterDraw), no external plugin package involved.
const polarChrome = {
  id: "polarChrome",
  beforeDraw(chart) {
    const { ctx, scales } = chart;
    const toPixel = (thetaDeg, radius) => {
      const p = toXY(thetaDeg, radius);
      return { x: scales.x.getPixelForValue(p.x), y: scales.y.getPixelForValue(p.y) };
    };

    ctx.save();

    // Radial rings — line weight/opacity increases with distance so the outer
    // (axis-defining) ring reads slightly stronger than the inner guides.
    ctx.strokeStyle = t.grid;
    ringFractions.forEach((frac) => {
      const r = ringMax * frac;
      ctx.globalAlpha = 0.5 + 0.5 * frac;
      ctx.lineWidth = 0.75 + 0.75 * frac;
      ctx.beginPath();
      for (let deg = 0; deg <= 360; deg += 5) {
        const p = toPixel(deg, r);
        if (deg === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();
    });
    ctx.globalAlpha = 1;
    ctx.lineWidth = 1;

    // Angular spokes every 45 degrees
    for (let deg = 0; deg < 360; deg += 45) {
      const center = toPixel(0, 0);
      const outer = toPixel(deg, ringMax);
      ctx.beginPath();
      ctx.moveTo(center.x, center.y);
      ctx.lineTo(outer.x, outer.y);
      ctx.stroke();
    }

    // Radius tick labels along the SE spoke (clear of every prevailing-wind
    // cluster) — a single axis caption carries the unit so the ticks
    // themselves stay terse.
    ctx.fillStyle = t.inkSoft;
    ctx.font = "16px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ringFractions.forEach((frac) => {
      const p = toPixel(135, ringMax * frac);
      ctx.fillText(`${Math.round(ringMax * frac)}`, p.x + 6, p.y);
    });
    ctx.font = "italic 15px -apple-system, BlinkMacSystemFont, sans-serif";
    const captionP = toPixel(135, ringMax * 1.16);
    ctx.fillText(RADIUS, captionP.x + 6, captionP.y);

    ctx.restore();
  },
  afterDraw(chart) {
    const { ctx, scales } = chart;
    const toPixel = (thetaDeg, radius) => {
      const p = toXY(thetaDeg, radius);
      return { x: scales.x.getPixelForValue(p.x), y: scales.y.getPixelForValue(p.y) };
    };

    ctx.save();

    // Cardinal direction labels
    ctx.fillStyle = t.ink;
    ctx.font = "600 18px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const cardinals = [
      { deg: 0, text: "N" },
      { deg: 90, text: "E" },
      { deg: 180, text: "S" },
      { deg: 270, text: "W" },
    ];
    cardinals.forEach(({ deg, text }) => {
      const p = toPixel(deg, ringMax * 1.05);
      ctx.fillText(text, p.x, p.y);
    });

    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: datasetsRaw.map((d) => ({
      label: d.label,
      data: d.observations.map((o) => toXY(o.theta, o.radius)),
      backgroundColor: hexToRgba(d.color, 0.72),
      borderColor: t.pageBg,
      borderWidth: 1.5,
      pointRadius: 6,
      pointHoverRadius: 6,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: PAD_X, right: PAD_X, top: 10, bottom: 10 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: 24, weight: 600 }, padding: { top: 14, bottom: 4 } },
      subtitle: { display: true, text: subtitle, color: t.inkSoft, font: { size: 16 }, padding: { bottom: 14 } },
      legend: {
        position: "bottom",
        labels: { color: t.inkSoft, font: { size: 16 }, usePointStyle: true, pointStyle: "circle", boxWidth: 12, boxHeight: 12, padding: 24 },
      },
      tooltip: {
        callbacks: {
          label(item) {
            const { x, y } = item.raw;
            const speed = Math.hypot(x, y);
            const dir = ((Math.atan2(x, y) * 180) / Math.PI + 360) % 360;
            return `${item.dataset.label}: ${dir.toFixed(0)}°, ${speed.toFixed(1)} m/s`;
          },
        },
      },
    },
    scales: {
      x: { type: "linear", min: -ringMax, max: ringMax, display: false },
      y: { type: "linear", min: -ringMax, max: ringMax, display: false },
    },
  },
  plugins: [polarChrome],
});

// The chart area is not square (title, subtitle and legend take height), so give
// both hidden axes the same pixels per m/s once the layout exists; rings stay round
// and the 45 degree spokes stand at 45 degrees.
const area = chart.chartArea;
const pxPerUnit = Math.min(area.width, area.height) / (2 * ringMax * 1.1);
chart.options.scales.x.min = -area.width / 2 / pxPerUnit;
chart.options.scales.x.max = area.width / 2 / pxPerUnit;
chart.options.scales.y.min = -area.height / 2 / pxPerUnit;
chart.options.scales.y.max = area.height / 2 / pxPerUnit;
chart.update();
