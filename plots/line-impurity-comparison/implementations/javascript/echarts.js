// anyplot.ai
// line-impurity-comparison: Gini Impurity vs Entropy Comparison
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PROB = "Probability p"; // role: p

// Data: replace this block with your own records, one object per row
// 101 probabilities across the full range, both endpoints included.
const data = Array.from({ length: 101 }, (_, i) => ({ [PROB]: i / 100 }));

// Plot: reads only data and the constants above
// Series names carry the formulas; the p*log2(p) term is 0 at p=0 and p=1
// (the standard 0*log(0) := 0 convention), so both ends render cleanly.
const GINI = "Gini = 2p(1−p)";
const ENTROPY = "Entropy = −p·log₂p − (1−p)·log₂(1−p)";
const term = (x) => (x === 0 ? 0 : -x * Math.log2(x));
const curves = {
  [GINI]: (p) => 2 * p * (1 - p),
  [ENTROPY]: (p) => term(p) + term(1 - p),
};
const metrics = [GINI, ENTROPY];
const pValues = data.map((d) => d[PROB]);
const maxImpurity = Math.max(...pValues.flatMap((p) => metrics.map((m) => curves[m](p))));
const yMax = maxImpurity * 1.25;
const peakP = pValues.reduce((best, p) => (curves[ENTROPY](p) > curves[ENTROPY](best) ? p : best));
const peakEntropy = curves[ENTROPY](peakP);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-impurity-comparison · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    top: 70,
    textStyle: { color: t.ink, fontSize: 16 },
    data: metrics,
  },
  grid: { left: 90, right: 60, top: 150, bottom: 90 },
  xAxis: {
    type: "value",
    name: PROB,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.min(...pValues),
    max: Math.max(...pValues),
    interval: 0.1,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Impurity",
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: yMax,
    interval: yMax / 5,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: metrics.map((metric, k) => ({
    name: metric,
    type: "line",
    data: pValues.map((p) => [p, curves[metric](p)]),
    showSymbol: false,
    lineStyle: { width: 4, color: t.palette[k] },
    ...(k === 0 && {
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: t.palette[0] + "33" },
          { offset: 1, color: t.palette[0] + "00" },
        ]),
      },
      // The dashed guide stops at the entropy peak, so it never crosses the label above it
      markLine: {
        symbol: "none",
        silent: true,
        animation: false,
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: { show: false },
        data: [[{ coord: [peakP, 0] }, { coord: [peakP, peakEntropy] }]],
      },
    }),
    markPoint: {
      symbol: "circle",
      symbolSize: 14,
      animation: false,
      itemStyle: { color: t.palette[k], borderColor: t.pageBg, borderWidth: 2 },
      label:
        k === 1
          ? {
              show: true,
              formatter: `p = ${peakP} — max impurity`,
              position: "top",
              align: "center",
              offset: [0, -8],
              color: t.ink,
              fontSize: 16,
              fontWeight: "bold",
            }
          : { show: false },
      data: [{ coord: [peakP, curves[metric](peakP)] }],
    },
  })),
});
