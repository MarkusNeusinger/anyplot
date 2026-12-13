// anyplot.ai
// lift-curve: Model Lift Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const MODEL = "Model"; // legend name of the series
const STEPS = 20; // number of cumulative cut-offs along the population axis
const DECILE = 10; // every DECILE percent gets a marker

// Columns: set these to your data's column names
const Y_TRUE = "Fraud (actual)"; // role: y_true
const Y_SCORE = "Model score"; // role: y_score

// Data: replace this block with your own records, one object per row
// Tiny fixed-seed LCG so the ranking of predicted scores is reproducible.
const makeLcg = (seed) => () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const rand = makeLcg(42);
// Model score correlates with true fraud label but with realistic noise
// (wide overlap between the two distributions), so the lift curve starts well
// below the theoretical maximum and decays toward 1, like a good but
// imperfect classifier.
const data = Array.from({ length: 2000 }, () => {
  const isFraud = rand() < 0.06 ? 1 : 0;
  const score = isFraud
    ? Math.min(1, 0.35 + rand() * 0.55)
    : Math.max(0, rand() * 0.7);
  return { [Y_TRUE]: isFraud, [Y_SCORE]: score };
});

// Plot: reads only data and the constants above
const ranked = [...data].sort((a, b) => b[Y_SCORE] - a[Y_SCORE]);
const baselineRate = ranked.reduce((sum, d) => sum + d[Y_TRUE], 0) / ranked.length;

// Cumulative lift at each cut-off of the targeted population.
const points = [];
for (let s = 1; s <= STEPS; s++) {
  const cutoff = Math.round((s / STEPS) * ranked.length);
  const captured = ranked.slice(0, cutoff).reduce((sum, d) => sum + d[Y_TRUE], 0);
  const lift = Number((captured / cutoff / baselineRate).toFixed(2));
  points.push([Math.round((s / STEPS) * 100), lift]);
}
const headline = points.find(([pct]) => pct === DECILE);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Fraud Detection Model · lift-curve · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 21, fontWeight: 500 },
  },
  legend: {
    data: [MODEL],
    top: 70,
    textStyle: { color: t.inkSoft, fontSize: 15 },
  },
  grid: { left: 90, right: 70, top: 130, bottom: 90 },
  xAxis: {
    type: "value",
    name: "Population Targeted (%)",
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: 100,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Cumulative Lift",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: MODEL,
      type: "line",
      data: points,
      smooth: false,
      symbol: "circle",
      symbolSize: (val) => (val[0] % DECILE === 0 ? 12 : 0),
      lineStyle: { color: t.palette[0], width: 4 },
      itemStyle: { color: t.palette[0] },
      areaStyle: {
        color: {
          type: "linear",
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: `${t.palette[0]}33` },
            { offset: 1, color: `${t.palette[0]}00` },
          ],
        },
      },
      // Random selection (lift of 1) as a markLine attached to the model series.
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, width: 2, type: "dashed" },
        label: {
          show: true,
          formatter: "Random selection (no lift)",
          position: "insideMiddleTop",
          color: t.inkSoft,
          fontSize: 13,
        },
        data: [{ yAxis: 1 }],
      },
      // Callout annotating the headline lift value at the first decile.
      markPoint: {
        symbol: "pin",
        symbolSize: 56,
        itemStyle: { color: t.palette[0] },
        label: {
          formatter: `${headline[1].toFixed(1)}x`,
          color: t.pageBg,
          fontSize: 13,
          fontWeight: 600,
        },
        data: [{ name: "Top decile lift", coord: headline }],
      },
    },
  ],
});
