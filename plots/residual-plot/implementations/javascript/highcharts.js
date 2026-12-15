// anyplot.ai
// residual-plot: Residual Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const Y_TRUE = "Observed price ($k)"; // role: y_true
const Y_PRED = "Fitted value ($k)"; // role: y_pred

// Data: replace this block with your own records, one object per row
// Simulated house-price regression with mild heteroscedasticity (funnel-shaped spread).
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
function gaussian(rand) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const rand = lcg(42);
const data = Array.from({ length: 220 }, () => {
  const predicted = Number((150 + rand() * 500).toFixed(1));
  const noiseScale = 8 + predicted * 0.08;
  const residual = Number((gaussian(rand) * noiseScale).toFixed(1));
  return { [Y_PRED]: predicted, [Y_TRUE]: Number((predicted + residual).toFixed(1)) };
});

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[Y_TRUE] != null && d[Y_PRED] != null)
  .map((d) => ({ x: d[Y_PRED], y: Number((d[Y_TRUE] - d[Y_PRED]).toFixed(1)) }));
const n = rows.length;
const mean = rows.reduce((a, p) => a + p.y, 0) / n;
const sd = Math.sqrt(rows.reduce((a, p) => a + (p.y - mean) ** 2, 0) / n);
const threshold = 2 * sd;

const inlierPoints = rows.filter((p) => Math.abs(p.y) <= threshold);
const outlierPoints = rows.filter((p) => Math.abs(p.y) > threshold);

const xs = rows.map((p) => p.x);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const xPad = (xMax - xMin) * 0.04;

// Binned-mean smoothing line: makes the local average of the residuals explicit.
const sortedPoints = [...rows].sort((a, b) => a.x - b.x);
const binCount = 10;
const binWidth = (xMax - xMin) / binCount;
const trendPoints = [];
for (let b = 0; b < binCount; b++) {
  const lo = xMin + b * binWidth;
  const hi = lo + binWidth;
  const inBin = sortedPoints.filter((p) => p.x >= lo && (b === binCount - 1 ? p.x <= hi : p.x < hi));
  if (inBin.length === 0) continue;
  const meanX = inBin.reduce((a, p) => a + p.x, 0) / inBin.length;
  const meanY = inBin.reduce((a, p) => a + p.y, 0) / inBin.length;
  trendPoints.push([Number(meanX.toFixed(1)), Number(meanY.toFixed(2))]);
}

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "residual-plot · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: "Fitted Value ($k)", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    min: xMin - xPad,
    max: xMax + xPad,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Residual ($k)", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: 0,
        color: t.ink,
        width: 2,
        zIndex: 3,
      },
    ],
    plotBands: [
      {
        from: -threshold,
        to: threshold,
        color: Highcharts.color(t.inkSoft).setOpacity(0.08).get("rgba"),
        zIndex: 0,
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter: function () {
      return `<b>Fitted:</b> $${this.x}k<br/><b>Residual:</b> $${this.y}k`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 4, symbol: "circle" },
    },
  },
  series: [
    {
      name: "Residuals (within ±2 SD)",
      data: inlierPoints,
      color: t.palette[0],
      marker: { fillColor: Highcharts.color(t.palette[0]).setOpacity(0.5).get("rgba"), lineWidth: 0 },
    },
    {
      name: "Outliers (beyond ±2 SD)",
      data: outlierPoints,
      color: t.palette[4],
      marker: { radius: 6, lineColor: t.ink, lineWidth: 1 },
      dataLabels: {
        enabled: true,
        formatter: function () {
          return (this.y < 0 ? "-$" : "$") + Math.abs(this.y).toFixed(1) + "k";
        },
        y: -12,
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
      },
    },
    {
      name: "Trend (binned mean)",
      type: "spline",
      data: trendPoints,
      color: t.palette[1],
      lineWidth: 2.5,
      dashStyle: "ShortDash",
      marker: { enabled: false },
      enableMouseTracking: false,
      zIndex: 2,
    },
  ],
});
