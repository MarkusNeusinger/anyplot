// anyplot.ai
// ks-test-comparison: Kolmogorov-Smirnov Plot for Distribution Comparison
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GOOD = "Good Customers"; // role: sample1
const BAD = "Bad Customers"; // role: sample2

// Data: credit-scoring model validation, one credit score per customer in each column
let lcgState = 20260826;
function nextRandom() {
  lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
  return lcgState / 4294967296;
}
function randomNormal(mean, stdDev) {
  const u1 = Math.max(nextRandom(), 1e-9);
  const u2 = nextRandom();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * stdDev;
}
const data = Array.from({ length: 400 }, () => ({
  [GOOD]: Math.min(850, Math.max(300, randomNormal(680, 65))),
  [BAD]: Math.min(850, Math.max(300, randomNormal(590, 75))),
}));

// Plot: reads only data and the constants above
const goodScores = data.map((d) => d[GOOD]).filter((v) => v != null).sort((a, b) => a - b);
const badScores = data.map((d) => d[BAD]).filter((v) => v != null).sort((a, b) => a - b);

// Build an ECDF over a shared grid of x values.
function buildEcdf(sortedSample, xGrid) {
  const n = sortedSample.length;
  let pointer = 0;
  return xGrid.map((x) => {
    while (pointer < n && sortedSample[pointer] <= x) pointer += 1;
    return pointer / n;
  });
}

const minScore = Math.floor(Math.min(goodScores[0], badScores[0]) / 10) * 10;
const maxScore = Math.ceil(Math.max(goodScores[goodScores.length - 1], badScores[badScores.length - 1]) / 10) * 10;
const GRID_STEP = 2;
const xGrid = [];
for (let x = minScore; x <= maxScore; x += GRID_STEP) xGrid.push(x);

const goodCdf = buildEcdf(goodScores, xGrid);
const badCdf = buildEcdf(badScores, xGrid);

// K-S statistic: max vertical distance between the two ECDFs, and where it occurs.
let ksStatistic = 0;
let ksIndex = 0;
for (let i = 0; i < xGrid.length; i += 1) {
  const distance = Math.abs(goodCdf[i] - badCdf[i]);
  if (distance > ksStatistic) {
    ksStatistic = distance;
    ksIndex = i;
  }
}
const ksScore = xGrid[ksIndex];
const ksLow = Math.min(goodCdf[ksIndex], badCdf[ksIndex]);
const ksHigh = Math.max(goodCdf[ksIndex], badCdf[ksIndex]);

// Two-sample K-S asymptotic p-value (Kolmogorov distribution survival function).
const nEff = Math.sqrt((goodScores.length * badScores.length) / (goodScores.length + badScores.length));
const lambda = (nEff + 0.12 + 0.11 / nEff) * ksStatistic;
let pValue = 0;
for (let k = 1; k <= 100; k += 1) {
  pValue += 2 * (-1) ** (k - 1) * Math.exp(-2 * k * k * lambda * lambda);
}
pValue = Math.min(1, Math.max(0, pValue));
const pValueLabel = pValue < 0.001 ? "p < 0.001" : `p = ${pValue.toFixed(3)}`;

const goodSeriesData = xGrid.map((x, i) => [x, goodCdf[i]]);
const badSeriesData = xGrid.map((x, i) => [x, badCdf[i]]);

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "ks-test-comparison · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `D = ${ksStatistic.toFixed(3)} at score ${ksScore} · ${pValueLabel}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: "Credit Score", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    min: minScore,
    max: maxScore,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Cumulative Proportion", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    min: 0,
    max: 1,
    tickInterval: 0.2,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    align: "right",
    verticalAlign: "top",
    layout: "vertical",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderWidth: 1,
    borderRadius: 6,
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    {
      name: `${GOOD} (ECDF)`,
      data: goodSeriesData,
      color: t.palette[0],
      step: "left",
      lineWidth: 2.5,
    },
    {
      name: `${BAD} (ECDF)`,
      data: badSeriesData,
      color: t.palette[4],
      step: "left",
      lineWidth: 2.5,
      dashStyle: "ShortDash",
    },
    {
      name: `Max Divergence (D = ${ksStatistic.toFixed(3)})`,
      type: "line",
      data: [
        [ksScore, ksLow],
        [ksScore, ksHigh],
      ],
      color: t.ink,
      lineWidth: 3,
      dashStyle: "ShortDot",
      marker: {
        enabled: true,
        radius: 7,
        symbol: "circle",
        fillColor: t.ink,
        lineColor: t.pageBg,
        lineWidth: 2,
      },
      dataLabels: {
        enabled: true,
        formatter() {
          return this.point.index === 1 ? `Score ${ksScore}` : null;
        },
        align: "right",
        x: -10,
        y: -14,
        backgroundColor: t.elevatedBg,
        borderColor: t.ink,
        borderWidth: 1,
        borderRadius: 4,
        padding: 4,
        style: { color: t.ink, fontSize: "12px", fontWeight: "600", textOutline: "none" },
      },
      enableMouseTracking: false,
    },
  ],
});
