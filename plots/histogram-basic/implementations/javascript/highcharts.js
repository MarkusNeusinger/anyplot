// anyplot.ai
// histogram-basic: Basic Histogram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AMOUNT = "Transaction Amount ($)"; // role: values

// Data: replace this block with your own records, one object per row
// Retail transaction amounts, right-skewed: many small purchases, a gradually
// thinning tail of larger ones. A Gamma(shape=3, scale=40) draw via a sum of
// exponentials, generated with a fixed-seed LCG.
const data = (() => {
  let seed = 42;
  const random = () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let z = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z;
    return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
  };
  const exponential = (rate) => -Math.log(1 - random()) / rate;
  const scale = 40;
  return Array.from({ length: 400 }, () => ({
    [AMOUNT]:
      exponential(1 / scale) + exponential(1 / scale) + exponential(1 / scale),
  }));
})();

// Plot: reads only data and the constants above
const amounts = data.map((d) => d[AMOUNT]).filter((v) => v != null);
const binCount = Math.round(1.2 * Math.sqrt(amounts.length));
const dataMin = Math.min(...amounts);
const dataMax = Math.max(...amounts);
const binWidth = (dataMax - dataMin) / binCount;

const binCounts = new Array(binCount).fill(0);
amounts.forEach((value) => {
  const idx = Math.min(binCount - 1, Math.floor((value - dataMin) / binWidth));
  binCounts[idx] += 1;
});

const histogramData = binCounts.map((count, idx) => ({
  x: dataMin + (idx + 0.5) * binWidth,
  y: count,
}));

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
    text: "histogram-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: {
      text: AMOUNT,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return "$" + Math.round(this.value);
      },
    },
  },
  yAxis: {
    min: 0,
    title: {
      text: "Frequency",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormatter() {
      const lo = this.x - binWidth / 2;
      const hi = this.x + binWidth / 2;
      return `$${lo.toFixed(0)}–$${hi.toFixed(0)}: <b>${this.y}</b>`;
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
      states: {
        hover: {
          brightness: 0.1,
          borderColor: t.ink,
        },
      },
    },
  },
  series: [{ name: "Transactions", data: histogramData, color: t.palette[0] }],
});
