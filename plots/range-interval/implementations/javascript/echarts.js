// anyplot.ai
// range-interval: Range Interval Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: category
const LOW = "Low (°C)"; // role: min_value
const HIGH = "High (°C)"; // role: max_value

// Data: Berlin monthly temperature range, one object per row
const data = [
  { [MONTH]: "Jan", [LOW]: -3, [HIGH]: 3 },
  { [MONTH]: "Feb", [LOW]: -2, [HIGH]: 5 },
  { [MONTH]: "Mar", [LOW]: 1, [HIGH]: 10 },
  { [MONTH]: "Apr", [LOW]: 4, [HIGH]: 15 },
  { [MONTH]: "May", [LOW]: 9, [HIGH]: 20 },
  { [MONTH]: "Jun", [LOW]: 12, [HIGH]: 23 },
  { [MONTH]: "Jul", [LOW]: 14, [HIGH]: 25 },
  { [MONTH]: "Aug", [LOW]: 13, [HIGH]: 24 },
  { [MONTH]: "Sep", [LOW]: 10, [HIGH]: 20 },
  { [MONTH]: "Oct", [LOW]: 6, [HIGH]: 14 },
  { [MONTH]: "Nov", [LOW]: 2, [HIGH]: 7 },
  { [MONTH]: "Dec", [LOW]: -1, [HIGH]: 4 },
];

// Plot: reads only data and the constants above
const months = data.map((d) => d[MONTH]);

// The single highest upper bound gets a callout (the data has exactly one).
const peakHigh = Math.max(...data.map((d) => d[HIGH]));
const peakIndex = data.findIndex((d) => d[HIGH] === peakHigh);

const chart = echarts.init(document.getElementById("container"));

// Range bars are drawn with a custom renderItem from the low to the high
// coordinate: a stacked bar with an invisible base breaks once a low value is
// negative, because ECharts stacks positive and negative values separately.
function renderRangeBar(params, api) {
  const categoryIndex = api.value(0);
  const low = api.coord([categoryIndex, api.value(1)]);
  const high = api.coord([categoryIndex, api.value(2)]);
  const halfWidth = api.size([1, 0])[0] * 0.225;
  const shape = echarts.graphic.clipRectByRect(
    { x: low[0] - halfWidth, y: high[1], width: halfWidth * 2, height: low[1] - high[1] },
    { x: params.coordSys.x, y: params.coordSys.y, width: params.coordSys.width, height: params.coordSys.height }
  );
  if (!shape) return;
  const rect = { type: "rect", shape, style: api.style() };
  if (params.dataIndex !== peakIndex) return rect;
  const label = {
    type: "text",
    style: {
      text: `Warmest high (${peakHigh}°C)`,
      x: low[0],
      y: high[1] - 18,
      fill: t.inkSoft,
      fontSize: 16,
      align: "center",
      verticalAlign: "bottom",
    },
    z2: 10,
  };
  return { type: "group", children: [rect, label] };
}

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Berlin Monthly Temperature Range · range-interval · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 100, right: 60, top: 110, bottom: 70 },
  xAxis: {
    type: "category",
    data: months,
    axisLabel: { color: t.inkSoft, fontSize: 16 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Temperature (°C)",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 16, formatter: "{value}°" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Temperature range",
      type: "custom",
      renderItem: renderRangeBar,
      data: data.map((d, i) => [i, d[LOW], d[HIGH]]),
      itemStyle: { color: t.palette[0], borderRadius: 3 },
      z: 2,
    },
    {
      name: "Low / high",
      type: "scatter",
      data: data.flatMap((d, i) => [
        [i, d[LOW]],
        [i, d[HIGH]],
      ]),
      symbolSize: 11,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 1.5 },
      z: 3,
    },
  ],
});
