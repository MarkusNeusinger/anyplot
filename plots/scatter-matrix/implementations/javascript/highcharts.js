// anyplot.ai
// scatter-matrix: Scatter Plot Matrix
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-09
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VARIABLES = ["Bloom Diameter (cm)", "Petal Count", "Stem Length (cm)", "Fragrance Score"]; // role: variable_
const GROUP = "Cultivar"; // role: group

// Data: replace this block with your own records, one object per row
// Rose cultivar bloom measurements — 3 cultivars, 4 continuous traits, 45
// specimens each, drawn from a fixed-seed PRNG so every render is identical.
function mulberry32(seed) {
  return function () {
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}
const rand = mulberry32(42);
function randNormal(mean, std) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
}
const cultivars = [
  { name: "Hybrid Tea", mean: [11.0, 35, 55, 6.5], std: [1.1, 4, 6, 1.0] },
  { name: "Floribunda", mean: [7.0, 25, 40, 4.5], std: [0.8, 3, 5, 1.1] },
  { name: "Climbing", mean: [8.5, 20, 90, 7.5], std: [0.9, 3, 10, 0.9] },
];
const data = cultivars.flatMap((c) =>
  Array.from({ length: 45 }, () => ({
    [GROUP]: c.name,
    ...Object.fromEntries(VARIABLES.map((v, i) => [v, randNormal(c.mean[i], c.std[i])])),
  })),
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[GROUP]))];
const column = (v, group) => data.filter((d) => group === undefined || d[GROUP] === group).map((d) => d[v]);
const mean = (values) => values.reduce((a, b) => a + b, 0) / values.length;
const stdDev = (values) => Math.sqrt(mean(values.map((x) => (x - mean(values)) ** 2)));

// Shared limits per variable, padded a little so edge points are not clipped.
const limits = VARIABLES.map((v) => {
  const values = column(v);
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const pad = (hi - lo) * 0.08;
  return { rawMin: lo, rawMax: hi, min: lo - pad, max: hi + pad };
});

// Headline pair: the variable pair whose worst-case (minimum) standardized
// distance between any two group centroids is largest, so every group is
// confidently distinguishable from every other there.
function pairSeparation(i, j) {
  const si = stdDev(column(VARIABLES[i]));
  const sj = stdDev(column(VARIABLES[j]));
  let minDist = Infinity;
  for (let a = 0; a < groups.length; a++) {
    for (let b = a + 1; b < groups.length; b++) {
      const dx = (mean(column(VARIABLES[i], groups[a])) - mean(column(VARIABLES[i], groups[b]))) / si;
      const dy = (mean(column(VARIABLES[j], groups[a])) - mean(column(VARIABLES[j], groups[b]))) / sj;
      minDist = Math.min(minDist, Math.hypot(dx, dy));
    }
  }
  return minDist;
}
let bestPair = [0, 1];
let bestScore = -Infinity;
for (let i = 0; i < VARIABLES.length; i++) {
  for (let j = i + 1; j < VARIABLES.length; j++) {
    const score = pairSeparation(i, j);
    if (score > bestScore) {
      bestScore = score;
      bestPair = [i, j];
    }
  }
}

function histogram(values, min, max, bins) {
  const width = (max - min) / bins;
  const counts = new Array(bins).fill(0);
  values.forEach((value) => {
    counts[Math.min(bins - 1, Math.max(0, Math.floor((value - min) / width)))] += 1;
  });
  return counts.map((count, idx) => ({ x: min + width * (idx + 0.5), y: count }));
}

// Highcharts core has no SPLOM series type, so the matrix is built from n*n
// independent xAxis/yAxis pairs positioned as percentages of the plot area —
// one axis pair per cell, aligned min/max down each column and across each
// row. Only the outer edge axes carry tick labels and titles.
const n = VARIABLES.length;
const gapPct = 3;
const cellPct = (100 - (n - 1) * gapPct) / n;
const cellStart = (idx) => idx * (cellPct + gapPct);
const tickFormatter = function () {
  return Highcharts.numberFormat(this.value, 1);
};
const tint = Highcharts.color(t.palette[0]).setOpacity(0.08).get();
const axisText = { color: t.inkSoft, fontSize: "14px" };
const axisTitle = { color: t.inkSoft, fontSize: "16px" };

const xAxes = [];
const yAxes = [];
const series = [];

for (let row = 0; row < n; row++) {
  for (let col = 0; col < n; col++) {
    const colVar = VARIABLES[col];
    const rowVar = VARIABLES[row];
    const colLim = limits[col];
    const rowLim = limits[row];
    const isDiagonal = row === col;
    const isBottomRow = row === n - 1;
    const isLeftCol = col === 0;
    const isHeadlinePair =
      !isDiagonal && ((row === bestPair[0] && col === bestPair[1]) || (row === bestPair[1] && col === bestPair[0]));
    const cell = { left: `${cellStart(col)}%`, top: `${cellStart(row)}%`, width: `${cellPct}%`, height: `${cellPct}%` };

    // `lineWidth` on a multi-axis grid draws the axis line at its "crossing"
    // value on the paired axis, not at this cell's own box edge, so a
    // `plotLines` entry at the axis's own min is the reliable substitute.
    // `tickAmount` would round the extremes to "nice" numbers and desync that
    // plotLine from the true edge; explicit `tickPositions` avoid the rounding.
    const bins = isDiagonal ? histogram(column(colVar), colLim.rawMin, colLim.rawMax, 11) : null;
    const yMin = isDiagonal ? 0 : rowLim.min;
    const yMax = isDiagonal ? Math.max(...bins.map((b) => b.y)) * 1.15 : rowLim.max;

    xAxes.push({
      ...cell,
      // Every axis accumulates offset with siblings on the same side; with 16
      // of them that pushes labels past the chart margin, so pin each flush.
      offset: 0,
      min: colLim.min,
      max: colLim.max,
      startOnTick: false,
      endOnTick: false,
      tickPositions: [colLim.min, (colLim.min + colLim.max) / 2, colLim.max],
      gridLineWidth: 1,
      gridLineColor: t.grid,
      lineWidth: 0,
      tickColor: t.inkSoft,
      plotLines: [{ value: colLim.min, color: t.inkSoft, width: 1, zIndex: 5 }],
      plotBands: isHeadlinePair ? [{ from: colLim.min, to: colLim.max, color: tint, zIndex: 0 }] : undefined,
      // Only the middle tick is labelled: edge labels of neighbouring cells
      // would run into each other along the bottom row.
      labels: {
        enabled: isBottomRow,
        formatter: function () {
          return this.isFirst || this.isLast ? "" : tickFormatter.call(this);
        },
        style: axisText,
      },
      title: isBottomRow ? { text: colVar, style: axisTitle } : { text: null },
    });

    yAxes.push({
      ...cell,
      offset: 0,
      min: yMin,
      max: yMax,
      startOnTick: false,
      endOnTick: false,
      tickPositions: isDiagonal ? [yMin, yMax] : [yMin, (yMin + yMax) / 2, yMax],
      gridLineWidth: 1,
      gridLineColor: t.grid,
      lineWidth: 0,
      tickColor: t.inkSoft,
      plotLines: [{ value: yMin, color: t.inkSoft, width: 1, zIndex: 5 }],
      plotBands: isHeadlinePair ? [{ from: yMin, to: yMax, color: tint, zIndex: 0 }] : undefined,
      labels: { enabled: !isDiagonal && isLeftCol, formatter: tickFormatter, style: axisText },
      // The first row's cell is a histogram without tick labels, so its title
      // sits further in, level with the titles of the rows below.
      title: isLeftCol
        ? { text: rowVar, style: axisTitle, x: isDiagonal ? -43 : 0 }
        : { text: null },
    });

    const idx = row * n + col;
    if (isDiagonal) {
      series.push({
        type: "column",
        name: `${colVar} distribution`,
        data: bins,
        xAxis: idx,
        yAxis: idx,
        color: Highcharts.color(t.ink).setOpacity(0.35).get(),
        borderWidth: 0,
        pointPadding: 0.05,
        groupPadding: 0,
        showInLegend: false,
        enableMouseTracking: false,
      });
    } else {
      groups.forEach((group, gIdx) => {
        const xs = column(colVar, group);
        const ys = column(rowVar, group);
        series.push({
          type: "scatter",
          name: group,
          data: xs.map((x, k) => [x, ys[k]]),
          xAxis: idx,
          yAxis: idx,
          color: t.palette[gIdx],
          marker: isHeadlinePair
            ? { radius: 4.6, symbol: "circle", fillOpacity: 0.8, lineWidth: 0.75, lineColor: t.ink }
            : { radius: 3.6, symbol: "circle", fillOpacity: 0.7, lineWidth: 0 },
          showInLegend: row === 1 && col === 0,
        });
      });
    }
  }
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginLeft: 160,
    marginRight: 40,
    marginTop: 165,
    marginBottom: 130,
  },
  credits: { enabled: false },
  accessibility: { enabled: false },
  colors: t.palette,
  title: {
    text: "scatter-matrix · javascript · highcharts · anyplot.ai",
    align: "left",
    x: 10,
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Rose cultivar bloom measurements · n=${data.length}, colored by ${GROUP.toLowerCase()}`,
    align: "left",
    x: 10,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: {
    align: "right",
    verticalAlign: "top",
    layout: "vertical",
    x: -10,
    y: 100,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 6,
  },
  xAxis: xAxes,
  yAxis: yAxes,
  plotOptions: {
    series: { animation: false },
  },
  tooltip: {
    pointFormat: "{series.name}<br/>x: {point.x:.1f}, y: {point.y:.1f}",
  },
  series,
});
