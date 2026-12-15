// anyplot.ai
// scatter-color-mapped: Color-Mapped Scatter Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EAST = "Distance East (km)"; // role: x
const NORTH = "Distance North (km)"; // role: y
const TEMP = "Temperature (°C)"; // role: color

// Seeded generator so the sample is identical on every render
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Data: simulated sensor readings across a monitoring grid. Temperature drifts
// cooler to the north and warmer to the east, plus noise.
const rand = lcg(42);
const data = Array.from({ length: 180 }, () => {
  const east = rand() * 100;
  const north = rand() * 100;
  const temp = 24 - 0.09 * north + 0.03 * east + (rand() - 0.5) * 3;
  return { [EAST]: east, [NORTH]: north, [TEMP]: temp };
});

// Plot: reads only data and the constants above
const temps = data.map((d) => d[TEMP]).filter((v) => Number.isFinite(v));
const tempMin = Math.min(...temps);
const tempMax = Math.max(...temps);

// Color at v (0..1) along the imprint_seq marks stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// 0.78 alpha (C7): mild enough that colors still match the colorbar
const pointColors = data.map((d) => {
  const c = rampAt(t.seqMarks, (d[TEMP] - tempMin) / (tempMax - tempMin));
  return c.startsWith("#") ? c + "C7" : c;
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Colorbar sizing: measure the tick labels up front so the layout's right
// padding hugs the colorbar instead of leaving guessed-at dead space
const colorbarFont = "16px sans-serif";
const measureCtx = canvas.getContext("2d");
measureCtx.font = colorbarFont;
// Round tick values across the range, step 1, 2 or 5 (times a power of ten)
const rawStep = (tempMax - tempMin) / 7;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const tickStep = magnitude * ([1, 2, 5, 10].find((m) => m * magnitude >= rawStep) ?? 10);
const tickValues = [];
for (let v = Math.ceil(tempMin / tickStep) * tickStep; v <= tempMax; v += tickStep) {
  tickValues.push(Math.round(v / tickStep) * tickStep);
}
const tickText = (v) => String(parseFloat(v.toFixed(6)));
const maxTickWidth = Math.max(...tickValues.map((v) => measureCtx.measureText(tickText(v)).width));
const barGap = 20;
const barWidth = 24;
const tickLabelGap = 8;
const axisLabelGap = 20;
const rightMargin = 16;
const axisLabelOffset = barWidth + tickLabelGap + maxTickWidth + axisLabelGap;
// barX is measured from chartArea.right (= canvasWidth - colorbarSpace), so the
// padding must include barGap or the rotated label lands past the edge
const colorbarSpace = barGap + axisLabelOffset + rightMargin;

// Chart.js has no colorbar: this plugin draws the ramp as the reference scale
const colorbarPlugin = {
  id: "colorbar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const { top, bottom, right } = chartArea;
    const barX = right + barGap;

    const gradient = ctx.createLinearGradient(0, bottom, 0, top);
    t.seqMarks.forEach(([p, hex]) => gradient.addColorStop(p, hex));

    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, top, barWidth, bottom - top);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, top, barWidth, bottom - top);

    ctx.fillStyle = t.ink;
    ctx.font = colorbarFont;
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    tickValues.forEach((v) => {
      const y = bottom - ((v - tempMin) / (tempMax - tempMin)) * (bottom - top);
      ctx.fillText(tickText(v), barX + barWidth + tickLabelGap, y);    });

    ctx.translate(barX + axisLabelOffset, (top + bottom) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillText(TEMP, 0, 0);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: TEMP,
        data: data.map((d) => ({ x: d[EAST], y: d[NORTH] })),
        backgroundColor: pointColors,
        borderColor: t.inkSoft,
        borderWidth: 1,
        pointRadius: 7.5,
        pointHoverRadius: 7.5,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: colorbarSpace } },
    plugins: {
      title: {
        display: true,
        text: "scatter-color-mapped · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        title: { display: true, text: EAST, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { color: t.inkSoft, width: 1.5 },
      },
      y: {
        title: { display: true, text: NORTH, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { color: t.inkSoft, width: 1.5 },
      },
    },
  },
  plugins: [colorbarPlugin],
});
