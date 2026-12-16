// anyplot.ai
// pictogram-basic: Pictogram Chart (Isotype Visualization)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COUNTRY = "Country";  // role: category
const PRODUCTION = "Production (millions of 60 kg bags)";  // role: value

// Data: coffee production by country, 2022, sorted descending
const data = [
  { [COUNTRY]: "Brazil", [PRODUCTION]: 63 },
  { [COUNTRY]: "Vietnam", [PRODUCTION]: 29 },
  { [COUNTRY]: "Colombia", [PRODUCTION]: 14 },
  { [COUNTRY]: "Indonesia", [PRODUCTION]: 12 },
  { [COUNTRY]: "Ethiopia", [PRODUCTION]: 10 },
  { [COUNTRY]: "Honduras", [PRODUCTION]: 8 },
];

// Plot
// One icon = a round unit (1, 2 or 5 times a power of ten) that puts the longest row near 12 icons
const rawUnit = Math.max(...data.map((d) => d[PRODUCTION])) / 12;
const decade = 10 ** Math.floor(Math.log10(rawUnit));
const ICON_UNIT = decade * [1, 2, 5, 10].reduce((a, b) => (Math.abs(b - rawUnit / decade) < Math.abs(a - rawUnit / decade) ? b : a));
const iconCounts = data.map((d) => d[PRODUCTION] / ICON_UNIT);
const maxIcons = Math.ceil(Math.max(...iconCounts) * 1.1);  // axis ceiling above the longest row

// Scale title font for longer string
const titleText = "Coffee Production · pictogram-basic · javascript · echarts · anyplot.ai";
const titleSize = Math.max(14, Math.round(22 * 67 / titleText.length));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: titleText,
    subtext: `{dot|●}  Each icon = ${ICON_UNIT} million 60 kg bags`,
    left: "center",
    top: 20,
    textStyle: {
      color: t.ink,
      fontSize: titleSize,
      fontWeight: "bold",
    },
    subtextStyle: {
      color: t.inkSoft,
      fontSize: 16,
      rich: { dot: { color: t.palette[0], fontSize: 22 } },
    },
    itemGap: 8,
  },

  grid: {
    left: 130,
    right: 160,
    top: 130,
    bottom: 90,
  },

  xAxis: {
    type: "value",
    max: maxIcons,
    interval: 2,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: v => v > 0 ? (v * ICON_UNIT) + "M" : "0",
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
    name: PRODUCTION,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
  },

  yAxis: {
    type: "category",
    data: data.map((d) => d[COUNTRY]),
    inverse: true,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 16,
      margin: 12,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  series: [
    {
      type: "pictorialBar",
      symbol: "circle",
      symbolSize: [80, 80],
      symbolMargin: "10%",
      symbolRepeat: "fixed",
      symbolClip: true,
      symbolBoundingData: maxIcons,
      emphasis: { disabled: true },
      itemStyle: { color: t.palette[0] },
      data: iconCounts,
    },
    {
      // invisible bar ending at each row's value, so its label sits at the row's end
      type: "bar",
      silent: true,
      barWidth: 1,
      itemStyle: { color: "transparent" },
      label: {
        show: true,
        position: "right",
        color: t.inkSoft,
        fontSize: 14,
        formatter: params => data[params.dataIndex][PRODUCTION] + "M bags",
      },
      data: iconCounts,
    },
  ],
});
