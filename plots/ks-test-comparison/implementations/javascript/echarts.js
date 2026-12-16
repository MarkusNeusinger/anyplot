// anyplot.ai
// ks-test-comparison: Kolmogorov-Smirnov Plot for Distribution Comparison
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Constants
// Semantic color lookup: a "bad" sample takes the matte-red Imprint anchor, others follow the palette
const SEMANTIC = { "Bad customers": t.palette[4] };
const BAND_SHARE = 0.012; // half-width of the highlight band as a share of the plotted score range

// Columns: set these to your data's column names
const GOOD = "Good customers"; // role: sample1
const BAD = "Bad customers"; // role: sample2

// Data: replace this block with your own records, one object per observation
const data = (() => {
  function makeLcg(seed) {
    let state = seed >>> 0;
    return function () {
      state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  }
  function normalSamples(n, mean, std, rng) {
    const out = [];
    while (out.length < n) {
      const u1 = Math.max(rng(), 1e-12);
      const u2 = rng();
      const mag = Math.sqrt(-2 * Math.log(u1));
      out.push(mean + std * mag * Math.cos(2 * Math.PI * u2));
      if (out.length < n) out.push(mean + std * mag * Math.sin(2 * Math.PI * u2));
    }
    return out;
  }
  const rng = makeLcg(42);
  const clip = (v) => Math.min(850, Math.max(300, v));
  const good = normalSamples(400, 680, 55, rng).map(clip);
  const bad = normalSamples(400, 605, 68, rng).map(clip);
  return good.map((g, i) => ({ [GOOD]: g, [BAD]: bad[i] }));
})();

// Plot: reads only data and the constants above
function ecdfPoints(sorted, pad) {
  const n = sorted.length;
  const points = [[sorted[0] - pad, 0]];
  sorted.forEach((value, i) => points.push([value, (i + 1) / n]));
  points.push([sorted[n - 1] + pad, 1]);
  return points;
}

function ecdfValue(sorted, x) {
  let lo = 0;
  let hi = sorted.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (sorted[mid] <= x) lo = mid + 1;
    else hi = mid;
  }
  return lo / sorted.length;
}

const names = [GOOD, BAD];
const samples = names.map((name) =>
  data
    .map((d) => d[name])
    .filter((v) => v != null && Number.isFinite(v))
    .sort((a, b) => a - b),
);
const labels = names.map((name, i) => `${name} (n=${samples[i].length})`);
const allValues = samples.flat();
const dataMin = Math.min(...allValues);
const dataMax = Math.max(...allValues);
const pad = (dataMax - dataMin) * 0.03;

// K-S statistic: max |F1(x) - F2(x)| over all sample values
let ksStat = 0;
let ksX = dataMin;
allValues.forEach((x) => {
  const diff = Math.abs(ecdfValue(samples[0], x) - ecdfValue(samples[1], x));
  if (diff > ksStat) {
    ksStat = diff;
    ksX = x;
  }
});
const f1AtKs = ecdfValue(samples[0], ksX);
const f2AtKs = ecdfValue(samples[1], ksX);
const bandHalfWidth = (dataMax - dataMin) * BAND_SHARE;

// Asymptotic two-sample K-S p-value (Kolmogorov distribution)
const n1 = samples[0].length;
const n2 = samples[1].length;
const nEff = (n1 * n2) / (n1 + n2);
const lambda = (Math.sqrt(nEff) + 0.12 + 0.11 / Math.sqrt(nEff)) * ksStat;
let pValue = 0;
for (let k = 1; k <= 100; k++) {
  pValue += 2 * (k % 2 === 0 ? -1 : 1) * Math.exp(-2 * k * k * lambda * lambda);
}
pValue = Math.min(1, Math.max(0, pValue));
const pLabel = pValue < 0.001 ? "p < 0.001" : `p = ${pValue.toFixed(3)}`;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "ks-test-comparison · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 27, fontWeight: 500 },
  },
  legend: {
    data: labels,
    top: 56,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 100, right: 70, top: 130, bottom: 90 },
  xAxis: {
    type: "value",
    name: "Credit score",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    scale: true,
    min: (v) => Math.floor(v.min / 25) * 25,
    max: (v) => Math.ceil(v.max / 25) * 25,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: "Cumulative probability",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: 1,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    ...names.map((name, i) => ({
      name: labels[i],
      type: "line",
      step: "end",
      showSymbol: false,
      lineStyle: { width: 3, color: SEMANTIC[name] ?? t.palette[i] },
      itemStyle: { color: SEMANTIC[name] ?? t.palette[i] },
      data: ecdfPoints(samples[i], pad),
    })),
    {
      name: "Max divergence",
      type: "line",
      showSymbol: true,
      symbolSize: 9,
      silent: true,
      legendHoverLink: false,
      lineStyle: { width: 2, type: "dashed", color: t.ink },
      itemStyle: { color: t.ink },
      data: [
        [ksX, f1AtKs],
        [ksX, f2AtKs],
      ],
      markArea: {
        silent: true,
        itemStyle: { color: t.ink, opacity: 0.1 },
        data: [
          [
            { xAxis: ksX - bandHalfWidth, yAxis: Math.min(f1AtKs, f2AtKs) },
            { xAxis: ksX + bandHalfWidth, yAxis: Math.max(f1AtKs, f2AtKs) },
          ],
        ],
      },
      markPoint: {
        symbol: "circle",
        symbolSize: 0,
        label: {
          show: true,
          position: ksX > (dataMin + dataMax) / 2 ? "left" : "right",
          distance: 16,
          color: t.ink,
          fontSize: 18,
          fontWeight: "bold",
          lineHeight: 24,
          padding: [8, 12],
          backgroundColor: t.elevatedBg,
          borderColor: t.ink,
          borderWidth: 1,
          borderRadius: 6,
          formatter: `D = ${ksStat.toFixed(3)}\n${pLabel}`,
        },
        data: [{ coord: [ksX, Math.max(f1AtKs, f2AtKs) + 0.02] }],
      },
    },
  ],
});
