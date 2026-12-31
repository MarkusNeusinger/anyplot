// anyplot.ai
// scatter-marginal: Scatter Plot with Marginal Distributions
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const RAINFALL = "Annual Rainfall (mm)"; // role: x
const YIELD = "Crop Yield (tons/hectare)"; // role: y

// Data: replace this block with your own records, one object per row.
// Annual rainfall vs. crop yield across 400 farm plots — positively correlated
// measurement data, a classic marginal-distribution use case.
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
}
const rng = makeLcg(20260909);
function randNormal() {
  const u1 = Math.max(rng(), 1e-12);
  const u2 = rng();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const data = Array.from({ length: 400 }, () => {
  const rainfall = Math.min(1500, Math.max(300, 900 + randNormal() * 190));
  const yieldTons = Math.min(8.5, Math.max(0.3, 0.0028 * rainfall + randNormal() * 0.55 + 1.0));
  return { [RAINFALL]: Math.round(rainfall), [YIELD]: Math.round(yieldTons * 100) / 100 };
});

// Plot: reads only data and the constants above
const rainfallMm = data.map((d) => d[RAINFALL]);
const yieldTonsPerHa = data.map((d) => d[YIELD]);
const xDataMin = Math.min(...rainfallMm);
const xDataMax = Math.max(...rainfallMm);
const yDataMin = Math.min(...yieldTonsPerHa);
const yDataMax = Math.max(...yieldTonsPerHa);
const xPad = (xDataMax - xDataMin) * 0.06;
const yPad = (yDataMax - yDataMin) * 0.08;
const xAxisMin = Math.floor(xDataMin - xPad);
const xAxisMax = Math.ceil(xDataMax + xPad);
const yAxisMin = Math.max(0, Math.floor((yDataMin - yPad) * 10) / 10);
const yAxisMax = Math.ceil((yDataMax + yPad) * 10) / 10;

// --- Marginal histograms -----------------------------------------------------
function histogram(values, min, max, bins) {
  const width = (max - min) / bins;
  const counts = new Array(bins).fill(0);
  values.forEach((v) => {
    let idx = Math.floor((v - min) / width);
    if (idx < 0) idx = 0;
    if (idx >= bins) idx = bins - 1;
    counts[idx]++;
  });
  return { counts, width };
}

const xHist = histogram(rainfallMm, xAxisMin, xAxisMax, 26);
const yHist = histogram(yieldTonsPerHa, yAxisMin, yAxisMax, 20);

const scatterData = data.map((d) => [d[RAINFALL], d[YIELD]]);
const topHistData = xHist.counts.map((c, i) => [xAxisMin + xHist.width * (i + 0.5), c]);
const rightHistData = yHist.counts.map((c, i) => [yAxisMin + yHist.width * (i + 0.5), c]);

// Gaussian KDE overlay (Silverman bandwidth) on each marginal, scaled to the
// histogram's count axis (density * N * binWidth) so the curve reads directly
// against the bars behind it — adds distributional shape beyond raw bin counts.
function stdDev(values) {
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance = values.reduce((a, b) => a + (b - mean) * (b - mean), 0) / values.length;
  return Math.sqrt(variance);
}
function kdeCurve(values, min, max, binWidth, gridPoints) {
  const n = values.length;
  const bandwidth = Math.max(1e-6, 1.06 * stdDev(values) * Math.pow(n, -0.2));
  const step = (max - min) / (gridPoints - 1);
  const points = [];
  for (let i = 0; i < gridPoints; i++) {
    const x = min + step * i;
    let sum = 0;
    for (const v of values) {
      const u = (x - v) / bandwidth;
      sum += Math.exp(-0.5 * u * u);
    }
    const density = sum / (n * bandwidth * Math.sqrt(2 * Math.PI));
    points.push([x, density * n * binWidth]);
  }
  return points;
}
const xKde = kdeCurve(rainfallMm, xAxisMin, xAxisMax, xHist.width, 80);
const yKde = kdeCurve(yieldTonsPerHa, yAxisMin, yAxisMax, yHist.width, 80);

const scatterColor = Highcharts.color(t.palette[0]).setOpacity(0.6).get();
const marginalColor = Highcharts.color(t.palette[0]).setOpacity(0.4).get();
const kdeLineColor = t.palette[0];

// --- Layout: one chart, three axis pairs placed by pixel boxes (1200x1200 mount)
const PLOT = { left: 90, right: 1180, top: 60, bottom: 1110 }; // plot area in chart px
const TOP_H = 240; // height of the top marginal
const GAP = 10; // gap between panels
const RIGHT_W = 200; // width of the right marginal
const scatterBox = {
  left: PLOT.left,
  width: PLOT.right - PLOT.left - RIGHT_W - GAP,
  top: PLOT.top + TOP_H + GAP,
  height: PLOT.bottom - PLOT.top - TOP_H - GAP,
};
const rightBox = { left: PLOT.right - RIGHT_W, width: RIGHT_W };
const topBox = { top: PLOT.top, height: TOP_H };

// The right marginal grows sideways: a chart can't invert a single series, so each
// bin is a horizontal segment from zero to its count, as thick as the bin is tall.
const binPx = (scatterBox.height / (yAxisMax - yAxisMin)) * yHist.width;
const rightMax = Math.max(...yHist.counts) * 1.05;
const rightBarData = [];
rightHistData.forEach(([y, c]) => rightBarData.push([0, y], [c, y], null));
const rightKde = yKde.map(([y, c]) => [c, y]);

const axisChrome = { lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid };
const tickStyle = (size) => ({ style: { color: t.inkSoft, fontSize: size } });
const titleStyle = (text, size) => ({ text, style: { color: t.inkSoft, fontSize: size } });
const hiddenAxis = { ...axisChrome, lineWidth: 0, tickLength: 0, labels: { enabled: false }, title: { text: null } };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: PLOT.top,
    marginBottom: 1200 - PLOT.bottom,
    marginLeft: PLOT.left,
    marginRight: 1200 - PLOT.right,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "scatter-marginal · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  legend: { enabled: false },
  xAxis: [
    // 0: rainfall, shared by the scatter (bottom) and the top marginal
    {
      ...axisChrome,
      ...scatterBox,
      min: xAxisMin,
      max: xAxisMax,
      startOnTick: false,
      endOnTick: false,
      labels: tickStyle("14px"),
      title: titleStyle(RAINFALL, "16px"),
    },
    // 1: top marginal, same extent as axis 0
    { ...hiddenAxis, left: scatterBox.left, width: scatterBox.width, min: xAxisMin, max: xAxisMax, startOnTick: false, endOnTick: false },
    // 2: right marginal count axis (horizontal)
    {
      ...axisChrome,
      ...rightBox,
      min: 0,
      max: rightMax,
      tickInterval: 25,
      opposite: true,
      startOnTick: false,
      endOnTick: false,
      labels: tickStyle("13px"),
      title: titleStyle("Count", "14px"),
    },
  ],
  yAxis: [
    // 0: yield, shared by the scatter and the right marginal
    {
      ...axisChrome,
      top: scatterBox.top,
      height: scatterBox.height,
      min: yAxisMin,
      max: yAxisMax,
      startOnTick: false,
      endOnTick: false,
      labels: tickStyle("14px"),
      title: titleStyle(YIELD, "16px"),
    },
    // 1: top marginal count axis
    {
      ...axisChrome,
      ...topBox,
      min: 0,
      left: scatterBox.left,
      offset: -14, // pulls the labels back beside the panel; same-side axes otherwise stack
      labels: tickStyle("13px"),
      title: titleStyle("Count", "14px"),
    },
    // 2: right marginal, same extent as axis 0
    { ...hiddenAxis, top: scatterBox.top, height: scatterBox.height, min: yAxisMin, max: yAxisMax, startOnTick: false, endOnTick: false },
  ],
  plotOptions: {
    series: { animation: false },
    column: { pointPadding: 0.03, groupPadding: 0, borderWidth: 0, pointPlacement: "on", pointRange: xHist.width, color: marginalColor },
  },
  series: [
    {
      type: "scatter",
      name: "Farm plots",
      xAxis: 0,
      yAxis: 0,
      data: scatterData,
      color: scatterColor,
      marker: { radius: 4, symbol: "circle", lineColor: t.pageBg, lineWidth: 0.5 },
    },
    { type: "column", name: "Rainfall distribution", xAxis: 1, yAxis: 1, data: topHistData },
    {
      type: "spline",
      name: "Rainfall density",
      xAxis: 1,
      yAxis: 1,
      data: xKde,
      color: kdeLineColor,
      lineWidth: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
    {
      type: "line",
      name: "Yield distribution",
      xAxis: 2,
      yAxis: 2,
      data: rightBarData,
      color: marginalColor,
      lineWidth: binPx * 0.94,
      dashStyle: "Solid", // a dash style switches Highcharts to butt line caps, so the bars end flat
      cropThreshold: Infinity,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
    {
      type: "line",
      name: "Yield density",
      xAxis: 2,
      yAxis: 2,
      data: rightKde,
      color: kdeLineColor,
      lineWidth: 2,
      cropThreshold: Infinity,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
  ],
});
