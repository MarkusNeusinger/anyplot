// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STUDY = "Study"; // role: study
const EFFECT = "Yield difference (t/ha)"; // role: effect_size
const LOWER = "CI lower"; // role: ci_lower
const UPPER = "CI upper"; // role: ci_upper
const AXIS_TITLE = "Difference in maize yield, reduced minus conventional tillage (t/ha, 95% CI)"; // plain label, not a data column
const POOLED_LABEL = "Pooled (random effects)"; // plain label, not a data column
const UNIT = "t/ha"; // plain label, not a data column

// Data: invented field studies of reduced vs conventional tillage on maize yield.
// One record per study in chronological order; weights and the pooled estimate are computed below.
const data = [
  { [STUDY]: "Moyo 1996", [EFFECT]: -0.62, [LOWER]: -1.29, [UPPER]: 0.05 },
  { [STUDY]: "Banda 1998", [EFFECT]: -0.95, [LOWER]: -1.3, [UPPER]: -0.6 },
  { [STUDY]: "Okafor 1999", [EFFECT]: 0.1, [LOWER]: -0.3, [UPPER]: 0.5 },
  { [STUDY]: "Hansen 2001", [EFFECT]: -0.3, [LOWER]: -0.52, [UPPER]: -0.08 },
  { [STUDY]: "Silva 2003", [EFFECT]: -0.74, [LOWER]: -1.2, [UPPER]: -0.28 },
  { [STUDY]: "Chirwa 2004", [EFFECT]: 0.2, [LOWER]: -0.1, [UPPER]: 0.5 },
  { [STUDY]: "Dlamini 2006", [EFFECT]: -0.45, [LOWER]: -0.65, [UPPER]: -0.25 },
  { [STUDY]: "Kimani 2008", [EFFECT]: -1.0, [LOWER]: -1.45, [UPPER]: -0.55 },
  { [STUDY]: "Rossi 2010", [EFFECT]: -0.1, [LOWER]: -0.38, [UPPER]: 0.18 },
  { [STUDY]: "Nkosi 2012", [EFFECT]: -0.55, [LOWER]: -0.95, [UPPER]: -0.15 },
  { [STUDY]: "Mutasa 2014", [EFFECT]: 0.05, [LOWER]: -0.3, [UPPER]: 0.4 },
  { [STUDY]: "Pretorius 2016", [EFFECT]: -0.38, [LOWER]: -0.56, [UPPER]: -0.2 },
];

// Plot: reads only data and the constants above
// DerSimonian-Laird random-effects pooling on the difference scale; each study's
// standard error comes from the width of its 95% CI.
const Z95 = 1.96;
const effects = data.map((d) => d[EFFECT]);
const se = data.map((d) => (d[UPPER] - d[LOWER]) / (2 * Z95));
const fixedW = se.map((s) => 1 / (s * s));
const fixedSum = fixedW.reduce((a, b) => a + b, 0);
const fixedMean = effects.reduce((acc, v, i) => acc + v * fixedW[i], 0) / fixedSum;
const q = effects.reduce((acc, v, i) => acc + fixedW[i] * (v - fixedMean) ** 2, 0);
const c = fixedSum - fixedW.reduce((acc, w) => acc + w * w, 0) / fixedSum;
const tau2 = data.length > 1 ? Math.max(0, (q - (data.length - 1)) / c) : 0;
const randW = se.map((s) => 1 / (s * s + tau2));
const randSum = randW.reduce((a, b) => a + b, 0);
const weights = randW.map((w) => (100 * w) / randSum);
const pooledEffect = effects.reduce((acc, v, i) => acc + v * randW[i], 0) / randSum;
const pooledSe = Math.sqrt(1 / randSum);
const pooled = {
  [STUDY]: POOLED_LABEL,
  [EFFECT]: pooledEffect,
  [LOWER]: pooledEffect - Z95 * pooledSe,
  [UPPER]: pooledEffect + Z95 * pooledSe,
};

// Category axis places index 0 at the bottom; the pooled diamond anchors the
// bottom row, studies stack upward in chronological order (oldest on top).
const rows = [pooled, ...data.slice().reverse()];
const rowWeights = [null, ...weights.slice().reverse()];
const categories = rows.map((d) => d[STUDY]);
const maxWeight = Math.max(...weights);

const seriesData = rows.map((d, index) => [d[EFFECT], index, d[LOWER], d[UPPER], rowWeights[index], d === pooled ? 1 : 0]);

// Axis limits: tick multiples of 0.5 just outside the data, always including the null at 0
const TICK = 0.5;
const axisMin = Math.min(0, Math.floor(Math.min(...rows.map((d) => d[LOWER])) / TICK) * TICK);
const axisMax = Math.max(0, Math.ceil(Math.max(...rows.map((d) => d[UPPER])) / TICK) * TICK);

// Signed number with a true minus sign
const fmt = (v) => (v < -0.005 ? "−" : "") + Math.abs(v).toFixed(2);

const chart = echarts.init(document.getElementById("container"));

// --- Render: per-row whisker + point-estimate circle, pooled row a diamond
function renderItem(params, api) {
  const yIndex = api.value(1);
  const isPooled = api.value(5) === 1;
  const lowerPt = api.coord([api.value(2), yIndex]);
  const upperPt = api.coord([api.value(3), yIndex]);
  const pointPt = api.coord([api.value(0), yIndex]);
  const color = isPooled ? t.ink : t.palette[0];
  const rowHeight = Math.abs(api.size([0, 1])[1]);
  // Transparent strip over the whole row, so hovering anywhere on it shows the tooltip
  const hit = {
    type: "rect",
    shape: { x: lowerPt[0] - 12, y: pointPt[1] - rowHeight / 2, width: upperPt[0] - lowerPt[0] + 24, height: rowHeight },
    style: { fill: "rgba(0,0,0,0.001)" },
  };

  if (isPooled) {
    const halfHeight = 22;
    return {
      type: "group",
      children: [
        hit,
        {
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
        },
      ],
    };
  }

  const radius = 8 + (api.value(4) / maxWeight) * 10;
  const capHalf = 7;
  return {
    type: "group",
    children: [
      hit,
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
    text: "Reduced Tillage and Maize Yield · forest-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    confine: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (p) =>
      `<b>${categories[p.value[1]]}</b><br/>${fmt(p.value[0])} ${UNIT} (${fmt(p.value[2])} to ${fmt(p.value[3])})`,
  },
  grid: { left: 280, right: 110, top: 90, bottom: 100 },
  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    interval: TICK,
    name: AXIS_TITLE,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => (v < 0 ? "−" : "") + Math.abs(v).toFixed(1) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: categories,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    // The study axis stays at the left edge instead of crossing the value axis at 0
    axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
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
        data: [{ xAxis: 0 }],
      },
      z: 3,
    },
  ],
});
