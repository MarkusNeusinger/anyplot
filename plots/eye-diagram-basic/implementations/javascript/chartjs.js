// anyplot.ai
// eye-diagram-basic: Signal Integrity Eye Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const NUM_TRACES = 300;
const SAMPLES_PER_UI = 100;
const NOISE_SIGMA = 0.05;
const JITTER_SIGMA = 0.03;
const BW = 15;

// Columns: set these to your data's column names
const TRACE = "Trace";  // role: trace_id
const TIME = "Time (UI)";  // role: time
const VOLTAGE = "Voltage (V)";  // role: voltage

// Data: replace this block with your own records, one object per row
// (simulated NRZ signal: random bits, sigmoid transitions, Gaussian noise and jitter)
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};
const randn = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-12))) * Math.cos(2 * Math.PI * rand());
const sigmoid = (x) => 1 / (1 + Math.exp(-x));
const data = Array.from({ length: NUM_TRACES }, (_, tr) => {
  const b = [rand(), rand(), rand(), rand()].map((v) => (v > 0.5 ? 1 : 0));
  const j = [randn() * JITTER_SIGMA, randn() * JITTER_SIGMA, randn() * JITTER_SIGMA];
  return Array.from({ length: SAMPLES_PER_UI * 2 + 1 }, (_, i) => {
    const time = i / SAMPLES_PER_UI;
    const v =
      b[0] +
      (b[1] - b[0]) * sigmoid(BW * (time - j[0])) +
      (b[2] - b[1]) * sigmoid(BW * (time - 1 - j[1])) +
      (b[3] - b[2]) * sigmoid(BW * (time - 2 - j[2])) +
      randn() * NOISE_SIGMA;
    return { [TRACE]: tr, [TIME]: time, [VOLTAGE]: v };
  });
}).flat();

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

const times = data.map((d) => d[TIME]);
const volts = data.map((d) => d[VOLTAGE]);
const tMin = times.reduce((m, v) => Math.min(m, v), Infinity);
const tMax = times.reduce((m, v) => Math.max(m, v), -Infinity);
const vMin = volts.reduce((m, v) => Math.min(m, v), Infinity);
const vMax = volts.reduce((m, v) => Math.max(m, v), -Infinity);
const vMid = (vMin + vMax) / 2;
const vPad = (vMax - vMin) * 0.06;

const traces = new Map();
data.forEach((d) => {
  if (!traces.has(d[TRACE])) traces.set(d[TRACE], []);
  traces.get(d[TRACE]).push({ x: d[TIME], y: d[VOLTAGE] });
});

// Density per region: samples counted on a time x voltage grid (3x3 smoothed), so a
// trace segment takes the color of how often traces pass through where it lies.
const T_BINS = 100;
const V_BINS = 70;
// Time bins are assigned from integer half-sample steps (segment midpoints fall on the
// half steps), so a sample on a bin edge always lands in the same bin.
const U_MAX = Math.round((tMax - tMin) * SAMPLES_PER_UI * 2);
const binT = (x) => Math.min(T_BINS - 1, Math.floor((Math.round((x - tMin) * SAMPLES_PER_UI * 2) * T_BINS) / U_MAX));
const binV = (y) => Math.min(V_BINS - 1, Math.floor(((y - vMin) / (vMax - vMin)) * V_BINS));
const rawCounts = Array.from({ length: T_BINS }, () => new Array(V_BINS).fill(0));
data.forEach((d) => rawCounts[binT(d[TIME])][binV(d[VOLTAGE])]++);
// Each bin is divided by the number of samples per trace that fall into it.
const samplesInBin = new Array(T_BINS).fill(0);
traces.values().next().value.forEach((p) => samplesInBin[binT(p.x)]++);
const counts = rawCounts.map((col, i) => col.map((c) => c / Math.max(1, samplesInBin[i])));
const smooth = counts.map((col, i) =>
  col.map((_, j) => {
    let sum = 0;
    for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) sum += counts[i + di]?.[j + dj] ?? 0;
    return sum / 9;
  })
);
const maxDensity = smooth.reduce((m, col) => Math.max(m, ...col), 0);
const NUM_TIERS = 8;
const tierOf = (x, y) => {
  const share = smooth[binT(x)][binV(y)] / maxDensity;
  return Math.min(NUM_TIERS - 1, Math.floor(Math.sqrt(share) * NUM_TIERS));
};

// One dataset per density tier, sparse first so the dense bands land on top;
// consecutive segments of a trace in one tier form a run, runs are split by null gaps.
const tierPoints = Array.from({ length: NUM_TIERS }, () => []);
const lastEnd = new Array(NUM_TIERS).fill(null);
traces.forEach((pts) => {
  lastEnd.fill(null);
  for (let i = 1; i < pts.length; i++) {
    const k = tierOf((pts[i - 1].x + pts[i].x) / 2, (pts[i - 1].y + pts[i].y) / 2);
    if (lastEnd[k] !== i - 1) {
      if (tierPoints[k].length) tierPoints[k].push({ x: pts[i - 1].x, y: null });
      tierPoints[k].push(pts[i - 1]);
    }
    tierPoints[k].push(pts[i]);
    lastEnd[k] = i;
  }
});
const hexAlpha = (a) => Math.round(a * 255).toString(16).padStart(2, "0");
const traceDatasets = tierPoints.map((pts, k) => {
  const level = (k + 0.5) / NUM_TIERS;
  return {
    data: pts,
    borderColor: rampAt(t.seqMarks, level) + hexAlpha(0.1 + 0.3 * level),
    borderWidth: 1.5,
    pointRadius: 0,
    pointHitRadius: 8,
    fill: false,
    tension: 0,
    spanGaps: false,
  };
});

// Eye height at both sampling points (the middle of each unit interval):
// mean of the high rail minus 3 sigma, down to the mean of the low rail plus 3 sigma.
const centers = [tMin + (tMax - tMin) * 0.25, tMin + (tMax - tMin) * 0.75];
const meanOf = (a) => a.reduce((s, v) => s + v, 0) / a.length;
const sdOf = (a) => Math.sqrt(meanOf(a.map((v) => (v - meanOf(a)) ** 2)));
const eyeAt = (center) => {
  const vs = data.filter((d) => Math.abs(d[TIME] - center) < 0.5 / SAMPLES_PER_UI).map((d) => d[VOLTAGE]);
  const low = vs.filter((v) => v < vMid);
  const high = vs.filter((v) => v >= vMid);
  return { lo: meanOf(low) + 3 * sdOf(low), hi: meanOf(high) - 3 * sdOf(high) };
};
const eyes = centers.map(eyeAt);

const eyeAnnotationPlugin = {
  id: "eyeAnnotation",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const xs = chart.scales.x;
    const ys = chart.scales.y;
    const tick = 8;

    ctx.save();
    ctx.globalAlpha = 0.75;
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    centers.forEach((c, k) => {
      const xC = xs.getPixelForValue(c);
      const yTop = ys.getPixelForValue(eyes[k].hi);
      const yBot = ys.getPixelForValue(eyes[k].lo);
      ctx.setLineDash([4, 3]);
      ctx.beginPath(); ctx.moveTo(xC, yTop); ctx.lineTo(xC, yBot); ctx.stroke();
      ctx.setLineDash([]);
      ctx.beginPath(); ctx.moveTo(xC - tick, yTop); ctx.lineTo(xC + tick, yTop); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(xC - tick, yBot); ctx.lineTo(xC + tick, yBot); ctx.stroke();
    });

    ctx.globalAlpha = 0.95;
    ctx.fillStyle = t.ink;
    ctx.font = "500 15px sans-serif";
    ctx.textAlign = "left";
    centers.forEach((c, k) => {
      const xC = xs.getPixelForValue(c);
      // baseline just above the 0.5 V grid line
      ctx.fillText(`Eye H ≈ ${(eyes[k].hi - eyes[k].lo).toFixed(2)} V`, xC + tick + 6, ys.getPixelForValue(0.5) - 6);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets: traceDatasets },
  plugins: [eyeAnnotationPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    layout: { padding: { top: 4, right: 24, bottom: 10, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "eye-diagram-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 8, bottom: 16 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (c) => `${TIME}: ${c.parsed.x.toFixed(2)}, ${VOLTAGE}: ${c.parsed.y.toFixed(2)}`,
        },
      },
    },
    interaction: { mode: "nearest", intersect: true },
    scales: {
      x: {
        type: "linear",
        min: tMin,
        max: tMax,
        title: { display: true, text: TIME, color: t.ink, font: { size: 16, weight: "500" } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.5 },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        min: vMin - vPad,
        max: vMax + vPad,
        title: { display: true, text: VOLTAGE, color: t.ink, font: { size: 16, weight: "500" } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.5 },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
