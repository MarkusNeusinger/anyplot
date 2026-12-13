// anyplot.ai
// line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: season
const YEAR = "Year"; // role: cycle
const DEMAND = "Electricity Demand (TWh)"; // role: value

// Fixed-seed generator: the browser has no seeded Math.random()
const makeLcg = (seed) => () => {
  seed = (seed * 1664525 + 1013904223) & 0xffffffff;
  return (seed >>> 0) / 0xffffffff;
};

// Data: monthly electricity demand (TWh) of a regional grid, 2018–2023
const lcg = makeLcg(42);
const data = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"].flatMap((month, m) =>
  [2018, 2019, 2020, 2021, 2022, 2023].map((year, y) => ({
    [MONTH]: month,
    [YEAR]: year,
    [DEMAND]: +(38 + 9 * Math.cos((2 * Math.PI * m) / 12) + 0.8 * y + (lcg() - 0.5) * 2.5).toFixed(1),
  }))
);

// Plot: reads only data and the constants above
const months = [...new Set(data.map((d) => d[MONTH]))];
const groups = months.map((month) =>
  data.filter((d) => d[MONTH] === month && d[DEMAND] != null).sort((a, b) => a[YEAR] - b[YEAR])
);
const SPACING = Math.max(...groups.map((g) => g.length)) + 4; // x-units per group: its points plus a gap

const trendData = [];
const meanData = [];
const centers = {};
groups.forEach((g, m) => {
  const xStart = m * SPACING;
  const xEnd = xStart + g.length - 1;
  const mean = g.reduce((sum, d) => sum + d[DEMAND], 0) / g.length;
  g.forEach((d, i) => trendData.push([xStart + i, d[DEMAND]]));
  trendData.push(null); // break the line between groups
  meanData.push([xStart, mean], [xEnd, mean], null);
  centers[(xStart + xEnd) / 2] = months[m];
});

const titleText = "Monthly Electricity Demand · line-cycle-seasonal · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round((22 * 67) / titleText.length));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: titleText,
    subtext: "Each group runs oldest to newest year · slope shows the trend within that month · bar marks its mean",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
    itemGap: 8,
  },

  legend: {
    data: ["Monthly demand", { name: "Seasonal mean", icon: "path://M0,0 L100,0 L100,30 L0,30 Z" }],
    bottom: 18,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemGap: 30,
    selectedMode: false,
  },

  grid: { left: 90, right: 45, top: 120, bottom: 68 },

  xAxis: {
    type: "value",
    min: -1.5,
    max: (groups.length - 1) * SPACING + Math.max(...groups.map((g) => g.length)) + 0.5,
    axisLabel: {
      customValues: Object.keys(centers).map(Number),
      formatter: (v) => centers[v] ?? "",
      color: t.inkSoft,
      fontSize: 14,
    },
    axisTick: { show: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    name: DEMAND,
    nameLocation: "middle",
    nameGap: 58,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
    scale: true,
  },

  series: [
    {
      name: "Monthly demand",
      type: "line",
      data: trendData,
      connectNulls: false,
      lineStyle: { color: t.palette[0], width: 2.5 },
      itemStyle: { color: t.palette[0] },
      showSymbol: true,
      symbolSize: 7,
      symbol: "circle",
      emphasis: { disabled: true },
    },
    {
      name: "Seasonal mean",
      type: "line",
      data: meanData,
      connectNulls: false,
      lineStyle: { color: t.palette[1], width: 4 },
      itemStyle: { color: t.palette[1] },
      showSymbol: false,
      emphasis: { disabled: true },
    },
  ],
});
