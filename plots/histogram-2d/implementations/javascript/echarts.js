// anyplot.ai
// histogram-2d: 2D Histogram Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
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
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-12);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const correlation = 0.55;
  for (let i = 0; i < 16000; i++) {
    const z1 = randNormal();
    const z2 = randNormal();
    const zCorrelated = correlation * z1 + Math.sqrt(1 - correlation * correlation) * z2;
    const age = 42 + z1 * 13;
    const frequency = 8 + zCorrelated * 3;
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

// Bin range snapped to whole units so the axes carry round ticks
const X_SNAP = 5;
const Y_SNAP = 2;
const xLo = Math.floor(xs.reduce((a, b) => Math.min(a, b), Infinity) / X_SNAP) * X_SNAP;
const xHi = Math.ceil(xs.reduce((a, b) => Math.max(a, b), -Infinity) / X_SNAP) * X_SNAP;
const yLo = Math.floor(ys.reduce((a, b) => Math.min(a, b), Infinity) / Y_SNAP) * Y_SNAP;
const yHi = Math.ceil(ys.reduce((a, b) => Math.max(a, b), -Infinity) / Y_SNAP) * Y_SNAP;
const xStep = (xHi - xLo) / BIN_COUNT;
const yStep = (yHi - yLo) / BIN_COUNT;

const binCounts = Array.from({ length: BIN_COUNT }, () => new Array(BIN_COUNT).fill(0));
for (let i = 0; i < xs.length; i++) {
  const xi = Math.min(BIN_COUNT - 1, Math.floor((xs[i] - xLo) / xStep));
  const yi = Math.min(BIN_COUNT - 1, Math.floor((ys[i] - yLo) / yStep));
  binCounts[yi][xi] += 1;
}

// One record per non-empty bin: [x0, y0, count]
const heatmapData = [];
let maxCount = 0;
for (let yi = 0; yi < BIN_COUNT; yi++) {
  for (let xi = 0; xi < BIN_COUNT; xi++) {
    const count = binCounts[yi][xi];
    if (count > 0) {
      heatmapData.push([xLo + xi * xStep, yLo + yi * yStep, count]);
      maxCount = Math.max(maxCount, count);
    }
  }
}

// Color bar: a thin strip of count slices drawn against its own value axis, so it carries round ticks
const SLICES = 100;
const barData = Array.from({ length: SLICES }, (_, k) => [0, (k * maxCount) / SLICES, ((k + 0.5) * maxCount) / SLICES]);

// Draws a bin as a rectangle between its lower-left corner and the next corner
const binRect = (wStep, hStep) => (params, api) => {
  const [x0, y0] = [api.value(0), api.value(1)];
  const p0 = api.coord([x0, y0]);
  const p1 = api.coord([x0 + wStep, y0 + hStep]);
  return {
    type: "rect",
    shape: { x: p0[0], y: p1[1], width: p1[0] - p0[0], height: p0[1] - p1[1], r: 2 },
    style: api.style({ stroke: t.pageBg, lineWidth: 1.5 }),
    emphasis: { style: { stroke: t.ink, lineWidth: 2 } },
  };
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "histogram-2d · javascript · echarts · anyplot.ai",
    subtext: `Older customers purchase more often — sample correlation r = ${sampleCorrelation.toFixed(2)}`,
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
      const [x0, y0, count] = params.value;
      if (params.seriesIndex === 1) return `Count: ${Math.round(count)}`;
      return `Age: ${x0.toFixed(1)}–${(x0 + xStep).toFixed(1)} yrs<br/>Purchases: ${y0.toFixed(1)}–${(y0 + yStep).toFixed(1)}/yr<br/>Count: ${count}`;
    },
  },
  grid: [
    { left: 120, right: 190, top: 130, bottom: 120 },
    { right: 80, width: 30, top: 130, bottom: 120 },
  ],
  xAxis: [
    {
      type: "value",
      gridIndex: 0,
      min: xLo,
      max: xHi,
      interval: X_SNAP,
      name: AGE,
      nameLocation: "middle",
      nameGap: 50,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { lineStyle: { color: t.inkSoft } },
      splitLine: { show: false },
    },
    { type: "value", gridIndex: 1, min: 0, max: 1, show: false },
  ],
  yAxis: [
    {
      type: "value",
      gridIndex: 0,
      min: yLo,
      max: yHi,
      interval: Y_SNAP,
      name: PURCHASES,
      nameLocation: "middle",
      nameGap: 60,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { lineStyle: { color: t.inkSoft } },
      splitLine: { show: false },
    },
    {
      type: "value",
      gridIndex: 1,
      position: "right",
      min: 0,
      max: maxCount,
      interval: 100,
      name: "Point count",
      nameLocation: "end",
      nameGap: 20,
      nameTextStyle: { color: t.ink, fontSize: 16, align: "center" },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { show: false },
      axisTick: { lineStyle: { color: t.inkSoft } },
      splitLine: { show: false },
    },
  ],
  visualMap: {
    show: false,
    type: "continuous",
    seriesIndex: [0, 1],
    dimension: 2,
    min: 0,
    max: maxCount,
    inRange: { color: imprintSeq },
  },
  series: [
    {
      type: "custom",
      name: "bins",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: heatmapData,
      encode: { x: 0, y: 1, tooltip: [0, 1, 2] },
      renderItem: binRect(xStep, yStep),
    },
    {
      type: "custom",
      name: "scale",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: barData,
      encode: { x: 0, y: 1 },
      silent: true,
      renderItem: (params, api) => {
        const p0 = api.coord([0, api.value(1)]);
        const p1 = api.coord([1, api.value(1) + maxCount / SLICES]);
        return {
          type: "rect",
          shape: { x: p0[0], y: p1[1], width: p1[0] - p0[0], height: p0[1] - p1[1] + 0.5 },
          style: api.style({ stroke: "none" }),
        };
      },
    },
  ],
});
