// anyplot.ai
// area-stacked-percent: 100% Stacked Area Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Quarter"; // role: time
const ASSET_CLASS = "Asset class"; // role: category
const VALUE = "Value ($ thousand)"; // role: value

// Data: replace this block with your own records, one object per row
// Quarterly portfolio allocation across five asset classes, in $ thousands.
const quarterLabels = [
  "2022 Q1", "2022 Q2", "2022 Q3", "2022 Q4",
  "2023 Q1", "2023 Q2", "2023 Q3", "2023 Q4",
  "2024 Q1", "2024 Q2", "2024 Q3", "2024 Q4",
];
const holdings = {
  Equities: [520, 540, 560, 590, 610, 650, 690, 720, 760, 800, 840, 880],
  Bonds: [380, 370, 360, 350, 330, 310, 290, 270, 250, 230, 210, 190],
  "Real estate": [150, 155, 160, 165, 175, 180, 185, 190, 195, 200, 205, 210],
  Commodities: [90, 95, 100, 105, 115, 120, 115, 110, 105, 100, 95, 90],
  Cash: [110, 105, 95, 85, 80, 75, 70, 65, 60, 55, 50, 45],
};
const data = Object.entries(holdings).flatMap(([name, values]) =>
  values.map((v, i) => ({ [QUARTER]: quarterLabels[i], [ASSET_CLASS]: name, [VALUE]: v }))
);

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const classes = [...new Set(data.map((d) => d[ASSET_CLASS]))];
const lastQuarter = quarters[quarters.length - 1];

// Label the first class at the final quarter with its name and exact share
// (percentage comes from the stacking:"percent" engine via point.percentage).
// The label belongs to the point, so it hides and re-computes with the legend.
const seriesData = classes.map((name, s) =>
  quarters.map((q) => {
    const y = data.find((d) => d[QUARTER] === q && d[ASSET_CLASS] === name)?.[VALUE] ?? null;
    if (s !== 0 || q !== lastQuarter) return y;
    return {
      y,
      dataLabels: {
        enabled: true,
        format: "{series.name} {point.percentage:.0f}%",
        align: "right",
        verticalAlign: "middle",
        x: -10,
        style: { color: t.ink, fontSize: "16px", fontWeight: "700", textOutline: "none" },
      },
    };
  })
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    spacingRight: 20,
    style: { fontFamily: "inherit" },
    events: {
      // Area labels anchor at the layer's top edge; re-center the label in the
      // layer's thickness (top = 100%, bottom = 100% - share) after every redraw.
      render() {
        const p = this.series[0].points[quarters.length - 1];
        const dl = p && p.dataLabel;
        if (!dl || !this.series[0].visible) return;
        const mid = this.yAxis[0].toPixels(100 - p.percentage / 2, true);
        dl.attr({ y: mid - 11 }); // 11px: offset from the text element's y to its visual center at 16px bold
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "area-stacked-percent · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: quarters,
    title: { text: QUARTER, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Share of portfolio (%)", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return this.value + "%";
      },
    },
    min: 0,
    max: 100,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    pointFormat:
      '<span style="color:{point.color}">●</span> {series.name}: <b>{point.percentage:.1f}%</b> (${point.y}k)<br/>',
    shared: true,
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
    area: {
      stacking: "percent",
      lineWidth: 1.5,
      lineColor: t.pageBg,
      fillOpacity: 0.9,
    },
  },
  series: classes.map((name, s) => ({
    name,
    data: seriesData[s],
    ...(s === 0 ? { lineWidth: 2.5 } : {}),
  })),
});
