// anyplot.ai
// heatmap-annotated: Annotated Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ROW = 'Row indicator'; // role: y
const COLUMN = 'Column indicator'; // role: x
const CORRELATION = 'Correlation (r)'; // role: value

// Data: replace this block with your own records, one object per matrix cell
// Pairwise correlation matrix across macroeconomic indicators (symmetric, diagonal = 1.00)
const INDICATORS = [
  'Inflation', 'Unemployment', 'Interest Rate', 'GDP Growth',
  'Consumer Conf.', 'Stock Index', 'Housing Starts',
];
const MATRIX = [
  [ 1.00, -0.32,  0.68, -0.41, -0.55, -0.38, -0.29],
  [-0.32,  1.00, -0.24, -0.71, -0.62, -0.58, -0.66],
  [ 0.68, -0.24,  1.00, -0.19, -0.35, -0.44, -0.52],
  [-0.41, -0.71, -0.19,  1.00,  0.74,  0.69,  0.61],
  [-0.55, -0.62, -0.35,  0.74,  1.00,  0.72,  0.58],
  [-0.38, -0.58, -0.44,  0.69,  0.72,  1.00,  0.49],
  [-0.29, -0.66, -0.52,  0.61,  0.58,  0.49,  1.00],
];
const data = INDICATORS.flatMap((rowName, i) =>
  INDICATORS.map((colName, j) => ({ [ROW]: rowName, [COLUMN]: colName, [CORRELATION]: MATRIX[i][j] }))
);

// Plot: reads only data and the constants above
const LABELS = [...new Set(data.map((d) => d[ROW]))];
const N = LABELS.length;
const CORR = LABELS.map((rowName) =>
  LABELS.map((colName) => data.find((d) => d[ROW] === rowName && d[COLUMN] === colName)?.[CORRELATION] ?? null)
);

// Focal points: the strongest positive and negative off-diagonal pair
const offDiagonal = data.filter((d) => d[ROW] !== d[COLUMN] && d[CORRELATION] != null);
const STRONGEST_POS = offDiagonal.reduce((a, b) => (b[CORRELATION] > a[CORRELATION] ? b : a));
const STRONGEST_NEG = offDiagonal.reduce((a, b) => (b[CORRELATION] < a[CORRELATION] ? b : a));
const isFocal = (d) =>
  [STRONGEST_POS, STRONGEST_NEG].some(
    (p) =>
      (d[ROW] === p[ROW] && d[COLUMN] === p[COLUMN]) || (d[ROW] === p[COLUMN] && d[COLUMN] === p[ROW])
  );

// Cell text switches between dark and light with the cell's lightness
function textColorFor(hex) {
  const lin = (i) => {
    const v = parseInt(hex.slice(i, i + 2), 16) / 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  const L = 0.2126 * lin(1) + 0.7152 * lin(3) + 0.0722 * lin(5);
  return L > 0.18 ? '#1A1A17' : '#F0EFE8';
}

// Diverging Imprint stops (red -1, page-bg midpoint 0, blue +1) for the cell fill
const STOPS = t.divFields;
function fillAt(value) {
  const v = Math.max(-1, Math.min(1, value));
  const f = (v + 1) / 2;
  const k = f <= STOPS[1][0] ? 0 : 1;
  const [p0, h0] = STOPS[k];
  const [p1, h1] = STOPS[k + 1];
  const u = (f - p0) / (p1 - p0);
  const ch = (i) => Math.round(parseInt(h0.slice(i, i + 2), 16) * (1 - u) + parseInt(h1.slice(i, i + 2), 16) * u);
  return '#' + [1, 3, 5].map((i) => ch(i).toString(16).padStart(2, '0')).join('');
}

const TITLE_TEXT = 'Macroeconomic Indicator Correlations · heatmap-annotated · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

const MARGIN = { top: 130, right: 130, bottom: 190, left: 180 };
const CELL = Math.min(
  (window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right) / N,
  (window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom) / N
);

// A marker symbol that fills its whole w x h box, so a point is one heatmap cell
Highcharts.SVGRenderer.prototype.symbols.cell = (x, y, w, h) => ['M', x, y, 'L', x + w, y, 'L', x + w, y + h, 'L', x, y + h, 'Z'];

const fmtPair = (p) => `${p[ROW]} ↔ ${p[COLUMN]}`;
const fmtVal = (v) => `${v >= 0 ? '+' : ''}${v.toFixed(2)}`;
const CAPTION =
  `Strongest link: ${fmtPair(STRONGEST_POS)} (${fmtVal(STRONGEST_POS[CORRELATION])})   ·   ` +
  `Sharpest divide: ${fmtPair(STRONGEST_NEG)} (${fmtVal(STRONGEST_NEG[CORRELATION])})`;

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    type: 'scatter',
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
    events: {
      // Colorbar: one gradient rect from the diverging stops, +1 on top
      load() {
        const r = this.renderer;
        const x = this.plotLeft + this.plotWidth + 28;
        const stops = STOPS.slice().reverse().map(([p, c]) => [1 - p, c]);
        r.rect(x, this.plotTop, 18, this.plotHeight)
          .attr({
            fill: { linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 }, stops },
            stroke: t.inkSoft,
            'stroke-width': 1,
            zIndex: 5,
          })
          .add();
        [[1, 0], [0, 0.5], [-1, 1]].forEach(([v, f]) => {
          r.text(String(v), x + 26, this.plotTop + f * this.plotHeight + 5)
            .css({ color: t.inkSoft, fontSize: '13px' })
            .attr({ zIndex: 5 })
            .add();
        });
        r.text(CORRELATION, x + 9, this.plotTop - 12)
          .css({ color: t.inkSoft, fontSize: '13px' })
          .attr({ align: 'center', zIndex: 5 })
          .add();
      },
    },
  },
  credits: { enabled: false },
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' },
  },
  subtitle: {
    text: `Pairwise Pearson correlation across ${N} quarterly macroeconomic indicators<br/>` +
      `<span style="font-size:13px">${CAPTION}</span>`,
    useHTML: false,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: {
    categories: LABELS,
    min: 0,
    max: N - 1,
    tickPositions: LABELS.map((_, i) => i),
    minPadding: 0,
    maxPadding: 0,
    tickWidth: 0,
    lineWidth: 0,
    startOnTick: false,
    endOnTick: false,
    labels: { rotation: -40, align: 'right', style: { color: t.inkSoft, fontSize: '14px' } },
  },
  yAxis: {
    categories: LABELS,
    reversed: true,
    min: 0,
    max: N - 1,
    tickPositions: LABELS.map((_, i) => i),
    minPadding: 0,
    maxPadding: 0,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineWidth: 0,
    title: { text: null },
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
  },
  series: [false, true].map((focal) => ({
    type: 'scatter',
    name: CORRELATION,
    showInLegend: false,
    enableMouseTracking: false,
    zIndex: focal ? 2 : 1,
    data: data
      .filter((d) => d[CORRELATION] != null && isFocal(d) === focal)
      .map((d) => {
        const fill = fillAt(d[CORRELATION]);
        return {
          x: LABELS.indexOf(d[COLUMN]),
          y: LABELS.indexOf(d[ROW]),
          marker: {
            symbol: 'cell',
            radius: (CELL - 2) / 2,
            fillColor: fill,
            lineWidth: focal ? 3 : 0,
            lineColor: t.amber,
          },
          dataLabels: {
            enabled: true,
            verticalAlign: 'middle',
            y: 0,
            format: d[CORRELATION].toFixed(2),
            style: { color: textColorFor(fill), fontSize: '18px', fontWeight: '600', textOutline: 'none' },
          },
        };
      }),
  })),
});
