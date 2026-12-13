// anyplot.ai
// pictogram-basic: Pictogram Chart (Isotype Visualization)
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COUNTRY = "Country";  // role: category
const PRODUCTION = "Production (millions of 60 kg bags)";  // role: value

// Constants
const ICON_UNIT = 5;  // 1 icon = 5 million bags

// Data: coffee production by country, 2022
const data = [
  { [COUNTRY]: "Brazil", [PRODUCTION]: 63 },
  { [COUNTRY]: "Vietnam", [PRODUCTION]: 29 },
  { [COUNTRY]: "Colombia", [PRODUCTION]: 14 },
  { [COUNTRY]: "Indonesia", [PRODUCTION]: 12 },
  { [COUNTRY]: "Ethiopia", [PRODUCTION]: 10 },
  { [COUNTRY]: "Honduras", [PRODUCTION]: 8 },
];

// Plot: reads only data and the constants above
const iconCounts = data.map((d) => d[PRODUCTION] / ICON_UNIT);
const maxIcons = Math.ceil(Math.max(...iconCounts)) + 1;  // axis ceiling above the longest row
const rowHeight = (window.ANYPLOT_SIZE.height - 220) / data.length;
const iconSize = Math.min(80, Math.round(rowHeight * 0.7));

// Scale title font for the long mandated string
const titleText = "Coffee Production · pictogram-basic · javascript · echarts · anyplot.ai";
const titleSize = Math.max(14, Math.round(22 * 67 / titleText.length));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: titleText,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleSize, fontWeight: "bold" },
  },

  // Unit legend: the same circle the rows use, then what it stands for
  graphic: [
    {
      type: "group",
      left: "center",
      top: 68,
      children: [
        { type: "circle", shape: { cx: 12, cy: 12, r: 12 }, style: { fill: t.palette[0] } },
        {
          type: "text",
          left: 34,
          top: 1,
          style: { text: "= " + ICON_UNIT + " million 60 kg bags", fill: t.inkSoft, font: "18px sans-serif" },
        },
      ],
    },
  ],

  grid: { left: 130, right: 160, top: 130, bottom: 90 },

  xAxis: {
    type: "value",
    max: maxIcons,
    interval: 2,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 18,
      formatter: (v) => (v > 0 ? v * ICON_UNIT + "M" : "0"),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
    name: PRODUCTION,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.inkSoft, fontSize: 18 },
  },

  yAxis: {
    type: "category",
    data: data.map((d) => d[COUNTRY]),
    inverse: true,
    axisLabel: { color: t.inkSoft, fontSize: 18, margin: 12 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  series: [
    {
      type: "custom",
      // One row = whole circles, then one circle clipped to the fraction left over
      renderItem: (params, api) => {
        const count = api.value(0);
        const [x0, y] = api.coord([0, api.value(1)]);
        const pitch = api.size([1, 0])[0];
        const r = Math.min(iconSize / 2, pitch * 0.45);
        const children = [];
        for (let k = 0; k < Math.ceil(count); k++) {
          const cx = x0 + pitch * (k + 0.5);
          const frac = Math.min(1, count - k);
          children.push({
            type: "circle",
            shape: { cx, cy: y, r },
            style: { fill: t.palette[0] },
            clipPath: frac < 1 ? { type: "rect", shape: { x: cx - r, y: y - r, width: 2 * r * frac, height: 2 * r } } : null,
          });
        }
        children.push({
          type: "text",
          style: {
            x: x0 + pitch * count + 10,
            y,
            text: data[params.dataIndex][PRODUCTION] + "M bags",
            fill: t.inkSoft,
            font: "16px sans-serif",
            textVerticalAlign: "middle",
          },
        });
        return { type: "group", children };
      },
      data: iconCounts.map((c, i) => [c, i]),
    },
  ],
});
