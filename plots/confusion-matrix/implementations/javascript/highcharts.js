// anyplot.ai
// confusion-matrix: Confusion Matrix Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TRUE_LABEL = 'True Label'; // role: true_labels
const PREDICTED_LABEL = 'Predicted Label'; // role: predicted_labels

// Data: replace this block with your own records, one object per classified sample.
// Camera-trap species classifier; the mix-ups read like real ones: Fox/Raccoon
// (similar size, both nocturnal) and Rabbit/Squirrel (small, fast, easy to blur).
const species = ['Deer', 'Fox', 'Rabbit', 'Raccoon', 'Squirrel'];
const tally = [
  [180, 2, 0, 1, 0],
  [3, 142, 1, 18, 2],
  [0, 2, 156, 1, 25],
  [1, 21, 2, 138, 3],
  [0, 1, 19, 2, 149],
];
const data = tally.flatMap((row, i) =>
  row.flatMap((n, j) => Array.from({ length: n }, () => ({ [TRUE_LABEL]: species[i], [PREDICTED_LABEL]: species[j] })))
);

// Plot: reads only data and the constants above
const classes = [...new Set(data.map((d) => d[TRUE_LABEL]))];
const N = classes.length;
const counts = classes.map((a) =>
  classes.map((b) => data.filter((d) => d[TRUE_LABEL] === a && d[PREDICTED_LABEL] === b).length)
);
const rowTotals = counts.map((row) => row.reduce((sum, v) => sum + v, 0));
// Row-normalized recall drives the cell color and the percentage, so classes
// with more test samples do not dominate the ramp.
const recall = (row, col) => counts[row][col] / rowTotals[row];

// Imprint sequential ramp for filled cells: piecewise-linear over the theme's stops.
const hexToRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
function cellRgb(f) {
  const stops = t.seqFields;
  const hi = Math.max(1, stops.findIndex((s) => s[0] >= f));
  const [p0, c0] = [stops[hi - 1][0], hexToRgb(stops[hi - 1][1])];
  const [p1, c1] = [stops[hi][0], hexToRgb(stops[hi][1])];
  const u = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  return c0.map((v, i) => Math.round(v + (c1[i] - v) * u));
}
const cellFill = (f) => `rgb(${cellRgb(f).join(',')})`;

// WCAG relative luminance picks ink-on-fill or paper-on-fill, whichever contrasts more.
function cellTextColor(f) {
  const lin = (c) => ((c / 255) <= 0.03928 ? c / 255 / 12.92 : Math.pow((c / 255 + 0.055) / 1.055, 2.4));
  const [r, g, b] = cellRgb(f).map(lin);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.4 ? '#1A1A17' : '#F0EFE8';
}

// Title fontsize scaled off the 67-char baseline so the long title fits the square canvas.
const TITLE_TEXT = 'Camera-Trap Species ID · confusion-matrix · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// Square plot area: side from the mount width, the bottom margin takes the remaining height.
const MARGIN = { top: 150, right: 170, left: 150 };
const SIDE = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
MARGIN.bottom = window.ANYPLOT_SIZE.height - MARGIN.top - SIDE;
const CELL = SIDE / N;
const GUTTER = 4;

// One scatter point per cell: a square marker filled from the ramp, the count and the
// row-normalized percentage as its data label, the diagonal outlined in ink.
const cellPoints = counts.flatMap((row, i) =>
  row.map((n, j) => ({
    x: j,
    y: i,
    color: cellFill(recall(i, j)),
    marker: {
      lineWidth: i === j ? 3 : 0,
      lineColor: t.ink,
    },
    dataLabels: {
      style: { color: cellTextColor(recall(i, j)) },
      formatter: () =>
        `<span style="font-size:20px;font-weight:${i === j ? 700 : 600}">${n}</span><br/>` +
        `<span style="font-size:13px;font-weight:400">${(recall(i, j) * 100).toFixed(1)}%</span>`,
    },
    count: n,
    recallPct: recall(i, j) * 100,
    trueLabel: classes[i],
    predictedLabel: classes[j],
  }))
);

// Colorbar: a second axis pair docked in the right margin, with one thin square-marker
// point per recall step coloured from the same ramp.
const BAR_STEPS = 64;
const barPoints = Array.from({ length: BAR_STEPS }, (_, k) => ({
  x: 0,
  y: k / (BAR_STEPS - 1),
  color: cellFill(k / (BAR_STEPS - 1)),
}));
const BAR_HEIGHT = CELL * N * 0.7;
// Marker symbol for the colorbar: a 26 px wide slice one ramp step tall, centred on its point.
Highcharts.SVGRenderer.prototype.symbols.barstep = (x, y, w, h) => [
  ['M', x, y + h / 2 - BAR_HEIGHT / BAR_STEPS / 2 - 0.5],
  ['L', x + w, y + h / 2 - BAR_HEIGHT / BAR_STEPS / 2 - 0.5],
  ['L', x + w, y + h / 2 + BAR_HEIGHT / BAR_STEPS / 2 + 0.5],
  ['L', x, y + h / 2 + BAR_HEIGHT / BAR_STEPS / 2 + 0.5],
  ['Z'],
];

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' },
  },
  subtitle: {
    text: 'Wildlife camera-trap classifier — cell color and % show row-normalized recall',
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: [
    {
      tickInterval: 1,
      minPadding: 0,
      maxPadding: 0,
      min: -0.5,
      max: N - 0.5,
      startOnTick: false,
      endOnTick: false,
      lineColor: t.inkSoft,
      tickLength: 0,
      gridLineWidth: 0,
      labels: { formatter: function () { return classes[this.value]; }, style: { color: t.inkSoft, fontSize: '14px' } },
      title: { text: PREDICTED_LABEL, style: { color: t.inkSoft, fontSize: '16px' } },
    },
    { visible: false, min: -0.5, max: 0.5, left: MARGIN.left + CELL * N + 55, width: 26 },
  ],
  yAxis: [
    {
      tickInterval: 1,
      minPadding: 0,
      maxPadding: 0,
      reversed: true,
      min: -0.5,
      max: N - 0.5,
      startOnTick: false,
      endOnTick: false,
      lineColor: t.inkSoft,
      tickLength: 0,
      gridLineWidth: 0,
      labels: { formatter: function () { return classes[this.value]; }, style: { color: t.inkSoft, fontSize: '14px' } },
      title: { text: TRUE_LABEL, style: { color: t.inkSoft, fontSize: '16px' } },
    },
    {
      min: -0.5 / BAR_STEPS,
      max: 1 + 0.5 / BAR_STEPS,
      startOnTick: false,
      endOnTick: false,
      tickPositions: [0, 0.5, 1],
      top: MARGIN.top + CELL * N * 0.15,
      height: BAR_HEIGHT,
      gridLineWidth: 0,
      lineWidth: 0,
      opposite: true,
      tickLength: 0,
      labels: {
        x: 12,
        formatter: function () {
          return `${Math.round(this.value * 100)}%`;
        },
        style: { color: t.inkSoft, fontSize: '13px' },
      },
      title: {
        text: 'Recall (row %)',
        align: 'high',
        rotation: 0,
        y: -20,
        x: -10,
        style: { color: t.inkSoft, fontSize: '14px', fontWeight: '500' },
      },
    },
  ],
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '13px' },
    formatter: function () {
      const p = this.point;
      return (
        `<b>True: ${p.trueLabel}</b> · Predicted: ${p.predictedLabel}<br/>` +
        `${p.count} samples (${p.recallPct.toFixed(1)}% of true ${p.trueLabel})`
      );
    },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
    scatter: {
      marker: { symbol: 'square', radius: (CELL - GUTTER) / 2 },
      dataLabels: { enabled: true, useHTML: true, inside: true, verticalAlign: 'middle', align: 'center', y: 0, padding: 0, style: { textOutline: 'none' } },
    },
  },
  series: [
    { type: 'scatter', name: 'Confusion cell', data: cellPoints },
    {
      type: 'scatter',
      name: 'Recall scale',
      xAxis: 1,
      yAxis: 1,
      enableMouseTracking: false,
      data: barPoints,
      marker: { symbol: 'barstep', radius: 13, lineWidth: 0 },
      dataLabels: { enabled: false },
    },
  ],
});
