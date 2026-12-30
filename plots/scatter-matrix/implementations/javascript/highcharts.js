// anyplot.ai
// scatter-matrix: Scatter Plot Matrix
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Seeded generator (mulberry32) so the sample is reproducible
function mulberry32(seed) {
  return function () {
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// Columns: set these to your data's column names
const VARIABLES = ["Bloom Diameter (cm)", "Petal Count", "Stem Length (cm)", "Fragrance Score"]; // role: variable_
const CULTIVAR = "Rose class"; // role: group
const WHOLE = new Set(["Petal Count"]); // counts stay whole numbers
const SCORE = { name: "Fragrance Score", min: 0, max: 10 }; // bounded score

// Data: replace this block with your own records, one object per row.
// Rose measurements: 3 rose classes, 4 traits, 45 specimens each.
const rand = mulberry32(42);
const randNormal = (mean, std) => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
};
const specs = [
  { name: "Hybrid Tea", mean: [11.0, 35, 55, 6.5], std: [1.1, 4, 6, 1.0] },
  { name: "Floribunda", mean: [7.0, 25, 40, 4.5], std: [0.8, 3, 5, 1.1] },
  { name: "Climbing", mean: [8.5, 20, 90, 7.5], std: [0.9, 3, 10, 0.9] },
];
const data = specs.flatMap((s) =>
  Array.from({ length: 45 }, () => {
    const v = s.mean.map((m, i) => randNormal(m, s.std[i]));
    const fixed = VARIABLES.map((name, i) => {
      if (WHOLE.has(name)) return Math.round(v[i]);
      if (name === SCORE.name) return Math.min(SCORE.max, Math.max(SCORE.min, Math.round(v[i] * 10) / 10));
      return v[i];
    });
    return { [CULTIVAR]: s.name, ...Object.fromEntries(VARIABLES.map((name, i) => [name, fixed[i]])) };
  }),
);

// Plot: reads only data and the constants above
const variables = VARIABLES.map((label) => ({ key: label, label }));
const groupNames = [...new Set(data.map((d) => d[CULTIVAR]))];
const cultivars = groupNames.map((name) => {
  const rows = data.filter((d) => d[CULTIVAR] === name);
  const c = { name, data: {}, mean: {} };
  variables.forEach((v) => {
    c.data[v.key] = rows.map((d) => d[v.key]);
    c.mean[v.key] = c.data[v.key].reduce((a, b) => a + b, 0) / rows.length;
  });
  return c;
});

const combined = {};
variables.forEach((v) => {
  combined[v.key] = data.map((d) => d[v.key]);
  const rawMin = Math.min(...combined[v.key]);
  const rawMax = Math.max(...combined[v.key]);
  const pad = (rawMax - rawMin) * 0.08;
  v.rawMin = rawMin;
  v.rawMax = rawMax;
  v.min = rawMin - pad;
  v.max = rawMax + pad;
  // Round tick values inside the padded range: 3 or fewer ticks, a "nice" step.
  const rough = (v.max - v.min) / 3;
  const mag = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((m) => m >= rough);
  v.decimals = step < 1 ? 1 : 0;
  v.valueDecimals = WHOLE.has(v.key) ? 0 : 1;
  v.ticks = [];
  for (let tick = Math.ceil(v.min / step) * step; tick <= v.max; tick += step) v.ticks.push(tick);
});

// Identify the pairwise relationship with the clearest cultivar separation so
// the matrix can give the viewer a "headline" cell to anchor on, rather than
// relying purely on the viewer noticing cluster separation unaided. The score
// is the worst-case (minimum) standardized distance between any two cultivar
// centroids for that variable pair — the pair that maximizes this is the one
// where every cultivar is most confidently distinguishable from every other.
function stdDev(values) {
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  return Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length);
}
function pairSeparation(iKey, jKey) {
  const si = stdDev(combined[iKey]);
  const sj = stdDev(combined[jKey]);
  let minDist = Infinity;
  for (let a = 0; a < cultivars.length; a++) {
    for (let b = a + 1; b < cultivars.length; b++) {
      const dx = (cultivars[a].mean[iKey] - cultivars[b].mean[iKey]) / si;
      const dy = (cultivars[a].mean[jKey] - cultivars[b].mean[jKey]) / sj;
      minDist = Math.min(minDist, Math.hypot(dx, dy));
    }
  }
  return minDist;
}
let bestPair = [0, 1];
let bestScore = -Infinity;
for (let i = 0; i < variables.length; i++) {
  for (let j = i + 1; j < variables.length; j++) {
    const score = pairSeparation(variables[i].key, variables[j].key);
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
    let idx = Math.floor((value - min) / width);
    if (idx >= bins) idx = bins - 1;
    if (idx < 0) idx = 0;
    counts[idx] += 1;
  });
  return counts.map((count, idx) => ({ x: min + width * (idx + 0.5), y: count }));
}

// --- Grid geometry -----------------------------------------------------------
// Highcharts core has no SPLOM series type, so the matrix is built from n*n
// independent xAxis/yAxis pairs positioned as percentages of the plot area —
// one axis pair per cell, aligned min/max down each column and across each
// row. Only the outer edge axes carry tick labels and titles.
const n = variables.length;
const gapPct = 4;
const cellPct = (100 - (n - 1) * gapPct) / n;
const cellStart = (idx) => idx * (cellPct + gapPct);

const xAxes = [];
const yAxes = [];
const series = [];

for (let row = 0; row < n; row++) {
  for (let col = 0; col < n; col++) {
    const colVar = variables[col];
    const rowVar = variables[row];
    const isDiagonal = row === col;
    const isBottomRow = row === n - 1;
    const isLeftCol = col === 0;
    const isHeadlinePair =
      !isDiagonal && ((row === bestPair[0] && col === bestPair[1]) || (row === bestPair[1] && col === bestPair[0]));
    const left = `${cellStart(col)}%`;
    const top = `${cellStart(row)}%`;
    const width = `${cellPct}%`;
    const height = `${cellPct}%`;

    // `lineWidth` on a multi-axis grid like this one draws the axis line at
    // its "crossing" value on the paired axis (often 0), not at this cell's
    // own box edge — a `plotLines` entry at the axis's own min is a reliable
    // substitute since it resolves purely through this axis's own toPixels().
    // `tickAmount` (even with startOnTick/endOnTick disabled) makes Highcharts
    // silently round the rendered extremes to "nice" numbers away from the
    // explicit min/max, which then desyncs that plotLine from the true edge —
    // explicit `tickPositions` sidesteps the rounding entirely.
    const bins = isDiagonal ? histogram(combined[colVar.key], colVar.rawMin, colVar.rawMax, 11) : null;
    const yMin = isDiagonal ? 0 : rowVar.min;
    const yMax = isDiagonal ? Math.max(...bins.map((b) => b.y)) * 1.15 : rowVar.max;
    const xFormatter = function () {
      return Highcharts.numberFormat(this.value, colVar.decimals);
    };
    const yFormatter = function () {
      return Highcharts.numberFormat(this.value, rowVar.decimals);
    };

    xAxes.push({
      left,
      top,
      width,
      height,
      // Every axis defaults to accumulating offset with sibling axes on the
      // same side (as if stacking multiple y-axes outward) — with 16 of them
      // that pushes later cells' labels far past the fixed chart margin.
      // offset: 0 pins each axis's labels flush to its own box instead.
      offset: 0,
      min: colVar.min,
      max: colVar.max,
      startOnTick: false,
      endOnTick: false,
      tickPositions: colVar.ticks,
      gridLineWidth: 1,
      gridLineColor: t.grid,
      lineWidth: 0,
      tickColor: t.inkSoft,
      plotLines: [{ value: colVar.min, color: t.inkSoft, width: 1, zIndex: 5 }],
      // A faint full-height tint on the headline pair's own axis box (each
      // mini-axis renders plotBands within its own left/top/width/height —
      // the same isolation that keeps plotLines confined per cell) spotlights
      // the most cleanly separated relationship without touching the others.
      plotBands: isHeadlinePair
        ? [{ from: colVar.min, to: colVar.max, color: Highcharts.color(t.palette[0]).setOpacity(0.08).get(), zIndex: 0 }]
        : undefined,
      labels: {
        enabled: isBottomRow,
        formatter: xFormatter,
        style: { color: t.inkSoft, fontSize: "14px" },
      },
      title: isBottomRow
        ? { text: colVar.label, style: { color: t.inkSoft, fontSize: "16px" } }
        : { text: null },
    });

    yAxes.push({
      left,
      top,
      width,
      height,
      offset: 0,
      min: yMin,
      max: yMax,
      startOnTick: false,
      endOnTick: false,
      tickPositions: isDiagonal ? [yMin, yMax] : rowVar.ticks,
      gridLineWidth: 1,
      gridLineColor: t.grid,
      lineWidth: 0,
      tickColor: t.inkSoft,
      plotLines: [{ value: yMin, color: t.inkSoft, width: 1, zIndex: 5 }],
      plotBands: isHeadlinePair
        ? [{ from: yMin, to: yMax, color: Highcharts.color(t.palette[0]).setOpacity(0.08).get(), zIndex: 0 }]
        : undefined,
      labels: {
        enabled: !isDiagonal && isLeftCol,
        formatter: yFormatter,
        style: { color: t.inkSoft, fontSize: "14px" },
      },
      title:
        isLeftCol && row > 0
          ? { text: rowVar.label, style: { color: t.inkSoft, fontSize: "16px" } }
          : { text: null },
    });

    const idx = row * n + col;
    if (isDiagonal) {
      series.push({
        type: "column",
        name: `${colVar.label} distribution`,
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
      cultivars.forEach((c, cIdx) => {
        const data = c.data[colVar.key].map((xValue, k) => [xValue, c.data[rowVar.key][k]]);
        series.push({
          type: "scatter",
          name: c.name,
          data,
          xAxis: idx,
          yAxis: idx,
          color: t.palette[cIdx],
          marker: isHeadlinePair
            ? { radius: 4.6, symbol: "circle", fillOpacity: 0.8, lineWidth: 0.75, lineColor: t.ink }
            : { radius: 3.6, symbol: "circle", fillOpacity: 0.7, lineWidth: 0 },
          // One legend entry (first cell) controls the same class in every cell
          ...(row === 1 && col === 0 ? { id: `class-${cIdx}`, showInLegend: true } : { linkedTo: `class-${cIdx}`, showInLegend: false }),
          custom: { xName: colVar.label, yName: rowVar.label, xDec: colVar.valueDecimals, yDec: rowVar.valueDecimals },
        });
      });
    }
  }
}

// The top-left cell is a histogram (counts), so its left edge gets a label-only
// axis over the variable's own range: the top row shows 5 and 10 like the others.
yAxes.push({
  left: `${cellStart(0)}%`,
  top: `${cellStart(0)}%`,
  width: `${cellPct}%`,
  height: `${cellPct}%`,
  offset: 0,
  min: variables[0].min,
  max: variables[0].max,
  startOnTick: false,
  endOnTick: false,
  tickPositions: variables[0].ticks,
  gridLineWidth: 0,
  lineWidth: 0,
  tickColor: t.inkSoft,
  labels: {
    formatter: function () {
      return Highcharts.numberFormat(this.value, variables[0].decimals);
    },
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  title: { text: variables[0].label, style: { color: t.inkSoft, fontSize: "16px" } },
});

// --- Chart ---------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginLeft: 150,
    marginRight: 40,
    marginTop: 165,
    marginBottom: 130,
  },
  credits: { enabled: false },
  accessibility: { enabled: false },
  title: {
    text: "scatter-matrix · javascript · highcharts · anyplot.ai",
    align: "left",
    x: 10,
    style: { color: t.ink, fontSize: "26px", fontWeight: "600" },
  },
  subtitle: {
    text: `Rose bloom measurements · n=${data.length}, colored by rose class`,
    align: "left",
    x: 10,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: {
    align: "right",
    verticalAlign: "top",
    layout: "horizontal",
    floating: true,
    x: -10,
    y: 95,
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
    pointFormatter: function () {
      const c = this.series.options.custom;
      return `${this.series.name}<br/>${c.xName}: ${Highcharts.numberFormat(this.x, c.xDec)}<br/>${c.yName}: ${Highcharts.numberFormat(this.y, c.yDec)}`;
    },
  },
  series,
});
