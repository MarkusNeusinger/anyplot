// anyplot.ai
// histogram-2d: 2D Histogram Heatmap
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Imprint sequential ramp (fields stops, theme-aware), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const imprintSeq = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// Constants
const BIN_COUNT = 20; // bins per axis: fine enough for the tilt, coarse enough for a smooth gradient

// Columns: set these to your data's column names
const AGE = "Customer Age (years)"; // role: x
const PURCHASES = "Purchases per Year"; // role: y

// Data: replace this block with your own records, one object per row
const data = (() => {
  const rows = [];
  let state = 42;
  const rand = () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-12);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // Main segment: purchases rise with age and their spread widens; second segment: young frequent buyers
  while (rows.length < 15000) {
    const z1 = randNormal();
    const z2 = randNormal();
    const isYoungSegment = rand() < 0.2;
    const age = isYoungSegment ? 26 + z1 * 4 : 46 + z1 * 12;
    const frequency = isYoungSegment ? 13 + z2 * 1.8 : 4 + 0.12 * (age - 18) + z2 * (1.2 + 0.05 * (age - 18));
    if (age >= 18 && age <= 75 && frequency >= 0) {
      rows.push({ [AGE]: age, [PURCHASES]: frequency });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[AGE] != null && d[PURCHASES] != null);
const xs = rows.map((d) => d[AGE]);
const ys = rows.map((d) => d[PURCHASES]);

// Pearson correlation of the sample, surfaced in the subtitle
function pearson(a, b) {
  const n = a.length;
  const meanA = a.reduce((s, v) => s + v, 0) / n;
  const meanB = b.reduce((s, v) => s + v, 0) / n;
  let cov = 0;
  let varA = 0;
  let varB = 0;
  for (let i = 0; i < n; i++) {
    cov += (a[i] - meanA) * (b[i] - meanB);
    varA += (a[i] - meanA) ** 2;
    varB += (b[i] - meanB) ** 2;
  }
  return cov / Math.sqrt(varA * varB);
}
const sampleCorrelation = pearson(xs, ys);

// Bin edges sit on whole values so each bin spans a clean interval of the axis
const maxOf = (a) => a.reduce((m, v) => Math.max(m, v), -Infinity);
const minOf = (a) => a.reduce((m, v) => Math.min(m, v), Infinity);
const xBin = Math.ceil((maxOf(xs) - minOf(xs)) / BIN_COUNT);
const yBin = Math.ceil((maxOf(ys) - minOf(ys)) / BIN_COUNT);
const xStart = Math.floor(minOf(xs) / xBin) * xBin;
const yStart = Math.floor(minOf(ys) / yBin) * yBin;
const nx = Math.ceil((maxOf(xs) - xStart) / xBin + 1e-9);
const ny = Math.ceil((maxOf(ys) - yStart) / yBin + 1e-9);

const binCounts = Array.from({ length: ny }, () => new Array(nx).fill(0));
for (let i = 0; i < xs.length; i++) {
  const xi = Math.min(nx - 1, Math.floor((xs[i] - xStart) / xBin));
  const yi = Math.min(ny - 1, Math.floor((ys[i] - yStart) / yBin));
  binCounts[yi][xi] += 1;
}

// One row per occupied bin: its edges and count; empty bins stay blank
const heatmapData = [];
let maxCount = 0;
for (let yi = 0; yi < ny; yi++) {
  for (let xi = 0; xi < nx; xi++) {
    const count = binCounts[yi][xi];
    if (count > 0) {
      heatmapData.push([xStart + xi * xBin, yStart + yi * yBin, count]);
      maxCount = Math.max(maxCount, count);
    }
  }
}

// Round tick values (multiples of a tick step) at their true positions along each axis
const roundTicks = (lo, hi, step) =>
  Array.from({ length: Math.floor(hi / step) - Math.ceil(lo / step) + 1 }, (_, k) => (Math.ceil(lo / step) + k) * step);
const xTicks = roundTicks(xStart, xStart + nx * xBin, 10);
const yTicks = roundTicks(yStart, yStart + ny * yBin, 4);

// Color bar: round count ticks, top end rounded up to the next tick
const countStep = [10, 20, 25, 50, 100, 200, 250, 500].find((s) => maxCount / s <= 5);
const countMax = Math.ceil(maxCount / countStep) * countStep;
const colorAt = (count) => imprintSeq[Math.round((count / countMax) * 255)];

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "histogram-2d · javascript · echarts · anyplot.ai",
    subtext: `A young frequent-buyer group sits apart from the main customers — sample correlation r = ${sampleCorrelation.toFixed(2)}`,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) => {
      if (params.seriesIndex !== 0) return "";
      const [x0, y0, count] = params.value;
      return `Age: ${x0}–${x0 + xBin} yrs<br/>Purchases: ${y0}–${y0 + yBin}/yr<br/>Count: ${count}`;
    },
  },
  grid: [
    { left: 120, right: 190, top: 130, bottom: 120 },
    { right: 80, width: 34, top: 130, bottom: 120 },
  ],
  xAxis: [
    {
      gridIndex: 0,
      type: "value",
      min: xStart,
      max: xStart + nx * xBin,
      name: AGE,
      nameLocation: "middle",
      nameGap: 50,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14, customValues: xTicks },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    { gridIndex: 1, type: "value", min: 0, max: 1, show: false },
  ],
  yAxis: [
    {
      gridIndex: 0,
      type: "value",
      min: yStart,
      max: yStart + ny * yBin,
      name: PURCHASES,
      nameLocation: "middle",
      nameGap: 75,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14, customValues: yTicks },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    {
      gridIndex: 1,
      type: "value",
      position: "right",
      min: 0,
      max: countMax,
      interval: countStep,
      name: "Point count",
      nameLocation: "end",
      nameGap: 22,
      nameTextStyle: { color: t.inkSoft, fontSize: 14, align: "right" },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],
  series: [
    {
      type: "custom",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: heatmapData,
      renderItem: (params, api) => {
        const [x0, y0] = [api.value(0), api.value(1)];
        const [px0, py0] = api.coord([x0, y0]);
        const [px1, py1] = api.coord([x0 + xBin, y0 + yBin]);
        return {
          type: "rect",
          shape: { x: px0, y: py1, width: px1 - px0, height: py0 - py1 },
          style: { fill: colorAt(api.value(2)), stroke: colorAt(api.value(2)), lineWidth: 1 },
          emphasis: { style: { stroke: t.ink, lineWidth: 2 } },
        };
      },
    },
    {
      type: "custom",
      xAxisIndex: 1,
      yAxisIndex: 1,
      silent: true,
      data: [[0, 0]],
      renderItem: (params, api) => {
        const [px0, py0] = api.coord([0, 0]);
        const [px1, py1] = api.coord([1, countMax]);
        const stops = Array.from({ length: 17 }, (_, k) => ({ offset: k / 16, color: imprintSeq[Math.min(255, k * 16)] }));
        return {
          type: "rect",
          shape: { x: px0, y: py1, width: px1 - px0, height: py0 - py1 },
          style: { fill: new echarts.graphic.LinearGradient(0, 1, 0, 0, stops) },
        };
      },
    },
  ],
});
