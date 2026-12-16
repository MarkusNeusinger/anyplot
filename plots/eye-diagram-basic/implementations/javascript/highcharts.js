// anyplot.ai
// eye-diagram-basic: Signal Integrity Eye Diagram
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (UI)"; // role: time
const VOLTAGE = "Voltage (V)"; // role: voltage
const TRACE_ID = "Trace"; // role: trace_id

// Data: replace this block with your own records, one object per row
// Simulated PCIe-style NRZ link: all 8 three-bit patterns, sigmoid band-limited
// edges, additive Gaussian noise and random edge jitter, folded into a 0-2 UI window
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};
const randn = () => Math.sqrt(-2 * Math.log(rand() + 1e-10)) * Math.cos(2 * Math.PI * rand());

const V_HIGH = 0.85;
const V_LOW = 0.15;
const RISE_K = 14; // sigmoid steepness (~0.1 UI rise time)
const NOISE_SIGMA = 0.04; // volts
const JITTER_SIGMA = 0.03; // UI
const SAMPLES_PER_UI = 100;
const TRACES_PER_PATTERN = 32;

const data = Array.from({ length: 8 * TRACES_PER_PATTERN }, (_, traceId) => {
  const pattern = Math.floor(traceId / TRACES_PER_PATTERN);
  const [v0, v1, v2] = [(pattern >> 2) & 1, (pattern >> 1) & 1, pattern & 1].map((b) => (b ? V_HIGH : V_LOW));
  const j0 = randn() * JITTER_SIGMA;
  const j1 = randn() * JITTER_SIGMA;
  return Array.from({ length: 2 * SAMPLES_PER_UI }, (_, i) => {
    const time = i / SAMPLES_PER_UI;
    const s0 = 1 / (1 + Math.exp(-RISE_K * (time - j0)));
    const s1 = 1 / (1 + Math.exp(-RISE_K * (time - 1 - j1)));
    const voltage = v0 + (v1 - v0) * s0 + (v2 - v1) * s1 + randn() * NOISE_SIGMA;
    return { [TRACE_ID]: traceId, [TIME]: time, [VOLTAGE]: voltage };
  });
}).flat();

// Plot: bin every sample into a time x voltage grid and color each cell by its count
const times = data.map((d) => d[TIME]);
const volts = data.map((d) => d[VOLTAGE]);
const tMin = times.reduce((a, b) => Math.min(a, b));
const tMax = times.reduce((a, b) => Math.max(a, b));
const vMin = volts.reduce((a, b) => Math.min(a, b));
const vMax = volts.reduce((a, b) => Math.max(a, b));

const NX = 150;
const plotW = window.ANYPLOT_SIZE.width - 190;
const plotH = window.ANYPLOT_SIZE.height - 190;
const cell = plotW / NX;
const NY = Math.round(plotH / cell);
const counts = new Map();
data.forEach((d) => {
  const ix = Math.min(NX - 1, Math.floor(((d[TIME] - tMin) / (tMax - tMin)) * NX));
  const iy = Math.min(NY - 1, Math.floor(((d[VOLTAGE] - vMin) / (vMax - vMin)) * NY));
  counts.set(iy * NX + ix, (counts.get(iy * NX + ix) ?? 0) + 1);
});
const maxCount = [...counts.values()].reduce((a, b) => Math.max(a, b));

// Log-scaled position on the Imprint sequential stops (fields ramp)
const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const densityColor = (count) => {
  const pos = Math.log(count) / Math.log(maxCount);
  const hi = Math.max(1, t.seqFields.findIndex(([p]) => p >= pos));
  const [p0, c0] = t.seqFields[hi - 1];
  const [p1, c1] = t.seqFields[hi];
  const f = (pos - p0) / (p1 - p0);
  const rgb = hexRgb(c0).map((v, i) => Math.round(v + (hexRgb(c1)[i] - v) * f));
  return `rgb(${rgb.join(",")})`;
};
const cells = [...counts].map(([key, value]) => ({
  x: tMin + ((key % NX) + 0.5) * ((tMax - tMin) / NX),
  y: vMin + (Math.floor(key / NX) + 0.5) * ((vMax - vMin) / NY),
  color: densityColor(value),
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginRight: 190,
    events: {
      load() {
        // Color bar for the density ramp: gradient rectangle + log-spaced tick labels
        const r = this.renderer;
        const x = this.chartWidth - 150;
        const top = this.plotTop + 20;
        const h = this.plotHeight - 80;
        r.rect(x, top, 22, h, 0)
          .attr({ fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqFields } })
          .add();
        r.text("Samples per cell", x - 4, top - 12)
          .css({ color: t.inkSoft, fontSize: "14px" })
          .add();
        [1, 10, 100, 1000, maxCount].filter((v) => v <= maxCount && (v === maxCount || v < maxCount / 1.6)).forEach((v) => {
          const y = top + h * (1 - Math.log(v) / Math.log(maxCount));
          r.rect(x + 22, y, 5, 1.5, 0).attr({ fill: t.inkSoft }).add();
          r.text(String(v), x + 32, y + 5).css({ color: t.inkSoft, fontSize: "14px" }).add();
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "eye-diagram-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: TIME, style: { color: t.inkSoft, fontSize: "16px" } },
    min: tMin,
    max: tMax,
    tickInterval: 0.5,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: VOLTAGE, style: { color: t.inkSoft, fontSize: "16px" } },
    min: vMin,
    max: vMax,
    startOnTick: false,
    endOnTick: false,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
      enableMouseTracking: false,
      states: { hover: { enabled: false }, inactive: { opacity: 1 } },
    },
  },
  series: [
    {
      type: "scatter",
      name: "Trace density",
      data: cells,
      marker: { symbol: "square", radius: cell / 2 + 0.3, lineWidth: 0, states: { hover: { enabled: false } } },
    },
  ],
});
