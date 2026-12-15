// anyplot.ai
// stem-basic: Basic Stem Plot
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-07-25
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SAMPLE = "Sample Index (n)"; // role: x
const AMPLITUDE = "Amplitude"; // role: y

// Data: damped discrete-time impulse response (signal processing)
const data = Array.from({ length: 40 }, (_, n) => ({
  [SAMPLE]: n,
  [AMPLITUDE]: Math.round(Math.exp(-n / 14) * Math.cos(n * 0.45) * 1000) / 1000,
}));

// Plot: Highcharts core has no stem series, so each stem is a thin column
// (baseline to value) and a scatter series draws the marker at the same points.
const points = data.map((d) => ({ x: d[SAMPLE], y: d[AMPLITUDE] }));
const xs = points.map((p) => p.x);
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "stem-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: SAMPLE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: Math.min(...xs) - 0.5,
    max: Math.max(...xs) + 0.5,
  },
  yAxis: {
    title: { text: AMPLITUDE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 1, zIndex: 2 }],
  },
  legend: { enabled: false },
  tooltip: { valueDecimals: 3 },
  plotOptions: {
    series: { animation: false },
    column: { pointWidth: 3, pointPadding: 0, groupPadding: 0, borderWidth: 0 },
  },
  series: [
    {
      name: `${AMPLITUDE} (stem)`,
      type: "column",
      data: points,
      color: t.palette[0],
      enableMouseTracking: false,
    },
    {
      name: AMPLITUDE,
      type: "scatter",
      data: points,
      color: t.palette[0],
      marker: { radius: 8, symbol: "circle", lineColor: t.pageBg, lineWidth: 1 },
    },
  ],
});
