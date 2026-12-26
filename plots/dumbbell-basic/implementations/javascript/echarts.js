// anyplot.ai
// dumbbell-basic: Basic Dumbbell Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const tokens = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STREET = "Street"; // role: category
const DAY = "Day"; // role: start_value
const NIGHT = "Night"; // role: end_value

// Constants
const UNIT = "dB(A)";

// Data: mean street noise level (dB(A)) by day and night in eleven invented streets
const data = [
  { [STREET]: "Ring Road", [DAY]: 75, [NIGHT]: 65 },
  { [STREET]: "Station Avenue", [DAY]: 72, [NIGHT]: 68 },
  { [STREET]: "Market Street", [DAY]: 68, [NIGHT]: 60 },
  { [STREET]: "Tavern Lane", [DAY]: 57, [NIGHT]: 61 },
  { [STREET]: "Bridge Street", [DAY]: 65, [NIGHT]: 57 },
  { [STREET]: "Harbour Road", [DAY]: 63, [NIGHT]: 54 },
  { [STREET]: "Church Square", [DAY]: 60, [NIGHT]: 51 },
  { [STREET]: "Mill Lane", [DAY]: 56, [NIGHT]: 48 },
  { [STREET]: "Garden Street", [DAY]: 52, [NIGHT]: 43 },
  { [STREET]: "Park Avenue", [DAY]: 49, [NIGHT]: 40 },
  { [STREET]: "Orchard Close", [DAY]: 45, [NIGHT]: 33 },
];

// Plot: sorted by the night level, so the loudest night lands at the top
const rows = data
  .filter((d) => d[DAY] != null && d[NIGHT] != null)
  .sort((a, b) => a[NIGHT] - b[NIGHT]);
const streets = rows.map((d) => d[STREET]);
const allValues = rows.flatMap((d) => [d[DAY], d[NIGHT]]);
const axisMin = Math.floor((Math.min(...allValues) - 5) / 5) * 5;
const axisMax = Math.ceil((Math.max(...allValues) + 5) / 5) * 5;

const titleText = `Street Noise by Day and Night · dumbbell-basic · javascript · echarts · anyplot.ai`;
const titleFontSize = Math.round(22 * Math.min(1, 67 / titleText.length));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: tokens.palette,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    top: 20,
    textStyle: { color: tokens.ink, fontSize: titleFontSize, fontWeight: "500" },
  },
  legend: {
    data: [
      { name: DAY, icon: "circle", itemStyle: { color: tokens.palette[0], opacity: 1 } },
      { name: NIGHT, icon: "circle", itemStyle: { color: tokens.palette[1], opacity: 1 } },
    ],
    selectedMode: false,
    top: 58,
    left: "center",
    itemGap: 32,
    itemWidth: 14,
    itemHeight: 14,
    textStyle: { color: tokens.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: tokens.elevatedBg,
    borderColor: tokens.grid,
    textStyle: { color: tokens.ink, fontSize: 13 },
    formatter: function (p) {
      const row = rows[p.dataIndex];
      return `<b>${row[STREET]}</b><br/>${DAY}: ${row[DAY]} ${UNIT}<br/>${NIGHT}: ${row[NIGHT]} ${UNIT}`;
    },
  },
  grid: { left: 130, right: 90, top: 100, bottom: 70 },
  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    interval: 5,
    name: `Mean noise level, ${UNIT}`,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: tokens.inkSoft, fontSize: 15 },
    axisLabel: { color: tokens.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: tokens.grid } },
  },
  yAxis: {
    type: "category",
    data: streets,
    axisLabel: { color: tokens.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: tokens.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    // Thin, subtle connector spanning exactly the gap between the two dots
    {
      type: "custom",
      name: "_connector",
      renderItem: function (params, api) {
        const s = api.coord([api.value(0), params.dataIndex]);
        const e = api.coord([api.value(1), params.dataIndex]);
        return {
          type: "line",
          shape: { x1: s[0], y1: s[1], x2: e[0], y2: e[1] },
          style: { stroke: tokens.inkSoft, lineWidth: 2, opacity: 0.55 },
        };
      },
      data: rows.map((d) => [d[DAY], d[NIGHT]]),
      encode: { x: [0, 1] },
      z: 1,
      silent: true,
    },
    {
      type: "scatter",
      name: DAY,
      data: rows.map((d) => [d[DAY], d[STREET]]),
      symbolSize: 20,
      itemStyle: { color: tokens.palette[0], opacity: 1 },
      z: 2,
    },
    {
      type: "scatter",
      name: NIGHT,
      // the label sits on the free side of the night dot, away from the connector
      data: rows.map((d) => ({
        value: [d[NIGHT], d[STREET]],
        label: { position: d[NIGHT] >= d[DAY] ? "right" : "left" },
      })),
      symbolSize: 20,
      itemStyle: { color: tokens.palette[1], opacity: 1 },
      label: {
        show: true,
        position: "right",
        distance: 6,
        formatter: function (p) {
          const delta = rows[p.dataIndex][NIGHT] - rows[p.dataIndex][DAY];
          return (delta >= 0 ? "+" : "−") + Math.abs(delta) + " dB";
        },
        color: tokens.inkSoft,
        fontSize: 14,
        opacity: 1,
        // page-colored backing keeps the vertical grid lines from running through the text
        backgroundColor: tokens.pageBg,
        padding: [1, 3],
      },
      z: 2,
    },
  ],
});
