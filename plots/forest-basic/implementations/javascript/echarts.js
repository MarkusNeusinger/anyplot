// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STUDY = "Study"; // role: study
const EFFECT = "Odds ratio"; // role: effect_size
const LOWER = "CI lower"; // role: ci_lower
const UPPER = "CI upper"; // role: ci_upper

// Data: meta-analysis of RCTs, treatment vs control on 30-day readmission.
// One record per study in chronological order; weights and the pooled estimate are computed below.
const data = [
  { [STUDY]: "Chen et al. (2015)", [EFFECT]: 0.72, [LOWER]: 0.55, [UPPER]: 0.94 },
  { [STUDY]: "Alvarez et al. (2016)", [EFFECT]: 0.68, [LOWER]: 0.48, [UPPER]: 0.97 },
  { [STUDY]: "Kowalski et al. (2017)", [EFFECT]: 0.85, [LOWER]: 0.62, [UPPER]: 1.16 },
  { [STUDY]: "Osei et al. (2018)", [EFFECT]: 0.61, [LOWER]: 0.45, [UPPER]: 0.83 },
  { [STUDY]: "Tanaka et al. (2019)", [EFFECT]: 0.79, [LOWER]: 0.58, [UPPER]: 1.08 },
  { [STUDY]: "Nguyen et al. (2020)", [EFFECT]: 0.55, [LOWER]: 0.38, [UPPER]: 0.8 },
  { [STUDY]: "Ferreira et al. (2021)", [EFFECT]: 0.7, [LOWER]: 0.52, [UPPER]: 0.94 },
  { [STUDY]: "Whitfield et al. (2022)", [EFFECT]: 0.64, [LOWER]: 0.49, [UPPER]: 0.84 },
];

// Plot: reads only data and the constants above
// Fixed-effect inverse-variance pooling on the log odds-ratio scale; each study's
// standard error comes from the width of its 95% CI.
const Z95 = 1.96;
const logEffect = data.map((d) => Math.log(d[EFFECT]));
const se = data.map((d) => (Math.log(d[UPPER]) - Math.log(d[LOWER])) / (2 * Z95));
const invVar = se.map((s) => 1 / (s * s));
const totalInvVar = invVar.reduce((a, b) => a + b, 0);
const weights = invVar.map((w) => (100 * w) / totalInvVar);
const pooledLog = logEffect.reduce((acc, v, i) => acc + v * invVar[i], 0) / totalInvVar;
const pooledSe = Math.sqrt(1 / totalInvVar);
const pooled = {
  [STUDY]: "Pooled Estimate",
  [EFFECT]: Math.exp(pooledLog),
  [LOWER]: Math.exp(pooledLog - Z95 * pooledSe),
  [UPPER]: Math.exp(pooledLog + Z95 * pooledSe),
};

// Category axis places index 0 at the bottom; the pooled diamond anchors the
// bottom row, studies stack upward in chronological order (oldest on top).
const rows = [pooled, ...data.slice().reverse()];
const rowWeights = [null, ...weights.slice().reverse()];
const categories = rows.map((d) => d[STUDY]);
const maxWeight = Math.max(...weights);

const seriesData = rows.map((d, index) => [d[EFFECT], index, d[LOWER], d[UPPER], rowWeights[index], d === pooled ? 1 : 0]);

// Axis limits: round tick just outside the data, on a regular 0.1 step
const axisMin = Math.floor(Math.min(...rows.map((d) => d[LOWER])) * 10) / 10;
const axisMax = Math.ceil(Math.max(...rows.map((d) => d[UPPER])) * 10) / 10;

const chart = echarts.init(document.getElementById("container"));

// --- Render: per-row whisker + point-estimate circle, pooled row a diamond
function renderItem(params, api) {
  const yIndex = api.value(1);
  const isPooled = api.value(5) === 1;
  const lowerPt = api.coord([api.value(2), yIndex]);
  const upperPt = api.coord([api.value(3), yIndex]);
  const pointPt = api.coord([api.value(0), yIndex]);
  const color = isPooled ? t.ink : t.palette[0];

  if (isPooled) {
    const halfHeight = 22;
    return {
      type: "polygon",
      shape: {
        points: [
          [pointPt[0], pointPt[1] - halfHeight],
          [upperPt[0], pointPt[1]],
          [pointPt[0], pointPt[1] + halfHeight],
          [lowerPt[0], pointPt[1]],
        ],
      },
      style: { fill: color, stroke: color },
    };
  }

  const radius = 8 + (api.value(4) / maxWeight) * 10;
  const capHalf = 7;
  return {
    type: "group",
    children: [
      {
        type: "line",
        shape: { x1: lowerPt[0], y1: lowerPt[1], x2: upperPt[0], y2: upperPt[1] },
        style: { stroke: color, lineWidth: 2.5 },
      },
      {
        type: "line",
        shape: { x1: lowerPt[0], y1: lowerPt[1] - capHalf, x2: lowerPt[0], y2: lowerPt[1] + capHalf },
        style: { stroke: color, lineWidth: 2.5 },
      },
      {
        type: "line",
        shape: { x1: upperPt[0], y1: upperPt[1] - capHalf, x2: upperPt[0], y2: upperPt[1] + capHalf },
        style: { stroke: color, lineWidth: 2.5 },
      },
      {
        type: "circle",
        shape: { cx: pointPt[0], cy: pointPt[1], r: radius },
        style: { fill: color },
      },
    ],
  };
}

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "forest-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 280, right: 110, top: 90, bottom: 90 },
  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    interval: 0.1,
    name: `${EFFECT} (95% CI) — Treatment vs Control`,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: categories,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      type: "custom",
      encode: { x: 0, y: 1 },
      data: seriesData,
      renderItem: renderItem,
      markLine: {
        symbol: "none",
        silent: true,
        label: { show: false },
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        data: [{ xAxis: 1 }],
      },
      z: 3,
    },
  ],
});
