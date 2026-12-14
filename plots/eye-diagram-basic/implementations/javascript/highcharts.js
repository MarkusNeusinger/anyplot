// anyplot.ai
// eye-diagram-basic: Signal Integrity Eye Diagram
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-18

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TRACE = "trace_id"; // role: trace_id
const TIME = "Time (UI)"; // role: time
const VOLTAGE = "Voltage (V)"; // role: voltage

// Constants: NRZ signal of a PCIe-style serial link
let seed = 42; // fixed-seed LCG: the browser has no seeded Math.random
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};
const randn = () => Math.sqrt(-2 * Math.log(rand() + 1e-10)) * Math.cos(2 * Math.PI * rand());
const sigmoid = (x) => 1 / (1 + Math.exp(-x));

const V_HIGH = 0.85;
const V_LOW = 0.15;
const RISE_K = 14; // sigmoid steepness, ~0.1 UI rise time
const NOISE_SIGMA = 0.04; // Gaussian noise (V)
const JITTER_SIGMA = 0.03; // edge jitter (UI)
const SAMPLES = 200; // 100 per UI over the 2 UI window
const TRACES_PER_PATTERN = 30; // 8 three-bit patterns x 30 = 240 traces

// Data: one row per sample of each trace
const data = Array.from({ length: 8 * TRACES_PER_PATTERN }, (_, trace) => {
  const pattern = Math.floor(trace / TRACES_PER_PATTERN);
  const levels = [(pattern >> 2) & 1, (pattern >> 1) & 1, pattern & 1].map((b) => (b ? V_HIGH : V_LOW));
  const j0 = randn() * JITTER_SIGMA;
  const j1 = randn() * JITTER_SIGMA;
  return Array.from({ length: SAMPLES }, (_, i) => {
    const time = (i / (SAMPLES - 1)) * 2;
    const volts =
      levels[0] +
      (levels[1] - levels[0]) * sigmoid(RISE_K * (time - j0)) +
      (levels[2] - levels[1]) * sigmoid(RISE_K * (time - 1 - j1)) +
      randn() * NOISE_SIGMA;
    return { [TRACE]: trace, [TIME]: time, [VOLTAGE]: volts };
  });
}).flat();

// Plot: fold every trace into a 2D histogram; each cell is colored by how often traces cross it
const rows = data.filter((d) => d[TIME] != null && d[VOLTAGE] != null);
const times = rows.map((d) => d[TIME]);
const volts = rows.map((d) => d[VOLTAGE]);
const lowest = (xs) => xs.reduce((a, b) => Math.min(a, b), Infinity);
const highest = (xs) => xs.reduce((a, b) => Math.max(a, b), -Infinity);
const tMin = lowest(times);
const tMax = highest(times);
const pad = 0.06 * (highest(volts) - lowest(volts));
const vMin = lowest(volts) - pad;
const vMax = highest(volts) + pad;
const NX = 240;
const NY = 120;
const SUB = 4; // sub-steps per sample interval so steep edges leave no gaps
const cell = (x, v) => [
  Math.min(NX - 1, Math.floor(((x - tMin) / (tMax - tMin)) * NX)),
  Math.min(NY - 1, Math.floor(((v - vMin) / (vMax - vMin)) * NY)),
];

const byTrace = new Map();
rows.forEach((d) => {
  if (!byTrace.has(d[TRACE])) byTrace.set(d[TRACE], []);
  byTrace.get(d[TRACE]).push(d);
});
const counts = new Map();
byTrace.forEach((trace) => {
  trace.sort((a, b) => a[TIME] - b[TIME]);
  for (let i = 1; i < trace.length; i++) {
    for (let s = 0; s < SUB; s++) {
      const f = s / SUB;
      const [cx, cy] = cell(
        trace[i - 1][TIME] + f * (trace[i][TIME] - trace[i - 1][TIME]),
        trace[i - 1][VOLTAGE] + f * (trace[i][VOLTAGE] - trace[i - 1][VOLTAGE]),
      );
      counts.set(cy * NX + cx, (counts.get(cy * NX + cx) || 0) + 1);
    }
  }
});
const peak = Math.sqrt(highest([...counts.values()]));
const hexToRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const rampColor = (u) => {
  const stops = t.seqFields;
  let hi = stops.findIndex(([pos]) => pos >= u);
  if (hi < 0) hi = stops.length - 1;
  const lo = Math.max(hi - 1, 0);
  const span = stops[hi][0] - stops[lo][0] || 1;
  const f = Math.min(Math.max((u - stops[lo][0]) / span, 0), 1);
  const a = hexToRgb(stops[lo][1]);
  const b = hexToRgb(stops[hi][1]);
  return `rgb(${a.map((c, i) => Math.round(c + f * (b[i] - c))).join(",")})`;
};
const points = [...counts].map(([key, n]) => ({
  x: tMin + (((key % NX) + 0.5) / NX) * (tMax - tMin),
  y: vMin + ((Math.floor(key / NX) + 0.5) / NY) * (vMax - vMin),
  color: rampColor(Math.sqrt(n) / peak), // square root keeps faint transition paths visible next to the dense levels
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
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
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: VOLTAGE, style: { color: t.inkSoft, fontSize: "16px" } },
    min: vMin,
    max: vMax,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 0.25,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
      turboThreshold: 0,
      enableMouseTracking: false,
      states: { hover: { enabled: false }, inactive: { opacity: 1 } },
    },
    scatter: {
      marker: { symbol: "square", radius: 3.4, lineWidth: 0 },
    },
  },
  series: [{ type: "scatter", name: "Trace density", data: points }],
});
