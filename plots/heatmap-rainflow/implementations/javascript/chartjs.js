// anyplot.ai
// heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AMPLITUDE = "Cycle Amplitude (MPa)"; // role: amplitude
const MEAN = "Cycle Mean (MPa)"; // role: mean
const COUNT = "Cycle Count"; // role: count

// Data: synthetic turbine blade root stress history, rainflow-counted and binned
// into an amplitude x mean matrix (one record per bin, empty bins included)
const data = (() => {
  // Deterministic LCG, because the browser has no seeded RNG.
  let s = 42;
  const rand = () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };

  const N_SAMPLES = 4000;
  const signal = new Array(N_SAMPLES);
  for (let i = 0; i < N_SAMPLES; i++) {
    const tt = i / 40;
    const gust = rand() < 0.01 ? (rand() - 0.5) * 90 : 0;
    signal[i] =
      60 * Math.sin(tt * 0.31) +
      25 * Math.sin(tt * 1.7 + 1.1) +
      12 * Math.sin(tt * 4.3 + 0.4) +
      18 * (rand() - 0.5) +
      gust;
  }

  // Turning points (local extrema): rainflow counting works on peaks and valleys.
  const turningPoints = [signal[0]];
  for (let i = 1; i < N_SAMPLES - 1; i++) {
    if ((signal[i] - signal[i - 1]) * (signal[i + 1] - signal[i]) < 0) turningPoints.push(signal[i]);
  }
  turningPoints.push(signal[N_SAMPLES - 1]);

  // Rainflow counting (ASTM E1049 four-point stack algorithm)
  const cycles = [];
  const stack = [];
  for (const point of turningPoints) {
    stack.push(point);
    while (stack.length >= 3) {
      const k = stack.length;
      const innerRange = Math.abs(stack[k - 2] - stack[k - 3]);
      const outerRange = Math.abs(stack[k - 1] - stack[k - 2]);
      if (outerRange < innerRange) break;
      // A range that opens the history (it includes the first point) is a half-cycle.
      const opensHistory = k === 3;
      cycles.push({ amplitude: innerRange / 2, mean: (stack[k - 3] + stack[k - 2]) / 2, weight: opensHistory ? 0.5 : 1 });
      stack.splice(k - 3, opensHistory ? 1 : 2);
    }
  }
  // Points left on the stack close as residual half-cycles.
  for (let i = 0; i < stack.length - 1; i++) {
    cycles.push({
      amplitude: Math.abs(stack[i + 1] - stack[i]) / 2,
      mean: (stack[i] + stack[i + 1]) / 2,
      weight: 0.5,
    });
  }

  // Bin into an amplitude x mean matrix; records carry the bin centers.
  const N_BINS = 20;
  const maxAmplitude = Math.max(...cycles.map((c) => c.amplitude));
  const meanMin = Math.min(...cycles.map((c) => c.mean));
  const meanMax = Math.max(...cycles.map((c) => c.mean));
  const ampStep = maxAmplitude / N_BINS;
  const meanStep = (meanMax - meanMin) / N_BINS;
  const counts = new Array(N_BINS * N_BINS).fill(0);
  for (const { amplitude, mean, weight } of cycles) {
    const a = Math.min(N_BINS - 1, Math.floor(amplitude / ampStep));
    const m = Math.min(N_BINS - 1, Math.floor((mean - meanMin) / meanStep));
    counts[a * N_BINS + m] += weight;
  }
  return counts.map((count, i) => ({
    [AMPLITUDE]: (Math.floor(i / N_BINS) + 0.5) * ampStep,
    [MEAN]: meanMin + ((i % N_BINS) + 0.5) * meanStep,
    [COUNT]: count,
  }));
})();

// Plot: reads only data and the constants above
// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const ampCenters = [...new Set(data.map((d) => d[AMPLITUDE]))].sort((a, b) => a - b);
const meanCenters = [...new Set(data.map((d) => d[MEAN]))].sort((a, b) => a - b);
const ampStep = ampCenters[1] - ampCenters[0];
const meanStep = meanCenters[1] - meanCenters[0];
const maxCount = Math.max(...data.map((d) => d[COUNT]));
const maxLog = Math.log10(maxCount + 1);
// Empty bins are left out: no mark, so they stay the page color.
const counted = data.filter((d) => d[COUNT] > 0);
const peak = counted.find((d) => d[COUNT] === maxCount);
const isPeak = (ctx) => counted[ctx.dataIndex] === peak;

// A cell fills its bin up to a 2 px seam; the peak's 3 px outline is drawn
// centered on the edge, so the peak's fill shrinks by the outline width and the
// outline stays inside the bin on all four sides. A "rectRounded" point is
// drawn 2 * (0.516 + 0.484 / sqrt(2)) * radius wide.
const SEAM = 2;
const ROUNDED_SIDE = 2 * (0.516 + 0.484 / Math.SQRT2);
const PEAK_OUTLINE = 3;
const cellRadius = (ctx) => {
  const { chartArea, scales } = ctx.chart;
  if (!chartArea) return 0;
  const w = chartArea.width / (scales.x.max - scales.x.min) * meanStep;
  const h = chartArea.height / (scales.y.max - scales.y.min) * ampStep;
  return (Math.min(w, h) - SEAM - (isPeak(ctx) ? PEAK_OUTLINE : 0)) / ROUNDED_SIDE;
};

// Chart.js has no heatmap type: each counted bin is a square scatter point at
// its bin center, colored by log count. Only the colorbar is painted by a plugin.
const colorbarPlugin = {
  id: "countColorbar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barW = 34;
    const barX = chartArea.right + 60;
    const { top, bottom } = chartArea;
    const gradient = ctx.createLinearGradient(0, top, 0, bottom);
    for (let s = 0; s <= 12; s++) gradient.addColorStop(s / 12, rampAt(t.seqFields, 1 - s / 12));
    ctx.save();
    ctx.fillStyle = gradient;
    ctx.beginPath();
    ctx.roundRect(barX, top, barW, bottom - top, 6);
    ctx.fill();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.font = "16px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const frac of [0, 1 / 3, 2 / 3, 1]) {
      ctx.fillText(String(Math.round(10 ** (frac * maxLog) - 1)), barX + barW + 10, bottom - frac * (bottom - top));
    }
    ctx.translate(barX + barW + 58, (top + bottom) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.font = "18px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText(`${COUNT} (log scale)`, 0, 0);
    ctx.restore();
  },
};

// ticks sit on the bin centers they name, every other bin
const binTicks = (centers) => (scale) => {
  scale.ticks = centers.filter((_, i) => i % 2 === 0).map((value) => ({ value }));
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: COUNT,
        data: counted.map((d) => ({ x: d[MEAN], y: d[AMPLITUDE] })),
        pointStyle: "rectRounded",
        radius: cellRadius,
        hoverRadius: cellRadius,
        backgroundColor: counted.map((d) => rampAt(t.seqFields, Math.log10(d[COUNT] + 1) / maxLog)),
        borderColor: (ctx) => (isPeak(ctx) ? t.ink : "transparent"),
        borderWidth: (ctx) => (isPeak(ctx) ? PEAK_OUTLINE : 0),
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 210, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "Turbine Blade Load Spectrum · heatmap-rainflow · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 18 },
        padding: { bottom: 24 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: meanCenters[0] - meanStep / 2,
        max: meanCenters[meanCenters.length - 1] + meanStep / 2,
        afterBuildTicks: binTicks(meanCenters),
        grid: { display: false },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => String(Math.round(v)) },
        title: { display: true, text: MEAN, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: ampCenters[0] - ampStep / 2,
        max: ampCenters[ampCenters.length - 1] + ampStep / 2,
        afterBuildTicks: binTicks(ampCenters),
        grid: { display: false },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => String(Math.round(v)) },
        title: { display: true, text: AMPLITUDE, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [colorbarPlugin],
});
