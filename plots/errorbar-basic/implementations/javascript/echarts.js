// anyplot.ai
// errorbar-basic: Basic Error Bar Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DOSE = "Nitrogen Dose (kg N/ha)";  // role: x
const CROP = "Crop";  // series name, one error-bar series per crop
const YIELD = "Grain Yield (t/ha)";  // role: y
const ERROR = "Standard Error (t/ha)";  // role: error

// Data: wheat vs barley grain yield response to nitrogen fertilization
// (7 N dose levels, mean and standard error of n=5 field replicates)
const doses = ["0", "50", "100", "150", "200", "250", "300"];
const wheat = [[2.1, 0.4], [3.5, 0.5], [4.8, 0.6], [5.6, 0.7], [5.9, 0.8], [5.8, 0.9], [5.4, 1.0]];
const barley = [[1.8, 0.3], [2.9, 0.4], [3.8, 0.5], [4.2, 0.6], [4.3, 0.7], [4.1, 0.8], [3.8, 0.9]];
const data = [["Wheat", wheat], ["Barley", barley]].flatMap(([crop, rows]) =>
  rows.map(([mean, err], i) => ({ [DOSE]: doses[i], [CROP]: crop, [YIELD]: mean, [ERROR]: err }))
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[DOSE]))];
const crops = [...new Set(data.map((d) => d[CROP]))];

// renderItem draws the stem and both caps of one error bar, one cap width and line weight throughout
// dx shifts the whole bar sideways (px) so the crops sit side by side at each dose
function makeRenderItem(color, dx) {
  return function (params, api) {
    const x = api.value(0);
    const hi = api.coord([x, api.value(1)]);
    const lo = api.coord([x, api.value(2)]);
    const cx = hi[0] + dx;
    const cw = 18, lw = 3;
    return {
      type: "group",
      children: [
        { type: "line", shape: { x1: cx, y1: hi[1], x2: cx, y2: lo[1] }, style: { stroke: color, lineWidth: lw } },
        { type: "line", shape: { x1: cx - cw, y1: hi[1], x2: cx + cw, y2: hi[1] }, style: { stroke: color, lineWidth: lw } },
        { type: "line", shape: { x1: cx - cw, y1: lo[1], x2: cx + cw, y2: lo[1] }, style: { stroke: color, lineWidth: lw } }
      ]
    };
  };
}

// Side-by-side layout: each crop sits SLOT_PX from the middle of the dose, derived from the crop count
const SLOT_PX = 24;
const shiftOf = (k) => (k - (crops.length - 1) / 2) * 2 * SLOT_PX;

const rowsOf = (crop) => categories.map((c, i) => {
  const d = data.find((r) => r[DOSE] === c && r[CROP] === crop);
  return d ? [i, d[YIELD], d[ERROR]] : null;
}).filter((r) => r !== null);

const series = crops.flatMap((crop, k) => {
  const color = t.palette[k % t.palette.length];
  const rows = rowsOf(crop);
  const dx = shiftOf(k);
  return [
    {
      name: crop,
      type: "custom",
      silent: true,
      itemStyle: { color },
      dimensions: ["xIdx", "yHigh", "yLow"],
      encode: { x: 0, y: [1, 2] },
      renderItem: makeRenderItem(color, dx),
      data: rows.map(([i, m, e]) => [i, m + e, m - e]),
      z: 3
    },
    {
      name: crop,
      type: "scatter",
      data: rows.map(([i, m, e]) => ({ value: [i, m], err: e })),
      tooltip: {
        trigger: "item",
        formatter: (p) =>
          `${crop}, ${categories[p.value[0]]} kg N/ha<br/>${p.value[1].toFixed(1)} ± ${p.data.err.toFixed(1)} t/ha`
      },
      symbolSize: 18,
      symbolOffset: [dx, 0],
      itemStyle: { color, opacity: 1, borderColor: t.pageBg, borderWidth: 2 },
      z: 4
    }
  ];
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  tooltip: { trigger: "item" },
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "errorbar-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 }
  },
  legend: {
    data: crops.map((name) => ({ name, icon: "circle" })),
    top: 52,
    textStyle: { color: t.ink, fontSize: 14 }
  },
  grid: { left: 120, right: 80, top: 100, bottom: 90 },
  xAxis: {
    type: "category",
    data: categories,
    name: DOSE,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false }
  },
  yAxis: {
    type: "value",
    name: YIELD,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    scale: true,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } }
  },
  series
});
