// anyplot.ai
// density-basic: Basic Density Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REACTION_TIME = "Reaction Time (ms)"; // role: values

// Data: reaction times (ms) in a cognitive test, right-skewed; replace with your own records
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function exponential(mean) {
  return -Math.log(1 - rand()) * mean;
}

const sampleSize = 400;
const gammaShape = 4;
const componentMean = 45;
const baselineMs = 180;
const data = Array.from({ length: sampleSize }, () => {
  let total = baselineMs;
  for (let i = 0; i < gammaShape; i++) total += exponential(componentMean);
  return { [REACTION_TIME]: total };
});

// Plot: kernel density estimate (Gaussian kernel, Silverman bandwidth)
const values = data.map((d) => d[REACTION_TIME]).filter((v) => v != null);

function mean(arr) {
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}
function std(arr) {
  const m = mean(arr);
  const variance = arr.reduce((a, b) => a + (b - m) ** 2, 0) / (arr.length - 1);
  return Math.sqrt(variance);
}
function gaussianPdf(z) {
  return Math.exp(-0.5 * z * z) / Math.sqrt(2 * Math.PI);
}

const n = values.length;
const bandwidth = 1.06 * std(values) * n ** (-1 / 5);
const dataMin = Math.min(...values);
const dataMax = Math.max(...values);
const gridPoints = 200;
const gridMin = dataMin - 3 * bandwidth;
const gridMax = dataMax + 3 * bandwidth;
const step = (gridMax - gridMin) / (gridPoints - 1);

const densityCurve = [];
for (let i = 0; i < gridPoints; i++) {
  const x = gridMin + i * step;
  const density =
    values.reduce((sum, xi) => sum + gaussianPdf((x - xi) / bandwidth), 0) / (n * bandwidth);
  densityCurve.push([x, density]);
}

const maxDensity = Math.max(...densityCurve.map((p) => p[1]));
const rugY = -maxDensity * 0.06;
const rugData = values.map((v) => [v, rugY]);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "areaspline",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "density-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: REACTION_TIME, style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 0,
    tickWidth: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: -maxDensity * 0.09,
    title: { text: "Probability Density", style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 0,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return this.value < 0 ? "" : this.axis.defaultLabelFormatter.call(this);
      },
    },
    plotLines: [{ value: 0, color: t.inkSoft, width: 1, zIndex: 1 }],
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    areaspline: {
      lineWidth: 3,
      marker: { enabled: false },
    },
    scatter: {
      marker: { radius: 3, symbol: "circle" },
      opacity: 0.85,
    },
  },
  series: [
    {
      type: "areaspline",
      name: "Density",
      data: densityCurve,
      color: t.palette[0],
      tooltip: {
        headerFormat: "",
        pointFormatter() {
          return `${REACTION_TIME}: <b>${Math.round(this.x)} ms</b><br/>Probability Density: <b>${this.y < 0.001 ? this.y.toExponential(2) : this.y.toPrecision(3)}</b>`;
        },
      },
      fillColor: {
        linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 },
        stops: [
          [0, Highcharts.color(t.palette[0]).setOpacity(0).get("rgba")],
          [0.45, Highcharts.color(t.palette[0]).setOpacity(0.35).get("rgba")],
          [0.55, Highcharts.color(t.palette[0]).setOpacity(0.35).get("rgba")],
          [1, Highcharts.color(t.palette[0]).setOpacity(0).get("rgba")],
        ],
      },
    },
    {
      type: "scatter",
      name: "Observations",
      data: rugData,
      color: t.palette[0],
      tooltip: {
        headerFormat: "",
        pointFormatter() {
          return `Observation: <b>${Math.round(this.x)} ms</b>`;
        },
      },
    },
  ],
});
