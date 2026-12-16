// anyplot.ai
// line-yield-curve: Yield Curve (Interest Rate Term Structure)
// Library: highcharts 12.6.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-09

//# anyplot-orientation: landscape

const theme = window.ANYPLOT_THEME;
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const MATURITY = "Maturity";  // role: maturity
const MATURITY_YEARS = "Maturity (years)";  // role: maturity_years
const YIELD_PCT = "Yield (%)";  // role: yield_pct

// Constants
const SHORT_END_YEARS = 2; // the inversion band covers maturities up to here

// Data: U.S. Treasury yield curve snapshots (one row per date and maturity)
const data = [
  { [DATE]: "2021-01-04", [MATURITY]: "1M", [MATURITY_YEARS]: 0.083, [YIELD_PCT]: 0.05 },
  { [DATE]: "2021-01-04", [MATURITY]: "3M", [MATURITY_YEARS]: 0.25, [YIELD_PCT]: 0.04 },
  { [DATE]: "2021-01-04", [MATURITY]: "6M", [MATURITY_YEARS]: 0.5, [YIELD_PCT]: 0.05 },
  { [DATE]: "2021-01-04", [MATURITY]: "1Y", [MATURITY_YEARS]: 1, [YIELD_PCT]: 0.07 },
  { [DATE]: "2021-01-04", [MATURITY]: "2Y", [MATURITY_YEARS]: 2, [YIELD_PCT]: 0.13 },
  { [DATE]: "2021-01-04", [MATURITY]: "3Y", [MATURITY_YEARS]: 3, [YIELD_PCT]: 0.21 },
  { [DATE]: "2021-01-04", [MATURITY]: "5Y", [MATURITY_YEARS]: 5, [YIELD_PCT]: 0.46 },
  { [DATE]: "2021-01-04", [MATURITY]: "7Y", [MATURITY_YEARS]: 7, [YIELD_PCT]: 0.73 },
  { [DATE]: "2021-01-04", [MATURITY]: "10Y", [MATURITY_YEARS]: 10, [YIELD_PCT]: 1.07 },
  { [DATE]: "2021-01-04", [MATURITY]: "20Y", [MATURITY_YEARS]: 20, [YIELD_PCT]: 1.63 },
  { [DATE]: "2021-01-04", [MATURITY]: "30Y", [MATURITY_YEARS]: 30, [YIELD_PCT]: 1.83 },
  { [DATE]: "2022-11-07", [MATURITY]: "1M", [MATURITY_YEARS]: 0.083, [YIELD_PCT]: 3.42 },
  { [DATE]: "2022-11-07", [MATURITY]: "3M", [MATURITY_YEARS]: 0.25, [YIELD_PCT]: 4.32 },
  { [DATE]: "2022-11-07", [MATURITY]: "6M", [MATURITY_YEARS]: 0.5, [YIELD_PCT]: 4.6 },
  { [DATE]: "2022-11-07", [MATURITY]: "1Y", [MATURITY_YEARS]: 1, [YIELD_PCT]: 4.75 },
  { [DATE]: "2022-11-07", [MATURITY]: "2Y", [MATURITY_YEARS]: 2, [YIELD_PCT]: 4.57 },
  { [DATE]: "2022-11-07", [MATURITY]: "3Y", [MATURITY_YEARS]: 3, [YIELD_PCT]: 4.43 },
  { [DATE]: "2022-11-07", [MATURITY]: "5Y", [MATURITY_YEARS]: 5, [YIELD_PCT]: 4.13 },
  { [DATE]: "2022-11-07", [MATURITY]: "7Y", [MATURITY_YEARS]: 7, [YIELD_PCT]: 4.01 },
  { [DATE]: "2022-11-07", [MATURITY]: "10Y", [MATURITY_YEARS]: 10, [YIELD_PCT]: 3.96 },
  { [DATE]: "2022-11-07", [MATURITY]: "20Y", [MATURITY_YEARS]: 20, [YIELD_PCT]: 4.13 },
  { [DATE]: "2022-11-07", [MATURITY]: "30Y", [MATURITY_YEARS]: 30, [YIELD_PCT]: 3.93 },
  { [DATE]: "2006-12-29", [MATURITY]: "1M", [MATURITY_YEARS]: 0.083, [YIELD_PCT]: 5.01 },
  { [DATE]: "2006-12-29", [MATURITY]: "3M", [MATURITY_YEARS]: 0.25, [YIELD_PCT]: 5.02 },
  { [DATE]: "2006-12-29", [MATURITY]: "6M", [MATURITY_YEARS]: 0.5, [YIELD_PCT]: 5.0 },
  { [DATE]: "2006-12-29", [MATURITY]: "1Y", [MATURITY_YEARS]: 1, [YIELD_PCT]: 4.94 },
  { [DATE]: "2006-12-29", [MATURITY]: "2Y", [MATURITY_YEARS]: 2, [YIELD_PCT]: 4.82 },
  { [DATE]: "2006-12-29", [MATURITY]: "3Y", [MATURITY_YEARS]: 3, [YIELD_PCT]: 4.76 },
  { [DATE]: "2006-12-29", [MATURITY]: "5Y", [MATURITY_YEARS]: 5, [YIELD_PCT]: 4.72 },
  { [DATE]: "2006-12-29", [MATURITY]: "7Y", [MATURITY_YEARS]: 7, [YIELD_PCT]: 4.72 },
  { [DATE]: "2006-12-29", [MATURITY]: "10Y", [MATURITY_YEARS]: 10, [YIELD_PCT]: 4.71 },
  { [DATE]: "2006-12-29", [MATURITY]: "20Y", [MATURITY_YEARS]: 20, [YIELD_PCT]: 4.85 },
  { [DATE]: "2006-12-29", [MATURITY]: "30Y", [MATURITY_YEARS]: 30, [YIELD_PCT]: 4.82 },
];

// Plot: reads only data and the constants above
const dates = [...new Set(data.map((d) => d[DATE]))];
// Log-transformed x positions give true time spacing on a linear axis
// (avoids Highcharts' label culling on log axes)
const logX = (d) => Math.log10(d[MATURITY_YEARS]) * 10;
const labelAt = new Map(data.map((d) => [logX(d), d[MATURITY]]));
const tickXs = [...labelAt.keys()].sort((a, b) => a - b);
const bandEnd = Math.max(...data.filter((d) => d[MATURITY_YEARS] <= SHORT_END_YEARS).map(logX));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "U.S. Treasury Yield Curves · line-yield-curve · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "18px", fontWeight: "600" }
  },
  xAxis: {
    tickPositions: tickXs,
    labels: {
      formatter: function () { return labelAt.get(this.value); },
      style: { color: t.inkSoft, fontSize: "13px" }
    },
    title: { text: MATURITY, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: "transparent",
    plotBands: [{
      from: tickXs[0],
      to: bandEnd,
      color: theme === "light" ? "rgba(174,48,48,0.07)" : "rgba(174,48,48,0.15)",
      label: {
        text: "Inversion zone",
        style: { color: t.inkSoft, fontSize: "13px", fontStyle: "italic" },
        align: "center",
        verticalAlign: "top",
        y: 18
      }
    }]
  },
  yAxis: {
    title: { text: YIELD_PCT, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: {
      formatter: function () { return this.value.toFixed(1) + "%"; },
      style: { color: t.inkSoft, fontSize: "14px" }
    },
    lineColor: t.inkSoft,
    gridLineColor: t.grid,
    min: 0
  },
  legend: {
    enabled: true,
    layout: "horizontal",
    align: "right",
    verticalAlign: "top",
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderRadius: 4,
    borderWidth: 1
  },
  plotOptions: {
    series: {
      animation: false,
      lineWidth: 2.5,
      marker: { enabled: true, radius: 5, symbol: "circle", lineWidth: 1, lineColor: "transparent" }
    }
  },
  series: dates.map((date) => ({
    name: date,
    data: data.filter((d) => d[DATE] === date).map((d) => ({ x: logX(d), y: d[YIELD_PCT], name: d[MATURITY] }))
  })),
  tooltip: {
    formatter: function () {
      return "<b>" + this.series.name + "</b><br/>" +
             "Maturity: " + this.point.name + "<br/>" +
             "Yield: " + Highcharts.numberFormat(this.y, 2) + "%";
    }
  }
});
