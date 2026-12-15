// anyplot.ai
// heatmap-mandelbrot: Mandelbrot Set Fractal Visualization
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

// Chart.js has no native heatmap/matrix chart type (chartjs-chart-matrix is an
// unpinned community plugin, out of scope). Instead this draws the fractal as a
// raster image positioned via Chart.js's own (native, not a plugin package)
// `plugins` draw-hook API onto a real linear x/y coordinate system, so the axes
// still report true complex-plane coordinates.

const t = window.ANYPLOT_TOKENS;

// Constants: named structures of the Mandelbrot set that the callouts point at.
// Both anchors lie inside their structure: (-0.3, 0.35) satisfies the main
// cardioid's boundary test, (-1, 0.2) lies inside the period-2 bulb (center
// -1, radius 0.25).
const CALLOUTS = [
  { text: "Cardioid", label: [-0.3, 0.85], target: [-0.3, 0.35] },
  { text: "Period-2 bulb", label: [-1, 0.6], target: [-1, 0.2] },
];
const PIXEL_BUDGET = 300000; // number of grid cells, spent proportional to aspect

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};

// Data: the region of the complex plane and the iteration limit; replace to explore elsewhere
const data = {
  xMin: -2.5, // real axis, left edge
  xMax: 1.0, // real axis, right edge
  yMin: -1.25, // imaginary axis, bottom edge
  yMax: 1.25, // imaginary axis, top edge
  maxIterations: 100, // escape iteration limit
};

// Plot: reads only data and the constants above
// Draws a short leader line from a labeled point down to a target point inside
// a fractal structure, plus a small dot marking the target — a lightweight
// callout so the teaching-tool framing names the cardioid and period-2 bulb.
function drawCallout(ctx, scaleX, scaleY, { text, label: [labelCx, labelCy], target: [targetCx, targetCy] }) {
  const labelPx = { x: scaleX.getPixelForValue(labelCx), y: scaleY.getPixelForValue(labelCy) };
  const targetPx = { x: scaleX.getPixelForValue(targetCx), y: scaleY.getPixelForValue(targetCy) };

  ctx.save();
  ctx.strokeStyle = t.inkSoft;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(labelPx.x, labelPx.y + 4);
  ctx.lineTo(targetPx.x, targetPx.y);
  ctx.stroke();

  ctx.fillStyle = t.inkSoft;
  ctx.beginPath();
  ctx.arc(targetPx.x, targetPx.y, 3, 0, Math.PI * 2);
  ctx.fill();

  ctx.font = "bold 16px -apple-system, BlinkMacSystemFont, sans-serif";
  ctx.fillStyle = t.ink;
  ctx.textAlign = "center";
  ctx.textBaseline = "bottom";
  ctx.fillText(text, labelPx.x, labelPx.y);
  ctx.restore();
}

// Escape-time value for one point c = (cr, ci): smooth (continuous) iteration
// count in 0..1, or null when the orbit stays bounded (inside the set).
function escapeValue(cr, ci, maxIter) {
  let zr = 0;
  let zi = 0;
  let zr2 = 0;
  let zi2 = 0;
  let n = 0;
  while (zr2 + zi2 <= 4 && n < maxIter) {
    zi = 2 * zr * zi + ci;
    zr = zr2 - zi2 + cr;
    zr2 = zr * zr;
    zi2 = zi * zi;
    n++;
  }
  if (n >= maxIter) return null;
  const smoothN = n + 1 - Math.log(Math.log(Math.sqrt(zr2 + zi2)) / Math.log(2)) / Math.log(2);
  return Math.pow(Math.min(1, Math.max(0, smoothN / maxIter)), 0.6); // gamma-lift keeps the ramp visible far out
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const annotationPlugin = {
  id: "mandelbrotAnnotations",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const areaW = chartArea.right - chartArea.left;
    const areaH = chartArea.bottom - chartArea.top;

    ctx.save();
    // Enclosed frame — a heatmap grid reads better with all four spines.
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2;
    ctx.strokeRect(chartArea.left, chartArea.top, areaW, areaH);

    // --- Callouts naming the mathematically significant structures --------
    CALLOUTS.forEach((c) => drawCallout(ctx, chart.scales.x, chart.scales.y, c));

    // --- Colorbar legend (escape-time scale + "in set" swatch) -------------
    const barX = chartArea.left;
    const barW = Math.min(560, areaW * 0.5);
    const barY = chart.height - 95;
    const barH = 22;

    ctx.font = "14px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillText("Escape iterations (smooth-colored)", barX, barY - 10);

    const gradient = ctx.createLinearGradient(barX, 0, barX + barW, 0);
    t.seqFields.forEach(([p, hex]) => gradient.addColorStop(p, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barY, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barY, barW, barH);

    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.fillText("0", barX, barY + barH + 18);
    ctx.textAlign = "right";
    ctx.fillText(`${data.maxIterations}+`, barX + barW, barY + barH + 18);

    const swatchX = barX + barW + 50;
    ctx.fillStyle = "#000000";
    ctx.fillRect(swatchX, barY, barH, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.strokeRect(swatchX, barY, barH, barH);
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.fillText("In the set (bounded, never escapes)", swatchX + barH + 12, barY + barH - 5);

    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
// A scatter chart whose points are filled squares, one per grid cell, colored
// along the Imprint ramp; its linear x/y scales are the complex plane.
const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [{ data: [], pointStyle: "rect", borderWidth: 0, hoverRadius: 0, hitRadius: 0, backgroundColor: [] }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { bottom: 130 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-mandelbrot · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 32 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        min: data.xMin,
        max: data.xMax,
        grid: { display: false },
        border: { display: false },
        // stepSize + includeBounds:false snap ticks to clean integers instead
        // of the raw aspect-widened endpoints (e.g. -3.59, 2.09).
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1, includeBounds: false, callback: (v) => v.toFixed(0) },
        title: { display: true, text: "Real axis — Re(c)", color: t.ink, font: { size: 16 } },
      },
      y: {
        min: data.yMin,
        max: data.yMax,
        grid: { display: false },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => v.toFixed(2) },
        title: { display: true, text: "Imaginary axis — Im(c)", color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [annotationPlugin],
});

// Widen the real-axis range (never the imaginary one, which must keep the full
// cardioid + period-2 bulb visible) so real/imaginary units occupy equal pixel
// distance, preserving the complex plane's true proportions regardless of the
// chart area's own aspect ratio.
const area = chart.chartArea;
const areaAspect = (area.right - area.left) / (area.bottom - area.top);
const yRange = data.yMax - data.yMin;
const desiredXRange = yRange * areaAspect;
const xCenter = (data.xMin + data.xMax) / 2;
const xMin2 = xCenter - desiredXRange / 2;
const xMax2 = xCenter + desiredXRange / 2;

chart.options.scales.x.min = xMin2;
chart.options.scales.x.max = xMax2;

// One square point per grid cell, sized to tile the chart area without seams.
const gridH = Math.round(Math.sqrt(PIXEL_BUDGET / areaAspect));
const gridW = Math.round(gridH * areaAspect);
const cellPx = (area.right - area.left) / gridW;
const points = [];
const colors = [];
for (let row = 0; row < gridH; row++) {
  const ci = data.yMax - ((row + 0.5) / gridH) * yRange;
  for (let col = 0; col < gridW; col++) {
    const cr = xMin2 + ((col + 0.5) / gridW) * desiredXRange;
    const v = escapeValue(cr, ci, data.maxIterations);
    points.push({ x: cr, y: ci });
    colors.push(v === null ? "#000000" : `rgb(${rampAt(t.seqFields, v).join(",")})`);
  }
}
const series = chart.data.datasets[0];
series.data = points;
series.backgroundColor = colors;
series.radius = (cellPx * 1.12) / Math.SQRT2; // a rect point is 2·√½·radius wide

chart.update("none");

window.__anyplotReady = true;
