// anyplot.ai
// line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: season
const YEAR = "Year"; // role: cycle
const TEMP = "Temperature (°C)"; // role: value

// Constants
const TREND_COLOR = t.palette[0]; // Imprint position 1, brand green
const MEAN_COLOR = t.palette[2]; // Imprint position 3, blue for the mean lines
const BAND_COLOR = t.theme === "dark" ? "rgba(255,255,255,0.05)" : "rgba(0,0,0,0.04)";

// Data: replace this block with your own records, one object per row
const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const baseTemps = [-1.5, -0.5, 3.5, 8.5, 14.0, 18.5, 20.5, 19.5, 14.5, 8.5, 3.0, 0.0];
const warmingRate = 0.065; // °C per year
const fakeNoise = (seed) => {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return (x - Math.floor(x) - 0.5) * 2.8;
};
const data = monthNames.flatMap((name, m) =>
  Array.from({ length: 20 }, (_, y) => ({
    [MONTH]: name,
    [YEAR]: 2004 + y,
    [TEMP]: parseFloat((baseTemps[m] + warmingRate * y + fakeNoise(m * 23 + y)).toFixed(1)),
  }))
);

// Plot: reads only data and the constants above
const months = [...new Set(data.map((d) => d[MONTH]))];
const years = [...new Set(data.map((d) => d[YEAR]))].sort((a, b) => a - b);
const groupWidth = years.length + 1; // one empty x unit between groups
const rowsOf = (month) =>
  data.filter((d) => d[MONTH] === month && d[TEMP] != null).sort((a, b) => a[YEAR] - b[YEAR]);
const meanOf = (rows) => rows.reduce((s, d) => s + d[TEMP], 0) / rows.length;

const trendSeries = months.map((month, m) => ({
  type: "line",
  name: "Year-to-year trend",
  color: TREND_COLOR,
  lineWidth: 1.5,
  opacity: 0.85,
  marker: { radius: 4, symbol: "circle", enabled: true },
  data: rowsOf(month).map((d) => ({ x: m * groupWidth + years.indexOf(d[YEAR]), y: d[TEMP] })),
  showInLegend: m === 0,
  zIndex: 1,
}));

const meanSeries = months.map((month, m) => {
  const mean = meanOf(rowsOf(month));
  return {
    type: "line",
    name: "Monthly mean",
    color: MEAN_COLOR,
    lineWidth: 3,
    marker: { enabled: false },
    data: [
      { x: m * groupWidth, y: mean },
      { x: m * groupWidth + years.length - 1, y: mean },
    ],
    showInLegend: m === 0,
    enableMouseTracking: false,
    zIndex: 2,
  };
});

const tickPositions = months.map((_, m) => m * groupWidth + (years.length - 1) / 2);
const plotBands = months.map((_, m) => ({
  from: m * groupWidth - 0.5,
  to: m * groupWidth + years.length - 0.5,
  color: m % 2 === 0 ? BAND_COLOR : "transparent",
}));

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "line-cycle-seasonal · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Average monthly temperature by season, ${years[0]}–${years[years.length - 1]}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },

  xAxis: {
    tickPositions,
    labels: {
      formatter: function () {
        return months[Math.min(Math.round(this.value / groupWidth), months.length - 1)];
      },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    lineColor: t.inkSoft,
    tickColor: "transparent",
    gridLineColor: "transparent",
    plotBands,
  },

  yAxis: {
    title: { text: TEMP, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
  },

  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },

  tooltip: { enabled: false },

  plotOptions: {
    series: { animation: false },
    line: { connectNulls: false },
  },

  series: [...trendSeries, ...meanSeries],
});

// Callout on the group with the highest mean: its fitted warming over the record
const peak = months.reduce((best, month, m) => (meanOf(rowsOf(month)) > meanOf(rowsOf(months[best])) ? m : best), 0);
const peakRows = rowsOf(months[peak]);
const yearMean = peakRows.reduce((s, d) => s + d[YEAR], 0) / peakRows.length;
const slope =
  peakRows.reduce((s, d) => s + (d[YEAR] - yearMean) * (d[TEMP] - meanOf(peakRows)), 0) /
  peakRows.reduce((s, d) => s + (d[YEAR] - yearMean) ** 2, 0);
const warming = slope * (years.length - 1);

if (warming > 0) {
  chart.renderer
    .text(
      `↑ +${warming.toFixed(1)} °C warming (${months[peak]}, ${years.length} yrs)`,
      chart.xAxis[0].toPixels(peak * groupWidth + (years.length - 1) / 2, false),
      chart.plotTop + 18
    )
    .css({ color: TREND_COLOR, fontSize: "11px", fontWeight: "700" })
    .attr({ align: "center", zIndex: 6 })
    .add();
}
