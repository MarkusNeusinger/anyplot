// anyplot.ai
// eye-diagram-basic: Signal Integrity Eye Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (UI)"; // role: time
const VOLTAGE = "Voltage (V)"; // role: voltage
const TRACE = "Trace"; // role: trace_id

// Seeded LCG so the simulated signal is deterministic (no Math.random)
function makeLcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Simulated NRZ signal: random bits, Gaussian noise, timing jitter, sigmoid transitions
function simulate() {
  const rows = [];
  const lcg = makeLcg(42);
  const gauss = () => Math.sqrt(-2 * Math.log(Math.max(lcg(), 1e-10))) * Math.cos(2 * Math.PI * lcg());
  const sigmoid = (x, center) => 1 / (1 + Math.exp(-30 * (x - center))); // band-limited transition
  const NUM_TRACES = 400;
  const SAMPLES = 200;
  const NOISE_SIGMA = 0.05; // 5% of amplitude
  const JITTER_SIGMA = 0.03; // 3% of a UI
  for (let tr = 0; tr < NUM_TRACES; tr++) {
    const b0 = lcg() < 0.5 ? 0 : 1;
    const b1 = lcg() < 0.5 ? 0 : 1;
    const b2 = lcg() < 0.5 ? 0 : 1;
    const b3 = lcg() < 0.5 ? 0 : 1;
    const j0 = gauss() * JITTER_SIGMA;
    const j1 = gauss() * JITTER_SIGMA;
    const j2 = gauss() * JITTER_SIGMA;
    for (let s = 0; s < SAMPLES; s++) {
      const time = (s / (SAMPLES - 1)) * 2;
      const volt = b0 + (b1 - b0) * sigmoid(time, j0) + (b2 - b1) * sigmoid(time, 1 + j1) + (b3 - b2) * sigmoid(time, 2 + j2) + gauss() * NOISE_SIGMA;
      rows.push({ [TRACE]: tr, [TIME]: time, [VOLTAGE]: volt });
    }
  }
  return rows;
}

// Data: replace this block with your own samples, one object per row
const data = simulate();

// Plot: reads only data and the constants above
const minOf = (a) => a.reduce((m, v) => (v < m ? v : m), Infinity);
const maxOf = (a) => a.reduce((m, v) => (v > m ? v : m), -Infinity);
const times = data.map((d) => d[TIME]);
const volts = data.map((d) => d[VOLTAGE]);
const T_MIN = minOf(times);
const T_MAX = maxOf(times);
const V_MIN = Math.floor(minOf(volts) * 2) / 2;
const V_MAX = Math.ceil(maxOf(volts) * 2) / 2;
const T_BINS = 200;
const V_BINS = 100;
const tBin = (x) => Math.min(T_BINS - 1, Math.floor(((x - T_MIN) / (T_MAX - T_MIN)) * T_BINS));
const vBin = (x) => Math.min(V_BINS - 1, Math.max(0, Math.floor(((x - V_MIN) / (V_MAX - V_MIN)) * V_BINS)));

const grid = new Uint32Array(T_BINS * V_BINS);
for (const d of data) grid[tBin(d[TIME]) * V_BINS + vBin(d[VOLTAGE])]++;

// Sqrt-normalize density for perceptual dynamic range
const sqrtMax = Math.sqrt(maxOf(grid));
const heatData = [];
for (let ti = 0; ti < T_BINS; ti++) {
  for (let vi = 0; vi < V_BINS; vi++) {
    const c = grid[ti * V_BINS + vi];
    if (c > 0) heatData.push([ti, vi, Math.sqrt(c) / sqrtMax]);
  }
}

const timeLabels = Array.from({ length: T_BINS }, (_, i) => (T_MIN + ((i + 0.5) / T_BINS) * (T_MAX - T_MIN)).toFixed(3));
const voltLabels = Array.from({ length: V_BINS }, (_, i) => (V_MIN + ((i + 0.5) / V_BINS) * (V_MAX - V_MIN)).toFixed(3));
const tLabel = (x) => timeLabels[tBin(x)];
const vLabel = (x) => voltLabels[vBin(x)];

// Eye measurements computed from the samples
const mid = (T_MIN + T_MAX) / 4; // middle of the first bit period
const nearMid = data.filter((d) => Math.abs(d[TIME] - mid) < 0.05);
const midVolts = nearMid.map((d) => d[VOLTAGE]);
const eyeLow = maxOf(midVolts.filter((v) => v < 0.5));
const eyeHigh = minOf(midVolts.filter((v) => v >= 0.5));
const vCross = (eyeLow + eyeHigh) / 2;
const crossing = data.filter((d) => Math.abs(d[VOLTAGE] - vCross) < 0.1);
const eyeLeft = maxOf(crossing.filter((d) => d[TIME] < mid).map((d) => d[TIME]));
const eyeRight = minOf(crossing.filter((d) => d[TIME] > mid && d[TIME] < 3 * mid).map((d) => d[TIME]));
const eyeHeight = eyeHigh - eyeLow;
const eyeWidth = eyeRight - eyeLeft;

// Imprint sequential ramp (fields stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",

  title: {
    text: "eye-diagram-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 28, fontWeight: "bold" },
  },

  grid: { left: 110, right: 150, top: 90, bottom: 90 },

  xAxis: {
    type: "category",
    data: timeLabels,
    name: TIME,
    nameLocation: "middle",
    nameGap: 48,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: {
      interval: (idx) => idx % 50 === 0 || idx === T_BINS - 1,
      formatter: (val) => parseFloat(val).toFixed(1),
      color: t.inkSoft,
      fontSize: 16,
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  yAxis: {
    type: "category",
    data: voltLabels,
    name: VOLTAGE,
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: {
      interval: (idx) => idx % 25 === 0 || idx === V_BINS - 1,
      formatter: (val) => parseFloat(val).toFixed(1),
      color: t.inkSoft,
      fontSize: 16,
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  visualMap: {
    type: "continuous",
    min: 0,
    max: 1,
    calculable: false,
    orient: "vertical",
    right: 24,
    top: "center",
    itemHeight: 240,
    text: ["Dense", "Sparse"],
    textStyle: { color: t.inkSoft, fontSize: 16 },
    inRange: { color: ramp },
  },

  series: [
    {
      type: "heatmap",
      data: heatData,
      progressive: 0, // draw every cell in one pass so the screenshot is complete
      emphasis: { disabled: true },
      markLine: {
        silent: true,
        animation: false,
        symbol: "none",
        label: { show: false },
        data: [
          // Eye height: vertical arrow at mid-bit
          [
            {
              coord: [tLabel(mid), vLabel(eyeLow)],
              symbol: "arrow",
              symbolSize: 9,
              lineStyle: { type: "solid", color: t.ink, width: 3 },
            },
            {
              coord: [tLabel(mid), vLabel(eyeHigh)],
              symbol: "arrow",
              symbolSize: 9,
              label: { show: true, formatter: `Height ${eyeHeight.toFixed(2)} V`, color: t.ink, fontSize: 16, fontWeight: "bold", position: "insideStartTop", distance: 6 },
            },
          ],
          // Eye width: horizontal arrow at the crossing level
          [
            {
              coord: [tLabel(eyeLeft), vLabel(vCross)],
              symbol: "arrow",
              symbolSize: 9,
              lineStyle: { type: "solid", color: t.ink, width: 3 },
            },
            {
              coord: [tLabel(eyeRight), vLabel(vCross)],
              symbol: "arrow",
              symbolSize: 9,
              label: { show: true, formatter: `Width ${eyeWidth.toFixed(2)} UI`, color: t.ink, fontSize: 16, fontWeight: "bold", position: "insideEndTop", distance: 6 },
            },
          ],
        ],
      },
    },
  ],
});
