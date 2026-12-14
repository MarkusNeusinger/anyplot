// anyplot.ai
// confusion-matrix: Confusion Matrix Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-04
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

// Hover marker radius from the known square mount (grid cell size).
const MARKER_RADIUS = Math.min(window.ANYPLOT_SIZE.width, window.ANYPLOT_SIZE.height) / N / 2 - 4;

// The core bundle has no heatmap module, so the grid is drawn cell by cell with the
// SVG renderer over a native categorical axis pair (tick labels and axis titles).
const drawn = [];
function drawAll() {
  const chart = this;
  drawn.forEach((el) => el.destroy());
  drawn.length = 0;
  const r = chart.renderer;
  const cellW = chart.plotWidth / N;
  const cellH = chart.plotHeight / N;

  counts.forEach((row, i) =>
    row.forEach((n, j) => {
      const f = recall(i, j);
      const onDiagonal = i === j;
      const x = chart.plotLeft + j * cellW;
      const y = chart.plotTop + i * cellH;
      const textColor = cellTextColor(f);
      drawn.push(
        r
          .rect(x + 2, y + 2, cellW - 4, cellH - 4, 4)
          .attr({
            fill: cellFill(f),
            stroke: onDiagonal ? t.ink : 'none',
            'stroke-width': onDiagonal ? 3 : 0,
            zIndex: 2,
          })
          .add(),
        r
          .text(String(n), x + cellW / 2, y + cellH / 2 - 2)
          .attr({ align: 'center', zIndex: 3 })
          .css({ color: textColor, fontSize: '20px', fontWeight: onDiagonal ? '700' : '600' })
          .add(),
        r
          .text(`${(f * 100).toFixed(1)}%`, x + cellW / 2, y + cellH / 2 + 20)
          .attr({ align: 'center', zIndex: 3 })
          .css({ color: textColor, fontSize: '13px' })
          .add()
      );
    })
  );

  // Vertical recall colorbar, docked in the right margin.
  const barWidth = 26;
  const barLeft = chart.plotLeft + chart.plotWidth + 55;
  const barTop = chart.plotTop + chart.plotHeight * 0.15;
  const barHeight = chart.plotHeight * 0.7;
  drawn.push(
    r
      .rect(barLeft, barTop, barWidth, barHeight)
      .attr({
        fill: {
          linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 },
          stops: t.seqFields.map(([p, hex]) => [p, hex]),
        },
        stroke: t.inkSoft,
        'stroke-width': 1,
        zIndex: 2,
      })
      .add(),
    r
      .text('Recall (row %)', barLeft + barWidth / 2, barTop - 16)
      .attr({ align: 'center', zIndex: 2 })
      .css({ color: t.inkSoft, fontSize: '14px', fontWeight: '500' })
      .add()
  );
  [0, 0.5, 1].forEach((frac) =>
    drawn.push(
      r
        .text(`${Math.round(frac * 100)}%`, barLeft + barWidth + 10, barTop + (1 - frac) * barHeight + 5)
        .attr({ align: 'left', zIndex: 2 })
        .css({ color: t.inkSoft, fontSize: '13px' })
        .add()
    )
  );
}

// Invisible scatter layer aligned to each cell so hovering gives a real Highcharts tooltip.
const cellPoints = counts.flatMap((row, i) =>
  row.map((n, j) => ({
    x: j,
    y: i,
    count: n,
    recallPct: recall(i, j) * 100,
    trueLabel: classes[i],
    predictedLabel: classes[j],
  }))
);

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [130, 170, 110, 150],
    events: { load: drawAll, redraw: drawAll },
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
  xAxis: {
    categories: classes,
    lineColor: t.inkSoft,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
    title: { text: PREDICTED_LABEL, style: { color: t.inkSoft, fontSize: '16px' } },
  },
  yAxis: {
    categories: classes,
    reversed: true,
    lineColor: t.inkSoft,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
    title: { text: TRUE_LABEL, style: { color: t.inkSoft, fontSize: '16px' } },
  },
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
    series: { animation: false },
    scatter: {
      stickyTracking: false,
      marker: {
        symbol: 'square',
        radius: MARKER_RADIUS,
        fillColor: 'rgba(0,0,0,0.001)',
        lineWidth: 0,
        states: { hover: { enabled: false } },
      },
    },
  },
  series: [{ type: 'scatter', name: 'Confusion cell', data: cellPoints }],
});
