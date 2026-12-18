// anyplot.ai
// pdp-basic: Partial Dependence Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0]; // "#009E73" — always first series

// Columns: set these to your data's column names
const LIVING_AREA = "Living Area (sq ft)"; // role: feature_values
const PD = "Predicted Sale Price ($)"; // role: partial_dependence
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper

// Data: partial dependence of a gradient-boosting model's predicted sale price
// on living area, one row per grid value, with a bootstrap 90% interval that is
// widest at the sparse edges of the range.
const makeRand = (seed) => () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
  return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
};
const rand = makeRand(42);
const GRID_POINTS = 60;
const data = Array.from({ length: GRID_POINTS }, (_, i) => {
  const area = 500 + (i * 3500) / (GRID_POINTS - 1);
  const pd =
    180000 +
    95000 * (1 - Math.exp(-area / 1400)) +
    2200 * Math.sin(area / 420) * (rand() * 0.6 + 0.7);
  const half = 6000 + 30000 * Math.pow((area - 2250) / 1750, 2);
  return { [LIVING_AREA]: area, [PD]: pd, [CI_LOWER]: pd - half, [CI_UPPER]: pd + half };
});

// Plot: reads only data and the constants above
const pdpLine = data.map((d) => [d[LIVING_AREA], d[PD]]);
const ciUpper = data.map((d) => [d[LIVING_AREA], d[CI_UPPER]]);
const ciLower = data.map((d) => [d[LIVING_AREA], d[CI_LOWER]]);

// Fill anchor safely below every band value so the two area fills only ever
// meet each other, never the plot's visible floor.
const lowest = Math.min(...data.map((d) => d[CI_LOWER]));
const highest = Math.max(...data.map((d) => d[CI_UPPER]));
const bandFloor = lowest - 40000;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "spline",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "pdp-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Gradient-boosting model · predicted sale price vs. living area · shaded band = bootstrap 90% CI",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: LIVING_AREA, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: data[0][LIVING_AREA],
    max: data[data.length - 1][LIVING_AREA],
  },
  yAxis: {
    title: { text: PD, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "${value:,.0f}" },
    // Pin to the band: the invisible fill threshold would otherwise pull the autorange down.
    min: lowest,
    max: highest,
    startOnTick: false,
    endOnTick: false,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: { series: { animation: false } },
  tooltip: { enabled: false },
  series: [
    {
      type: "area",
      name: "90% confidence interval",
      data: ciUpper,
      threshold: bandFloor,
      lineWidth: 0,
      fillColor: Highcharts.color(BRAND).setOpacity(0.18).get(),
      marker: { enabled: false },
      enableMouseTracking: false,
    },
    {
      type: "area",
      name: "ci-erase",
      data: ciLower,
      threshold: bandFloor,
      lineWidth: 0,
      fillColor: t.pageBg,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      type: "spline",
      name: "Partial dependence",
      data: pdpLine,
      color: BRAND,
      lineWidth: 3,
      marker: { enabled: false },
    },
  ],
});
