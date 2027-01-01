// anyplot.ai
// histogram-density: Density Histogram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Seeded PRNG: Math.random() cannot be seeded in the browser.
function mulberry32(seed) {
  let a = seed;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let z = Math.imul(a ^ (a >>> 15), 1 | a);
    z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z;
    return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
  };
}

// Constants
const NUM_BINS = 24;
const CURVE_POINTS = 120;

// Columns: set these to your data's column names
const DIAMETER = "Bolt Diameter (mm)"; // role: values

// Data: replace this block with your own records, one object per row
const rand = mulberry32(42);
const data = Array.from({ length: 600 }, () => {
  // Box-Muller: bolt diameters around 10 mm, machining variability 0.05 mm
  const u1 = Math.max(rand(), 1e-12);
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return { [DIAMETER]: 10 + 0.05 * z };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[DIAMETER]).filter((v) => v != null);
const n = values.length;
const dataMin = Math.min(...values);
const dataMax = Math.max(...values);
const binWidth = (dataMax - dataMin) / NUM_BINS;
const counts = new Array(NUM_BINS).fill(0);
values.forEach((v) => {
  counts[Math.min(NUM_BINS - 1, Math.floor((v - dataMin) / binWidth))] += 1;
});
// Density: count / (n * binWidth), so the bar areas sum to 1
const histogramData = counts.map((count, i) => [
  dataMin + (i + 0.5) * binWidth,
  count / (n * binWidth),
]);

// Normal PDF fitted to the sample (goodness-of-fit reference)
const sampleMean = values.reduce((sum, v) => sum + v, 0) / n;
const sampleSd = Math.sqrt(
  values.reduce((sum, v) => sum + (v - sampleMean) ** 2, 0) / (n - 1),
);
function normalPdf(x) {
  return (
    Math.exp(-0.5 * ((x - sampleMean) / sampleSd) ** 2) /
    (sampleSd * Math.sqrt(2 * Math.PI))
  );
}
const curveMin = sampleMean - 4 * sampleSd;
const curveMax = sampleMean + 4 * sampleSd;
const pdfCurve = Array.from({ length: CURVE_POINTS }, (_, i) => {
  const x = curveMin + (i / (CURVE_POINTS - 1)) * (curveMax - curveMin);
  return [x, normalPdf(x)];
});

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
    text: "histogram-density · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "linear",
    title: {
      text: DIAMETER,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineWidth: 0,
    tickWidth: 0,
    gridLineColor: t.grid,
    tickInterval: 0.05,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value:.2f}",
    },
    plotLines: [
      {
        value: sampleMean,
        color: t.inkSoft,
        width: 1.5,
        dashStyle: "ShortDot",
        zIndex: 5,
        label: {
          text: `Mean ${sampleMean.toFixed(3)} mm`,
          rotation: 0,
          align: "left",
          verticalAlign: "top",
          x: 8,
          y: 8,
          backgroundColor: t.pageBg,
          borderRadius: 3,
          padding: 4,
          style: { color: t.inkSoft, fontSize: "13px", fontWeight: "600" },
        },
      },
    ],
  },
  yAxis: {
    title: { text: "Density", style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 0,
    min: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    useHTML: false,
    formatter() {
      const x = Highcharts.numberFormat(this.x, 3);
      const y = Highcharts.numberFormat(this.y, 2);
      return `${DIAMETER}: <b>${x}</b><br/>${this.series.name}: <b>${y}</b>`;
    },
  },
  plotOptions: {
    series: { animation: false },
    column: {
      pointRange: binWidth,
      pointPadding: 0,
      groupPadding: 0,
      borderWidth: 1,
      borderColor: t.pageBg,
    },
  },
  series: [
    {
      name: "Empirical density",
      type: "column",
      data: histogramData,
      color: t.palette[0],
    },
    {
      name: "Normal PDF (fit)",
      type: "areaspline",
      data: pdfCurve,
      color: t.ink,
      fillOpacity: 0.08,
      dashStyle: "Dash",
      lineWidth: 2.5,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
  ],
});
