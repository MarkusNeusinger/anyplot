// anyplot.ai
// area-stacked: Stacked Area Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Constants: the annotated downturn band (years on the x axis)
const BAND_START = "2019";
const BAND_END = "2021";

// Columns: set these to your data's column names
const YEAR = "Year"; // role: x
const SECTOR = "Sector"; // role: category
const CONSUMPTION = ["Electricity Consumption (TWh)"]; // role: y

// Data: replace this block with your own records, one object per year and sector
// Electricity consumption by sector for a multi-state utility holding company,
// 2010-2024 (TWh, illustrative). 2020 pulls commercial and industrial demand
// down while residential ticks up and EV charging keeps accelerating.
const sectorValues = {
  Residential: [58, 57, 59, 57, 60, 61, 58, 60, 61, 61, 66, 63, 61, 63, 64],
  Commercial: [51, 52, 53, 53, 54, 55, 56, 57, 58, 59, 48, 54, 58, 60, 62],
  Industrial: [40, 40, 41, 40, 42, 41, 42, 41, 43, 42, 35, 40, 42, 43, 44],
  Transportation: [0.5, 0.6, 0.8, 1.0, 1.3, 1.7, 2.2, 2.9, 3.8, 5.0, 6.2, 8.0, 10.2, 12.5, 15.0],
};
const data = Object.entries(sectorValues).flatMap(([sector, values]) =>
  values.map((v, i) => ({ [YEAR]: String(2010 + i), [SECTOR]: sector, [CONSUMPTION[0]]: v })),
);

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const sectors = [...new Set(data.map((d) => d[SECTOR]))];
const lastSector = sectors[sectors.length - 1];
const valueOf = (year, sector) =>
  data.find((d) => d[YEAR] === year && d[SECTOR] === sector)?.[CONSUMPTION[0]] ?? null;
const totals = years.map((y) => sectors.reduce((a, s) => a + (valueOf(y, s) ?? 0), 0));
const yMax = Math.ceil((Math.max(...totals) * 1.04) / 50) * 50;
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "area-stacked · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 28, fontWeight: 500 },
  },
  tooltip: { trigger: "axis" },
  legend: {
    bottom: 10,
    icon: "roundRect",
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 22,
    itemHeight: 14,
  },
  grid: { left: 90, right: 60, top: 110, bottom: 90 },
  xAxis: {
    type: "category",
    data: years,
    boundaryGap: false,
    name: YEAR,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: yMax,
    name: CONSUMPTION[0],
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: sectors.map((sector, i) => {
    const isLast = sector === lastSector;
    return {
      name: sector,
      type: "line",
      stack: "total",
      smooth: 0.2,
      showSymbol: false,
      // The smallest layer carries the story (EV charging growing ~30x), so a
      // bolder stroke and full opacity pull the eye to it.
      lineStyle: { width: isLast ? 3.5 : 2, color: t.palette[i] },
      itemStyle: { color: t.palette[i] },
      areaStyle: { color: t.palette[i], opacity: isLast ? 1 : 0.82 },
      emphasis: { focus: "series" },
      data: years.map((y) => valueOf(y, sector)),
      // Both annotations live on the top layer, drawn last, so the dashed line
      // and the shaded band stay visible above the other fills.
      ...(isLast && {
        markLine: {
          silent: true,
          symbol: "none",
          lineStyle: { color: t.palette[i], type: "dashed", width: 1.5, opacity: 0.7 },
          label: {
            color: t.ink,
            fontSize: 14,
            fontWeight: 600,
            formatter: "EV adoption accelerates",
            position: "end",
          },
          data: [{ xAxis: "2018" }],
        },
        markArea: {
          silent: true,
          itemStyle: { color: t.grid },
          label: {
            color: t.ink,
            fontSize: 14,
            fontWeight: 600,
            position: "insideTop",
            formatter: "2020 downturn",
          },
          // The band sits above the stack, so no layer's color changes inside it.
          data: [
            [
              { xAxis: BAND_START, yAxis: Math.max(...totals.slice(years.indexOf(BAND_START), years.indexOf(BAND_END) + 1)) },
              { xAxis: BAND_END, yAxis: yMax },
            ],
          ],
        },
      }),
    };
  }),
});
