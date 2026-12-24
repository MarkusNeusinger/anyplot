// anyplot.ai
// bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const GAP_PX = 34; // visible space between the two parts of the value axis; it stands for no units
const SLASH_RISE = 7; // vertical rise of each break slash in CSS px, kept well below GAP_PX

// Columns: set these to your data's column names
const TURBINE = "Wind turbine"; // role: category
const DOWNTIME = "Unplanned downtime (hours)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [TURBINE]: "T-01 North Ridge", [DOWNTIME]: 14 },
  { [TURBINE]: "T-02 North Ridge", [DOWNTIME]: 22 },
  { [TURBINE]: "T-03 Mill Lane", [DOWNTIME]: 8 },
  { [TURBINE]: "T-04 Mill Lane", [DOWNTIME]: 31 },
  { [TURBINE]: "T-05 Saddle Hill", [DOWNTIME]: 0 },
  { [TURBINE]: "T-06 Saddle Hill", [DOWNTIME]: 412 },
  { [TURBINE]: "T-07 Brook Field", [DOWNTIME]: 19 },
  { [TURBINE]: "T-08 Brook Field", [DOWNTIME]: 26 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[TURBINE]);
const values = data.map((d) => d[DOWNTIME]);

// The skipped range sits in the widest gap between the sorted values
const sorted = values.filter((v) => v != null).sort((a, b) => a - b);
let gapAt = 0;
for (let i = 1; i < sorted.length; i++) {
  if (sorted[i] - sorted[i - 1] > sorted[gapAt + 1] - sorted[gapAt]) gapAt = i - 1;
}
const lowMax = sorted[gapAt];
const highMin = sorted[gapAt + 1];
const highMax = sorted[sorted.length - 1];

// One 1-2-5 tick step for both parts, from the lower part's range
const rawStep = Math.max(lowMax, 1) / 4;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= rawStep);

// Whole-tick limits clearly inside the gap, and room above the largest value for its label
const lowerLimit = Math.ceil((lowMax + 0.3 * step) / step) * step;
const upperLimit = Math.floor((highMin - 0.3 * step) / step) * step;
const upperTop = Math.ceil((highMax + 0.5 * step) / step) * step;

// Equal length per unit on both parts: split the plot height by their unit spans
const plotTop = 120;
const plotBottom = 96;
const plotHeight = window.ANYPLOT_SIZE.height - plotTop - plotBottom - GAP_PX;
const pxPerUnit = plotHeight / (lowerLimit + upperTop - upperLimit);
const upperHeight = (upperTop - upperLimit) * pxPerUnit;
const lowerHeight = lowerLimit * pxPerUnit;

const cutIndex = values.map((v, i) => (v != null && v > lowerLimit ? i : null)).filter((i) => i != null);
const valueLabel = {
  show: true,
  position: "top",
  distance: 8,
  color: t.ink,
  fontSize: 16,
  fontWeight: "bold",
};

// Two parallel slashes over the cut: across a bar's full width, or across the axis line
const slashItem = (params, api, edgeY) => {
  const seg = (x0, x1) => ({
    type: "line",
    shape: { x1: x0, y1: edgeY + SLASH_RISE, x2: x1, y2: edgeY - SLASH_RISE },
    style: { stroke: t.inkSoft, lineWidth: 2.5 },
  });
  const index = api.value(0);
  if (index < 0) {
    const x = params.coordSys.x;
    return seg(x - 9, x + 9);
  }
  const center = api.coord([index, 0])[0];
  const half = (api.size([1, 0])[0] * 0.6) / 2 + 5;
  return seg(center - half, center + half);
};
const breakData = [-1, ...cutIndex].map((i) => [i]);

const axisCommon = {
  type: "value",
  interval: step,
  axisLine: { show: true, lineStyle: { color: t.inkSoft, width: 1.5 } },
  axisTick: { show: false },
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  splitLine: { lineStyle: { color: t.grid } },
};

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Turbine Downtime, Q3 · bar-broken-axis · javascript · echarts · anyplot.ai",
    subtext: `Axis skips ${lowerLimit} to ${upperLimit} hours`,
    left: "center",
    top: 18,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 20, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 16, fontStyle: "italic" },
  },
  grid: [
    { left: 90, right: 50, top: plotTop, height: upperHeight },
    { left: 90, right: 50, top: plotTop + upperHeight + GAP_PX, height: lowerHeight },
  ],
  xAxis: [
    { type: "category", gridIndex: 0, data: categories, show: false },
    {
      type: "category",
      gridIndex: 1,
      data: categories,
      name: TURBINE,
      nameLocation: "middle",
      nameGap: 48,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLine: { lineStyle: { color: t.inkSoft, width: 1.5 } },
      axisTick: { show: false },
      axisLabel: { color: t.inkSoft, fontSize: 14, interval: 0, width: 110, overflow: "break", lineHeight: 18 },
    },
  ],
  yAxis: [
    {
      ...axisCommon,
      gridIndex: 0,
      min: upperLimit,
      max: upperTop,
      name: DOWNTIME,
      nameLocation: "end",
      nameGap: 22,
      nameTextStyle: { color: t.ink, fontSize: 16, align: "left" },
    },
    { ...axisCommon, gridIndex: 1, min: 0, max: lowerLimit },
  ],
  series: [
    {
      type: "bar",
      name: DOWNTIME,
      xAxisIndex: 1,
      yAxisIndex: 1,
      barWidth: "60%",
      data: values.map((v) => (v == null ? null : Math.min(v, lowerLimit))),
      itemStyle: { color: t.palette[0] },
      label: { ...valueLabel, formatter: (p) => (cutIndex.includes(p.dataIndex) ? "" : String(values[p.dataIndex])) },
    },
    {
      type: "bar",
      name: DOWNTIME,
      xAxisIndex: 0,
      yAxisIndex: 0,
      barWidth: "60%",
      data: values.map((v, i) => (cutIndex.includes(i) ? v : null)),
      itemStyle: { color: t.palette[0] },
      label: valueLabel,
    },
    {
      type: "custom",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: breakData,
      clip: false,
      z: 5,
      renderItem: (params, api) => slashItem(params, api, params.coordSys.y),
    },
    {
      type: "custom",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: breakData,
      clip: false,
      z: 5,
      renderItem: (params, api) => slashItem(params, api, params.coordSys.y + params.coordSys.height),
    },
  ],
});
