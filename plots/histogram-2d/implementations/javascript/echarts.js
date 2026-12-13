// anyplot.ai
// histogram-2d: 2D Histogram Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05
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

const xMin = xs.reduce((a, b) => Math.min(a, b), Infinity);
const yMin = ys.reduce((a, b) => Math.min(a, b), Infinity);
const xStep = (xs.reduce((a, b) => Math.max(a, b), -Infinity) - xMin) / BIN_COUNT;
const yStep = (ys.reduce((a, b) => Math.max(a, b), -Infinity) - yMin) / BIN_COUNT;

const binCounts = Array.from({ length: BIN_COUNT }, () => new Array(BIN_COUNT).fill(0));
for (let i = 0; i < xs.length; i++) {
  const xi = Math.min(BIN_COUNT - 1, Math.floor((xs[i] - xMin) / xStep));
  const yi = Math.min(BIN_COUNT - 1, Math.floor((ys[i] - yMin) / yStep));
  binCounts[yi][xi] += 1;
}

const xLabels = Array.from({ length: BIN_COUNT }, (_, i) => (xMin + (i + 0.5) * xStep).toFixed(0));
const yLabels = Array.from({ length: BIN_COUNT }, (_, i) => (yMin + (i + 0.5) * yStep).toFixed(1));

const heatmapData = [];
let maxCount = 0;
for (let yi = 0; yi < BIN_COUNT; yi++) {
  for (let xi = 0; xi < BIN_COUNT; xi++) {
    const count = binCounts[yi][xi];
    if (count > 0) {
      heatmapData.push([xi, yi, count]);
      maxCount = Math.max(maxCount, count);
    }
  }
}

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
      const [xi, yi, count] = params.value;
      return `Age: ${xLabels[xi]} yrs<br/>Purchases: ${yLabels[yi]}/yr<br/>Count: ${count}`;
    },
  },
  grid: { left: 120, right: 100, top: 130, bottom: 120 },
  xAxis: {
    type: "category",
    data: xLabels,
    name: AGE,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 3 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitArea: { show: false },
  },
  yAxis: {
    type: "category",
    data: yLabels,
    name: PURCHASES,
    nameLocation: "middle",
    nameGap: 75,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 3 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitArea: { show: false },
  },
  visualMap: {
    type: "continuous",
    min: 0,
    max: maxCount,
    calculable: true,
    orient: "vertical",
    right: 10,
    top: "middle",
    text: ["Point count", ""],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: imprintSeq },
  },
  series: [
    {
      type: "heatmap",
      data: heatmapData,
      itemStyle: { borderColor: t.pageBg, borderWidth: 1, borderRadius: 2 },
      emphasis: { itemStyle: { borderColor: t.ink, borderWidth: 2, shadowBlur: 0 } },
    },
  ],
});
