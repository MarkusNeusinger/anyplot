// anyplot.ai
// band-basic: Basic Band Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: x
const LOWER = "Lower bound (mm)"; // role: y_lower
const UPPER = "Upper bound (mm)"; // role: y_upper
const CENTER = "Projected mean (mm)"; // role: y_center

// Deterministic LCG: the browser has no seeded RNG
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}
const nextRandom = makeLcg(42);

// Data: projected global mean sea level rise since a 1900 baseline,
// moderate-emissions scenario, with a 95% prediction interval that widens
// with the forecast horizon.
const data = Array.from({ length: 51 }, (_, step) => {
  const trend = 228 + 4.4 * step + 0.03 * step * step;
  const center = trend + (nextRandom() - 0.5) * 6;
  const halfWidth = 8 + 0.5 * step;
  return {
    [YEAR]: 2025 + step,
    [LOWER]: Math.round((center - halfWidth) * 10) / 10,
    [UPPER]: Math.round((center + halfWidth) * 10) / 10,
    [CENTER]: Math.round(center * 10) / 10,
  };
});

// Plot: reads only data and the constants above
const bandFill = Highcharts.color(t.palette[0]).setOpacity(0.25).get();
// Crop the empty space below the band; the transparent stack base starts at 0.
const axisMin = Math.floor(Math.min(...data.map((d) => d[LOWER])) / 50) * 50;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "band-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Projected sea level rise, moderate-emissions scenario · 95% prediction interval",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: YEAR, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    tickInterval: 10,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: "Sea Level Rise Since 1900 (mm)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: axisMin,
    // The transparent base series sits under the band, not above it.
    reversedStacks: false,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { shared: true, valueSuffix: " mm" },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    // Core Highcharts has no arearange: a transparent base up to y_lower with
    // the band height stacked on top fills exactly y_lower..y_upper.
    {
      name: "Lower bound",
      type: "area",
      data: data.map((d) => [d[YEAR], d[LOWER]]),
      stacking: "normal",
      color: "transparent",
      fillOpacity: 0,
      lineWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "95% prediction interval",
      type: "area",
      data: data.map((d) => [d[YEAR], d[UPPER] - d[LOWER]]),
      stacking: "normal",
      color: bandFill,
      lineWidth: 0,
      enableMouseTracking: false,
    },
    {
      name: "Projected mean",
      type: "line",
      data: data.map((d) => [d[YEAR], d[CENTER]]),
      color: t.palette[0],
      lineWidth: 3,
    },
  ],
});
