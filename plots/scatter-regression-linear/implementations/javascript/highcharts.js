// anyplot.ai
// scatter-regression-linear: Scatter Plot with Linear Regression
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-05
const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seedable RNG
function lcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const SPEND = "Advertising Spend ($k)"; // role: x
const REVENUE = "Sales Revenue ($k)"; // role: y

// Data: replace this block with your own records, one object per row
const rand = lcg(42);
const data = Array.from({ length: 160 }, () => {
  const spend = 10 + rand() * 90;
  const noise = Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  return { [SPEND]: spend, [REVENUE]: 25 + 3.4 * spend + noise * 45 };
});

// Plot: reads only data and the constants above
const n = data.length;
const xs = data.map((d) => d[SPEND]);
const ys = data.map((d) => d[REVENUE]);
const xBar = xs.reduce((a, b) => a + b, 0) / n;
const yBar = ys.reduce((a, b) => a + b, 0) / n;
const sxx = xs.reduce((a, x) => a + (x - xBar) ** 2, 0);
const syy = ys.reduce((a, y) => a + (y - yBar) ** 2, 0);
const sxy = xs.reduce((a, x, i) => a + (x - xBar) * (ys[i] - yBar), 0);
const slope = sxy / sxx;
const intercept = yBar - slope * xBar;
const r2 = (sxy * sxy) / (sxx * syy);
const sse = ys.reduce((a, y, i) => a + (y - (slope * xs[i] + intercept)) ** 2, 0);
const residualStdErr = Math.sqrt(sse / (n - 2));
const df = n - 2;
const tCrit = 1.96 + (1.96 ** 3 + 1.96) / (4 * df); // 95% two-tail t quantile

// Regression line and 95% CI band, sampled across the observed x-range
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const steps = 40;
const grid = Array.from({ length: steps + 1 }, (_, i) => xMin + ((xMax - xMin) * i) / steps);
const lineData = grid.map((x) => [x, slope * x + intercept]);
const halfWidth = grid.map((x) => tCrit * residualStdErr * Math.sqrt(1 / n + (x - xBar) ** 2 / sxx));
const bandLow = grid.map((x, i) => [x, slope * x + intercept - halfWidth[i]]);
const bandSpan = grid.map((x, i) => [x, 2 * halfWidth[i]]);

const bandColor = Highcharts.color(t.palette[2]).setOpacity(t.theme === "dark" ? 0.32 : 0.18).get();
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Ad Spend vs. Sales Revenue · scatter-regression-linear · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `R² = ${r2.toFixed(3)}  ·  y = ${slope.toFixed(2)}x + ${intercept.toFixed(1)}`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: {
    title: { text: SPEND, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: xMin - 2,
    max: xMax + 2,
  },
  yAxis: {
    title: { text: REVENUE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    reversedStacks: false,
  },
  legend: {
    align: "left",
    verticalAlign: "top",
    x: 60,
    y: 10,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { pointFormat: "Spend: {point.x:.1f}k<br/>Revenue: {point.y:.1f}k" },
  plotOptions: { series: { animation: false } },
  series: [
    {
      type: "area",
      name: "CI lower bound",
      data: bandLow,
      stacking: "normal",
      fillColor: "transparent",
      lineWidth: 0,
      marker: { enabled: false },
      showInLegend: false,
      enableMouseTracking: false,
      zIndex: 1,
    },
    {
      type: "area",
      name: "95% Confidence Interval",
      data: bandSpan,
      stacking: "normal",
      color: t.palette[2],
      fillColor: bandColor,
      lineWidth: 0,
      marker: { enabled: false },
      enableMouseTracking: false,
      zIndex: 2,
    },
    {
      type: "scatter",
      name: "Observations",
      data: data.map((d) => [d[SPEND], d[REVENUE]]),
      zIndex: 5,
      marker: {
        symbol: "circle",
        radius: 5,
        fillColor: Highcharts.color(t.palette[0]).setOpacity(0.65).get(),
        lineColor: t.pageBg,
        lineWidth: 0.5,
      },
    },
    {
      type: "line",
      name: "Regression fit",
      data: lineData,
      color: t.palette[2],
      lineWidth: 2.5,
      zIndex: 4,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
  ],
});
