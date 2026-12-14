// anyplot.ai
// recurrence-basic: Recurrence Plot for Nonlinear Time Series
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time Index";  // role: time
const VALUE = "x (Lorenz)";  // role: value
const THRESHOLD = "Threshold";  // role: threshold

// Data: Lorenz attractor (sigma=10, rho=28, beta=8/3) x-component, one row per time step
const data = (() => {
  const dt = 0.02;
  let lx = 1.0, ly = 0.0, lz = 0.0;
  const step = () => {
    const dxk = 10 * (ly - lx);
    const dyk = lx * (28 - lz) - ly;
    const dzk = lx * ly - (8 / 3) * lz;
    lx += dxk * dt;
    ly += dyk * dt;
    lz += dzk * dt;
  };
  for (let k = 0; k < 300; k++) step(); // burn-in onto the strange attractor
  return Array.from({ length: 308 }, (_, k) => {
    step();
    return { [TIME]: k, [VALUE]: lx, [THRESHOLD]: null };
  });
})();

// Plot: time-delay embedding (Takens), state(i) = (x[i], x[i + DELAY]), Euclidean distances
const DELAY = 8;
const npts = data.length - DELAY;
const series = data.map((d) => d[VALUE]);
const emX = series.slice(0, npts);
const emY = series.slice(DELAY, npts + DELAY);
const rawDist = new Float32Array(npts * npts);
let maxDist = 0;
for (let i = 0; i < npts; i++) {
  for (let j = i + 1; j < npts; j++) {
    const val = Math.hypot(emX[i] - emX[j], emY[i] - emY[j]);
    rawDist[i * npts + j] = val;
    rawDist[j * npts + i] = val;
    if (val > maxDist) maxDist = val;
  }
}
// [col, row, distance normalized to 0..1]; the main diagonal stays 0
// long series are thinned to at most 300 cells per axis so the page stays light
const stride = Math.ceil(npts / 300);
const picks = Array.from({ length: Math.ceil(npts / stride) }, (_, k) => k * stride);
const cells = [];
picks.forEach((i, row) => {
  picks.forEach((j, col) => cells.push([col, row, rawDist[i * npts + j] / maxDist]));
});
const timeLabels = picks.map((k) => data[k][TIME]);

// visualMap takes evenly spaced colors: sample the Imprint fields ramp at 256 steps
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
  title: [
    {
      text: "recurrence-basic · javascript · echarts · anyplot.ai",
      left: "center",
      top: 18,
      textStyle: { color: t.ink, fontSize: 22 },
    },
    {
      text: "Distance",
      right: 14,
      top: "36%",
      textStyle: { color: t.inkSoft, fontSize: 16, fontWeight: "normal" },
    },
  ],
  visualMap: {
    min: 0,
    max: 1,
    calculable: false,
    show: true,
    orient: "vertical",
    right: 20,
    top: "middle",
    itemWidth: 18,
    itemHeight: 180,
    text: [`${maxDist.toFixed(1)} (far)`, "0 (near)"],
    textStyle: { color: t.inkSoft, fontSize: 15 },
    inRange: { color: ramp },
  },
  grid: { left: 90, right: 100, top: 76, bottom: 82 },
  xAxis: {
    type: "category",
    data: timeLabels,
    name: TIME,
    nameLocation: "center",
    nameGap: 38,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13, interval: Math.max(0, Math.floor(picks.length / 6) - 1) },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: timeLabels,
    name: TIME,
    nameLocation: "center",
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13, interval: Math.max(0, Math.floor(picks.length / 6) - 1) },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      type: "heatmap",
      data: cells,
      progressive: 0,
      emphasis: { disabled: true },
    },
  ],
});
