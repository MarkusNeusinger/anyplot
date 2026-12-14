// anyplot.ai
// calibration-beer-lambert: Beer-Lambert Calibration Curve
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-20

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CONCENTRATION = "Concentration (mg/L NO₃-N)"; // role: concentration
const ABSORBANCE = "Absorbance"; // role: absorbance

// Constants
const UNKNOWN_ABSORBANCE = 0.45; // measured absorbance of the example unknown sample
const T_CRIT = 2.447; // 95% two-tail critical value at df = 6 (8 standards)

// Data: nitrate colorimetric assay standards at 540 nm, one object per standard (blank included)
const data = [
  { [CONCENTRATION]: 0, [ABSORBANCE]: 0.004 },
  { [CONCENTRATION]: 1, [ABSORBANCE]: 0.089 },
  { [CONCENTRATION]: 2, [ABSORBANCE]: 0.163 },
  { [CONCENTRATION]: 4, [ABSORBANCE]: 0.335 },
  { [CONCENTRATION]: 6, [ABSORBANCE]: 0.492 },
  { [CONCENTRATION]: 8, [ABSORBANCE]: 0.667 },
  { [CONCENTRATION]: 10, [ABSORBANCE]: 0.821 },
  { [CONCENTRATION]: 12, [ABSORBANCE]: 0.991 },
];

// Plot: ordinary least-squares fit and 95% prediction interval
const rows = data.filter((d) => d[CONCENTRATION] != null && d[ABSORBANCE] != null);
const xs = rows.map((d) => d[CONCENTRATION]);
const ys = rows.map((d) => d[ABSORBANCE]);
const n = xs.length;
const xBar = xs.reduce((a, b) => a + b, 0) / n;
const yBar = ys.reduce((a, b) => a + b, 0) / n;
const sxx = xs.reduce((a, x) => a + (x - xBar) ** 2, 0);
const sxy = xs.reduce((a, x, i) => a + (x - xBar) * (ys[i] - yBar), 0);
const syy = ys.reduce((a, y) => a + (y - yBar) ** 2, 0);
const slope = sxy / sxx;
const intercept = yBar - slope * xBar;
const r2 = (sxy * sxy) / (sxx * syy);
const sse = ys.reduce((a, y, i) => a + (y - (slope * xs[i] + intercept)) ** 2, 0);
const residualStdErr = Math.sqrt(sse / (n - 2));

const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const steps = 40;
const grid = Array.from({ length: steps + 1 }, (_, i) => xMin + ((xMax - xMin) * i) / steps);
const halfWidth = (x) => T_CRIT * residualStdErr * Math.sqrt(1 + 1 / n + (x - xBar) ** 2 / sxx);
const lineData = grid.map((x) => [x, slope * x + intercept]);
const bandLower = grid.map((x) => [x, slope * x + intercept - halfWidth(x)]);
const bandWidth = grid.map((x) => [x, 2 * halfWidth(x)]);

const unknownConcentration = (UNKNOWN_ABSORBANCE - intercept) / slope;
const bandColor = Highcharts.color(t.palette[1]).setOpacity(0.28).get();

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "calibration-beer-lambert · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `R² = ${r2.toFixed(4)}  ·  A = ${slope.toFixed(4)}·c + ${intercept.toFixed(4)}`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: {
    title: { text: CONCENTRATION, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: xMin - 0.04 * (xMax - xMin),
    max: xMax + 0.08 * (xMax - xMin),
    startOnTick: false,
    endOnTick: false,
    plotLines: [{ value: unknownConcentration, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3 }],
  },
  yAxis: {
    title: { text: ABSORBANCE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: 0,
    reversedStacks: false,
    plotLines: [{ value: UNKNOWN_ABSORBANCE, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 3 }],
  },
  legend: {
    align: "left",
    verticalAlign: "top",
    x: 60,
    y: 10,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    pointFormat: "Concentration: {point.x:.2f} mg/L<br/>Absorbance: {point.y:.3f}",
  },
  plotOptions: { series: { animation: false } },
  series: [
    {
      type: "scatter",
      name: "Calibration Standards",
      data: rows.map((d) => [d[CONCENTRATION], d[ABSORBANCE]]),
      zIndex: 5,
      marker: { radius: 6, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1 },
    },
    {
      type: "line",
      name: "Regression Fit",
      data: lineData,
      color: t.palette[1],
      lineWidth: 2.5,
      zIndex: 4,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
    // Prediction band: a transparent lower-bound area with the band's width stacked on top.
    {
      type: "area",
      name: "Prediction lower bound",
      data: bandLower,
      stacking: "normal",
      color: "transparent",
      fillOpacity: 0,
      lineWidth: 0,
      zIndex: 1,
      showInLegend: false,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
    {
      type: "area",
      name: "95% Prediction Interval",
      data: bandWidth,
      stacking: "normal",
      color: bandColor,
      fillColor: bandColor,
      fillOpacity: 1,
      lineWidth: 0,
      zIndex: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
    {
      type: "scatter",
      name: "Unknown Sample",
      data: [{ x: unknownConcentration, y: UNKNOWN_ABSORBANCE }],
      zIndex: 6,
      marker: { symbol: "diamond", radius: 8, fillColor: t.palette[2], lineColor: t.pageBg, lineWidth: 1 },
      dataLabels: {
        enabled: true,
        format: `c ≈ ${unknownConcentration.toFixed(2)} mg/L`,
        style: { color: t.ink, fontSize: "14px", fontWeight: "500", textOutline: "none" },
        align: "left",
        x: 16,
        y: 22,
      },
    },
  ],
});
