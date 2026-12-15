// anyplot.ai
// line-yield-curve: Yield Curve (Interest Rate Term Structure)
// Library: highcharts 12.6.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-09

//# anyplot-orientation: landscape

const theme = window.ANYPLOT_THEME;
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Snapshot date";  // role: date
const MATURITY = "Maturity";  // role: maturity
const YEARS = "Maturity (years)";  // role: maturity_years
const YIELD = "Yield (%)";  // role: yield_pct

// Data: U.S. Treasury yield curve snapshots, one object per maturity and date
const data = [
  { [DATE]: "2021-01-15", [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 0.05 },
  { [DATE]: "2021-01-15", [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 0.04 },
  { [DATE]: "2021-01-15", [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 0.05 },
  { [DATE]: "2021-01-15", [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 0.07 },
  { [DATE]: "2021-01-15", [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 0.13 },
  { [DATE]: "2021-01-15", [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 0.21 },
  { [DATE]: "2021-01-15", [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 0.46 },
  { [DATE]: "2021-01-15", [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 0.73 },
  { [DATE]: "2021-01-15", [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 1.07 },
  { [DATE]: "2021-01-15", [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 1.63 },
  { [DATE]: "2021-01-15", [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 1.83 },
  { [DATE]: "2022-11-15", [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 3.42 },
  { [DATE]: "2022-11-15", [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 4.32 },
  { [DATE]: "2022-11-15", [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 4.6 },
  { [DATE]: "2022-11-15", [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 4.75 },
  { [DATE]: "2022-11-15", [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 4.57 },
  { [DATE]: "2022-11-15", [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 4.43 },
  { [DATE]: "2022-11-15", [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 4.13 },
  { [DATE]: "2022-11-15", [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 4.01 },
  { [DATE]: "2022-11-15", [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 3.96 },
  { [DATE]: "2022-11-15", [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 4.13 },
  { [DATE]: "2022-11-15", [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 3.93 },
  { [DATE]: "2019-03-15", [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 2.46 },
  { [DATE]: "2019-03-15", [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 2.45 },
  { [DATE]: "2019-03-15", [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 2.46 },
  { [DATE]: "2019-03-15", [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 2.4 },
  { [DATE]: "2019-03-15", [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 2.31 },
  { [DATE]: "2019-03-15", [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 2.24 },
  { [DATE]: "2019-03-15", [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 2.23 },
  { [DATE]: "2019-03-15", [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 2.31 },
  { [DATE]: "2019-03-15", [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 2.41 },
  { [DATE]: "2019-03-15", [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 2.66 },
  { [DATE]: "2019-03-15", [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 2.88 },
];

// Plot: log10 of the maturity in years spaces the ticks by true time
const dates = [...new Set(data.map((d) => d[DATE]))];
const logX = (d) => Math.log10(d[YEARS]) * 10;
const tickRows = data.filter((d) => d[DATE] === dates[0]);
const tickLabels = new Map(tickRows.map((d) => [logX(d), d[MATURITY]]));
// Spread = yield near 10Y minus yield near 6M; its sign names the curve shape
const nearest = (rows, years) =>
  rows.reduce((best, d) => (Math.abs(d[YEARS] - years) < Math.abs(best[YEARS] - years) ? d : best));
const spreadOf = (date) => {
  const rows = data.filter((d) => d[DATE] === date);
  return nearest(rows, 10)[YIELD] - nearest(rows, 0.5)[YIELD];
};
const shapeOf = (date) => {
  const spread = spreadOf(date);
  return spread > 0.3 ? "Normal" : spread < -0.3 ? "Inverted" : "Flat";
};
const curveName = (date) => {
  const month = new Date(date + "T00:00:00Z").toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
  return month + " \u2014 " + shapeOf(date);
};

// Inversion band: from the shortest maturity to the last one where the most inverted curve
// still sits more than 0.5 pp above its own 10Y yield
const invertedDate = dates.reduce((a, b) => (spreadOf(b) < spreadOf(a) ? b : a));
const inverted = data.filter((d) => d[DATE] === invertedDate);
const ref10 = nearest(inverted, 10)[YIELD];
const bandEnd = Math.max(...inverted.filter((d) => d[YIELD] - ref10 > 0.5).map(logX));
const bandStart = Math.min(...data.map(logX));

// Title length = 84 chars → fontSize = round(22 * 67 / 84) = 18px
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" }
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "U.S. Treasury Yield Curves · line-yield-curve · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "18px", fontWeight: "600" }
  },

  xAxis: {
    tickPositions: [...tickLabels.keys()],
    labels: {
      formatter: function () { return tickLabels.get(this.value); },
      style: { color: t.inkSoft, fontSize: "13px" }
    },
    title: {
      text: MATURITY,
      style: { color: t.inkSoft, fontSize: "16px" }
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: "transparent",
    plotBands: [
      {
        from: bandStart,
        to: bandEnd,
        color: theme === "light" ? "rgba(174,48,48,0.07)" : "rgba(174,48,48,0.15)",
        label: {
          text: "Inversion zone",
          style: { color: t.inkSoft, fontSize: "13px", fontStyle: "italic" },
          align: "center",
          verticalAlign: "top",
          y: 18
        }
      }
    ]
  },

  yAxis: {
    title: {
      text: YIELD,
      style: { color: t.inkSoft, fontSize: "16px" }
    },
    labels: {
      formatter: function () { return this.value.toFixed(1) + "%"; },
      style: { color: t.inkSoft, fontSize: "14px" }
    },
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
      marker: {
        enabled: true,
        radius: 5,
        symbol: "circle",
        lineWidth: 1,
        lineColor: "transparent"
      }
    }
  },

  series: dates.map((date) => ({
    name: curveName(date),
    data: data.filter((d) => d[DATE] === date).map((d) => ({ x: logX(d), y: d[YIELD], name: d[MATURITY] }))
  })),

  tooltip: {
    formatter: function () {
      return "<b>" + this.series.name + "</b><br/>" +
             "Maturity: " + this.point.name + "<br/>" +
             "Yield: " + Highcharts.numberFormat(this.y, 2) + "%";
    }
  }
});
