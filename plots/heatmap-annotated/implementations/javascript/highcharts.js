// anyplot.ai
// heatmap-annotated: Annotated Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05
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

// Surface the single strongest off-diagonal pair in each direction, so the
// reader has a focal point beyond raw color scanning.
function strongestPair(matrix, n, wantMax) {
  let best = null;
  let pair = null;
  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      const v = matrix[i][j];
      if (v != null && (best === null || (wantMax ? v > best : v < best))) {
        best = v;
        pair = [i, j];
      }
    }
  }
  return pair ? { value: best, pair } : null;
}

const STRONGEST_POS = strongestPair(CORR, N, true);
const STRONGEST_NEG = strongestPair(CORR, N, false);

// Color: the diverging Imprint stops (red -1, page-bg midpoint 0, blue +1)
function hexToRgb(hex) {
  return [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];
}

const DIV_LOW = hexToRgb(t.divFields[0][1]);   // negative correlation
const DIV_MID = hexToRgb(t.divFields[1][1]);   // page bg — zero correlation (theme-adaptive)
const DIV_HIGH = hexToRgb(t.divFields[2][1]);  // positive correlation

function lerp(a, b, f) {
  return a + (b - a) * f;
}

function colorAt(value) {
  const v = Math.max(-1, Math.min(1, value));
  const a = v <= 0 ? DIV_LOW : DIV_MID;
  const b = v <= 0 ? DIV_MID : DIV_HIGH;
  const f = v <= 0 ? v + 1 : v;
  return [
    Math.round(lerp(a[0], b[0], f)),
    Math.round(lerp(a[1], b[1], f)),
    Math.round(lerp(a[2], b[2], f)),
  ];
}

function cellBg(value) {
  const [r, g, b] = colorAt(value);
  return `rgb(${r},${g},${b})`;
}

// Relative luminance — pick text color for maximum contrast against the fill
function textColorFor(value) {
  const [r, g, b] = colorAt(value);
  const lin = (c) => {
    const v = c / 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  const L = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  return L > 0.4 ? '#1A1A17' : '#F0EFE8';
}

// --- Title (fontsize scaled off the 67-char baseline) ----------------------
const TITLE_TEXT = 'Macroeconomic Indicator Correlations · heatmap-annotated · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

const drawn = [];

function clearDrawn() {
  drawn.forEach((el) => {
    try { el.destroy(); } catch (_err) { /* already gone */ }
  });
  drawn.length = 0;
}

function drawAll() {
  const ch = this;
  clearDrawn();
  const r = ch.renderer;

  const cW = ch.plotWidth / N;
  const cH = ch.plotHeight / N;

  // Cells + value annotations
  for (let row = 0; row < N; row++) {
    for (let col = 0; col < N; col++) {
      const value = CORR[row][col];
      if (value == null) continue;
      const x = ch.plotLeft + col * cW;
      const y = ch.plotTop + row * cH;

      drawn.push(
        r.rect(x + 1, y + 1, cW - 2, cH - 2, 3)
          .attr({ fill: cellBg(value), zIndex: 2 })
          .add()
      );

      drawn.push(
        r.text(value.toFixed(2), x + cW / 2, y + cH / 2 + 6)
          .attr({ align: 'center', zIndex: 3 })
          .css({ color: textColorFor(value), fontSize: '18px', fontWeight: '600' })
          .add()
      );
    }
  }

  // Highlight the strongest positive and negative pair (both symmetric cells)
  // with an amber focal outline — a storytelling device beyond raw color.
  function outlineCell(row, col) {
    const x = ch.plotLeft + col * cW;
    const y = ch.plotTop + row * cH;
    drawn.push(
      r.rect(x + 1, y + 1, cW - 2, cH - 2, 3)
        .attr({ fill: 'none', stroke: t.amber, 'stroke-width': 3, zIndex: 2.5 })
        .add()
    );
  }
  [STRONGEST_POS, STRONGEST_NEG].filter(Boolean).forEach(({ pair: [i, j] }) => {
    outlineCell(i, j);
    outlineCell(j, i);
  });

  // Caption calling out the two highlighted pairs by name and value.
  const fmtPair = (p) => `${LABELS[p.pair[0]]} ↔ ${LABELS[p.pair[1]]}`;
  const fmtVal = (v) => `${v >= 0 ? '+' : ''}${v.toFixed(2)}`;
  const caption = [
    STRONGEST_POS && `Strongest link: ${fmtPair(STRONGEST_POS)} (${fmtVal(STRONGEST_POS.value)})`,
    STRONGEST_NEG && `Sharpest divide: ${fmtPair(STRONGEST_NEG)} (${fmtVal(STRONGEST_NEG.value)})`,
  ].filter(Boolean).join('   ·   ');
  drawn.push(
    r.text(caption, ch.plotLeft + ch.plotWidth / 2, ch.plotTop - 14)
      .attr({ align: 'center', zIndex: 3 })
      .css({ color: t.inkSoft, fontSize: '13px', fontWeight: '500' })
      .add()
  );

  // Column labels (bottom, rotated for readability)
  LABELS.forEach((lbl, col) => {
    const cx = ch.plotLeft + (col + 0.5) * cW;
    drawn.push(
      r.text(lbl, cx, ch.plotTop + ch.plotHeight + 14)
        .attr({ align: 'right', rotation: -40, zIndex: 3 })
        .css({ color: t.inkSoft, fontSize: '14px' })
        .add()
    );
  });

  // Row labels (left, right-aligned)
  LABELS.forEach((lbl, row) => {
    const cy = ch.plotTop + (row + 0.5) * cH + 5;
    drawn.push(
      r.text(lbl, ch.plotLeft - 12, cy)
        .attr({ align: 'right', zIndex: 3 })
        .css({ color: t.inkSoft, fontSize: '14px' })
        .add()
    );
  });

  // Diverging colorbar (right of plot area) — top = +1 (blue), bottom = -1 (red)
  const barX = ch.plotLeft + ch.plotWidth + 26;
  const barW = 16;
  const nSeg = 40;
  const segH = ch.plotHeight / nSeg;

  for (let i = 0; i < nSeg; i++) {
    const value = 1 - (2 * i) / (nSeg - 1);
    drawn.push(
      r.rect(barX, ch.plotTop + i * segH, barW, segH + 0.5)
        .attr({ fill: cellBg(value), zIndex: 3 })
        .add()
    );
  }

  drawn.push(
    r.rect(barX, ch.plotTop, barW, ch.plotHeight)
      .attr({ fill: 'none', stroke: t.inkSoft, 'stroke-width': 1, zIndex: 4 })
      .add()
  );

  [[1, 0], [0, 0.5], [-1, 1]].forEach(([value, frac]) => {
    drawn.push(
      r.text(value.toFixed(0), barX + barW + 6, ch.plotTop + frac * ch.plotHeight + 4)
        .attr({ align: 'left', zIndex: 4 })
        .css({ color: t.inkSoft, fontSize: '13px' })
        .add()
    );
  });

  drawn.push(
    r.text(CORRELATION, barX + barW / 2, ch.plotTop - 10)
      .attr({ align: 'center', zIndex: 4 })
      .css({ color: t.inkSoft, fontSize: '13px' })
      .add()
  );
}

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [152, 150, 210, 190],
    events: { load: drawAll, redraw: drawAll },
  },
  credits: { enabled: false },
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' },
  },
  subtitle: {
    text: `Pairwise Pearson correlation across ${N} quarterly macroeconomic indicators`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: { visible: false },
  yAxis: { visible: false, gridLineWidth: 0 },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});
