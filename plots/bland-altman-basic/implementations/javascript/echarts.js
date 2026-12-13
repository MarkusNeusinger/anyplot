// anyplot.ai
// bland-altman-basic: Bland-Altman Agreement Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-11

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEVICE = "Device (mmHg)"; // role: method1
const REFERENCE = "Reference (mmHg)"; // role: method2

// mulberry32 PRNG — the browser has no seeded Math.random()
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// Data: replace this block with your own records, one object per row.
// Systolic blood pressure: reference mercury sphygmomanometer vs a new
// automated device, paired readings from the same subjects.
const rand = mulberry32(42);
const gaussian = () => {
  const u1 = rand() || 1e-9;
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const data = Array.from({ length: 100 }, () => {
  const reference = 90 + rand() * 90;
  const device = reference - 2.5 + gaussian() * 3.5;
  return { [DEVICE]: device, [REFERENCE]: reference };
});

// Plot: reads only data and the constants above
const points = data.map((d) => [
  (d[DEVICE] + d[REFERENCE]) / 2,
  d[DEVICE] - d[REFERENCE],
]);
const means = points.map((p) => p[0]);
const diffs = points.map((p) => p[1]);
const bias = diffs.reduce((a, b) => a + b, 0) / diffs.length;
const sd = Math.sqrt(
  diffs.reduce((a, b) => a + (b - bias) ** 2, 0) / (diffs.length - 1),
);
const upperLoA = bias + 1.96 * sd;
const lowerLoA = bias - 1.96 * sd;

// Axis limits from the data, padded so points never touch the frame.
const xPad = (Math.max(...means) - Math.min(...means)) * 0.065;
const yPad = (Math.max(...diffs) - Math.min(...diffs)) * 0.08;

const chart = echarts.init(document.getElementById("container"));

const axisBase = {
  type: "value",
  nameLocation: "middle",
  nameTextStyle: { color: t.ink, fontSize: 16 },
  axisLabel: {
    color: t.inkSoft,
    fontSize: 14,
    showMinLabel: false,
    showMaxLabel: false,
  },
  axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
  // Keep the grid at interior ticks only, so the frame stays an L-shape.
  splitLine: {
    showMinLine: false,
    showMaxLine: false,
    lineStyle: { color: t.grid },
  },
};

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "bland-altman-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 110, right: 150, top: 100, bottom: 90 },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) =>
      `Mean: ${params.value[0].toFixed(1)} mmHg<br/>Difference: ${params.value[1].toFixed(1)} mmHg`,
  },
  xAxis: {
    ...axisBase,
    min: Math.min(...means) - xPad,
    max: Math.max(...means) + xPad,
    name: "Mean of Two Methods (mmHg)",
    nameGap: 45,
  },
  yAxis: {
    ...axisBase,
    min: Math.min(...diffs) - yPad,
    max: Math.max(...diffs) + yPad,
    name: "Difference: Device − Reference (mmHg)",
    nameGap: 70,
  },
  series: [
    {
      type: "scatter",
      data: points,
      symbolSize: 14,
      itemStyle: { color: t.palette[0], opacity: 0.6 },
      markLine: {
        symbol: "none",
        silent: true,
        animation: false,
        lineStyle: { width: 2 },
        label: { fontSize: 14, position: "end" },
        data: [
          {
            yAxis: bias,
            lineStyle: { color: t.ink, type: "solid" },
            label: { color: t.ink, formatter: `Bias ${bias.toFixed(1)}` },
          },
          {
            yAxis: upperLoA,
            lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
            label: {
              color: t.inkSoft,
              fontSize: 13,
              formatter: `+1.96 SD  ${upperLoA.toFixed(1)}`,
            },
          },
          {
            yAxis: lowerLoA,
            lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
            label: {
              color: t.inkSoft,
              fontSize: 13,
              formatter: `−1.96 SD  ${lowerLoA.toFixed(1)}`,
            },
          },
        ],
      },
    },
  ],
});
