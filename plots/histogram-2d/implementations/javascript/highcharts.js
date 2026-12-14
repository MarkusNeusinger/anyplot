// anyplot.ai
// histogram-2d: 2D Histogram Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Seeded generator: the browser has no seeded RNG
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const ASSET_A = 'Asset A Daily Return (%)'; // role: x
const ASSET_B = 'Asset B Daily Return (%)'; // role: y

// Data: correlated daily returns of two assets, one object per day
const rand = makeLcg(42);
const data = Array.from({ length: 4000 }, () => {
  const z1 = Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-12))) * Math.cos(2 * Math.PI * rand());
  const z2 = Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-12))) * Math.cos(2 * Math.PI * rand());
  const sigma = 2.6; // percent
  const rho = 0.65;
  return {
    [ASSET_A]: +(z1 * sigma).toFixed(3),
    [ASSET_B]: +((rho * z1 + Math.sqrt(1 - rho * rho) * z2) * sigma).toFixed(3),
  };
});

// Plot: reads only data and the constants above
const N_BINS = 26;
const xs = data.map((d) => d[ASSET_A]).filter((v) => v != null);
const ys = data.map((d) => d[ASSET_B]).filter((v) => v != null);
const nPoints = Math.min(xs.length, ys.length);
const extent = Math.max(5, Math.ceil(Math.max(...xs.map(Math.abs), ...ys.map(Math.abs)) / 5) * 5);
const rangeMin = -extent;
const rangeMax = extent;
const binWidth = (rangeMax - rangeMin) / N_BINS;

const counts = Array.from({ length: N_BINS }, () => new Array(N_BINS).fill(0));
for (const d of data) {
  if (d[ASSET_A] == null || d[ASSET_B] == null) continue;
  const ix = Math.min(Math.max(Math.floor((d[ASSET_A] - rangeMin) / binWidth), 0), N_BINS - 1);
  const iy = Math.min(Math.max(Math.floor((d[ASSET_B] - rangeMin) / binWidth), 0), N_BINS - 1);
  counts[iy][ix] += 1;
}
const maxCount = Math.max(1, ...counts.flat());

// Density → Imprint sequential "fields" ramp, log-scaled because density is skewed
function rampColor(stops, ratio) {
  const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  let k = 1;
  while (k < stops.length - 1 && ratio > stops[k][0]) k++;
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const f = Math.min(Math.max((ratio - p0) / (p1 - p0), 0), 1);
  const a = hex(c0);
  const b = hex(c1);
  return '#' + a.map((v, i) => Math.round(v + (b[i] - v) * f).toString(16).padStart(2, '0')).join('');
}

const seriesData = [];
counts.forEach((row, iy) => {
  row.forEach((count, ix) => {
    if (count === 0) return;
    seriesData.push({
      x: rangeMin + (ix + 0.5) * binWidth,
      y: rangeMin + (iy + 0.5) * binWidth,
      count,
      color: rampColor(t.seqFields, Math.log1p(count) / Math.log1p(maxCount)),
    });
  });
});

// Explicit margins so the square bin markers can be sized exactly
const MARGIN = { top: 120, right: 190, bottom: 110, left: 120 };
const plotWidth = size.width - MARGIN.left - MARGIN.right;
const plotHeight = size.height - MARGIN.top - MARGIN.bottom;
const markerRadius =
  (binWidth * Math.min(plotWidth, plotHeight)) / (rangeMax - rangeMin) / 2 + 0.8;

// Custom colorbar on the core SVGRenderer (no colorAxis module is loaded).
// Bar position is linear in log1p(count), matching the bin colors; ticks sit at
// their real log-spaced counts.
function drawColorbar(chart) {
  const barWidth = 26;
  const barX = chart.plotLeft + chart.plotWidth + 30;
  const barY = chart.plotTop;
  const barHeight = chart.plotHeight;
  const denom = Math.log1p(maxCount);

  chart.renderer
    .rect(barX, barY, barWidth, barHeight)
    .attr({
      fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqFields },
      stroke: t.inkSoft,
      'stroke-width': 1,
    })
    .add();
  chart.renderer
    .text('Count (log scale)', barX, barY - 14)
    .css({ color: t.inkSoft, fontSize: '14px' })
    .add();

  let prevY = null;
  for (const r of [0, 1 / 3, 2 / 3, 1]) {
    const value = Math.max(1, Math.round(Math.expm1(r * denom)));
    const y = barY + barHeight * (1 - Math.log1p(value) / denom);
    if (prevY !== null && Math.abs(y - prevY) < 16) continue;
    prevY = y;
    chart.renderer
      .path(['M', barX + barWidth, y, 'L', barX + barWidth + 6, y])
      .attr({ stroke: t.inkSoft, 'stroke-width': 1 })
      .add();
    chart.renderer
      .text(String(value), barX + barWidth + 9, y + 4)
      .css({ color: t.inkSoft, fontSize: '12px' })
      .add();
  }
}

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    type: 'scatter',
    backgroundColor: 'transparent',
    animation: false,
    spacing: [28, 0, 0, 0],
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
    style: { fontFamily: 'inherit' },
    events: { load: function () { drawColorbar(this); } },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: 'histogram-2d · javascript · highcharts · anyplot.ai',
    style: { color: t.ink, fontSize: '22px', fontWeight: '600' },
  },
  subtitle: {
    text: `Simulated daily returns · n = ${nPoints.toLocaleString('en-US')}`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: {
    min: rangeMin,
    max: rangeMax,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 5,
    title: { text: ASSET_A, style: { color: t.inkSoft, fontSize: '16px' } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  yAxis: {
    min: rangeMin,
    max: rangeMax,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 5,
    title: { text: ASSET_B, style: { color: t.inkSoft, fontSize: '16px' } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: '14px' },
    formatter: function () {
      return `Asset A: ${this.x.toFixed(1)}%<br/>Asset B: ${this.y.toFixed(1)}%<br/>Count: ${this.point.count}`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: { marker: { symbol: 'square', radius: markerRadius, lineWidth: 0 } },
  },
  series: [{ name: 'Bin count', data: seriesData }],
});
