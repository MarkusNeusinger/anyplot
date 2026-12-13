// anyplot.ai
// area-stacked: Stacked Area Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-17

const t = window.ANYPLOT_TOKENS;

// Constants
const MARK_SHARE = 0.02; // the guide line marks the year the smallest sector first passes this share of the total

// Columns: set these to your data's column names
const YEAR = "Year"; // role: x
const CONSUMPTION = ["Electricity Consumption (TWh)"]; // role: y
const SECTOR = "Sector"; // role: category

// Data: replace this block with your own records, one object per row
// Electricity consumption by sector for a large multi-state utility holding
// company's service territory, 2010-2024 (TWh, illustrative). 2020 pulls
// commercial and industrial demand down while residential ticks up
// (work-from-home) and the EV-charging transportation load keeps growing.
const sectorValues = {
  Residential: [58, 57, 59, 57, 60, 61, 58, 60, 61, 61, 66, 63, 61, 63, 64],
  Commercial: [51, 52, 53, 53, 54, 55, 56, 57, 58, 59, 48, 54, 58, 60, 62],
  Industrial: [40, 40, 41, 40, 42, 41, 42, 41, 43, 42, 35, 40, 42, 43, 44],
  Transportation: [0.5, 0.6, 0.8, 1.0, 1.3, 1.7, 2.2, 2.9, 3.8, 5.0, 6.2, 8.0, 10.2, 12.5, 15.0],
};
const data = Object.entries(sectorValues).flatMap(([sector, values]) =>
  values.map((value, i) => ({ [YEAR]: 2010 + i, [SECTOR]: sector, [CONSUMPTION]: value })),
);

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => String(d[YEAR])))];
const sectors = [...new Set(data.map((d) => d[SECTOR]))];
const valueAt = (sector, year) => data.find((d) => d[SECTOR] === sector && String(d[YEAR]) === year)?.[CONSUMPTION] ?? null;
const totals = years.map((y) => sectors.reduce((sum, s) => sum + (valueAt(s, y) ?? 0), 0));
const lastSector = sectors[sectors.length - 1];
const lastShare = years.map((y, k) => (valueAt(lastSector, y) ?? 0) / totals[k]);
const markIndex = lastShare.findIndex((share) => share >= MARK_SHARE);
const drops = totals.map((total, k) => (k === 0 ? 0 : totals[k - 1] - total));
const dropIndex = drops.indexOf(Math.max(...drops));
const dropYear = years[dropIndex];
const hasDrop = drops[dropIndex] > 0;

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
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemWidth: 24,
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
      showSymbol: false,
      // The smallest sector carries the growth story of this dataset, so a
      // bolder stroke and a full-opacity fill keep it crisp against the band
      // beneath it; the other bands stay semi-transparent.
      lineStyle: { width: isLast ? 3.5 : 2, color: t.palette[i] },
      itemStyle: { color: t.palette[i] },
      areaStyle: { color: t.palette[i], opacity: isLast ? 1 : 0.82 },
      emphasis: { focus: "series" },
      data: years.map((y) => valueAt(sector, y)),
      // Both annotations live on the last series since it is drawn on top of
      // the other bands, so the dashed line and the shaded band stay visible.
      ...(isLast && {
        markLine: markIndex < 0 ? undefined : {
          silent: true,
          symbol: "none",
          lineStyle: { color: t.palette[i], type: "dashed", width: 1.5, opacity: 0.7 },
          label: {
            color: t.ink,
            fontSize: 16,
            fontWeight: 600,
            formatter: `${lastSector} passes ${Math.round(MARK_SHARE * 100)}% of total`,
            position: "insideEndTop",
            distance: 8,
          },
          data: [{ xAxis: years[markIndex] }],
        },
        markArea: !hasDrop ? undefined : {
          silent: true,
          itemStyle: { color: t.grid },
          label: {
            color: t.inkSoft,
            fontSize: 16,
            fontWeight: 600,
            position: "insideTop",
            formatter: `${dropYear} downturn`,
          },
          data: [[{ xAxis: years[Math.max(dropIndex - 1, 0)] }, { xAxis: years[Math.min(dropIndex + 1, years.length - 1)] }]],
        },
      }),
    };
  }),
});
