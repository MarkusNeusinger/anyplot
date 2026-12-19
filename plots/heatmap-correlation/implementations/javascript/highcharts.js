// anyplot.ai
// heatmap-correlation: Correlation Matrix Heatmap
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-18
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names (one numeric column per variable)
const VARIABLES = ['Temperature', 'Humidity', 'CO₂ Level', 'PM2.5', 'Noise Level', 'Wind Speed']; // role: variable_

// Seeded generator: the browser has no seeded RNG
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

// Data: outdoor air-quality sensors, one row per hourly observation
const rand = makeLcg(42);
const gauss = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
const data = Array.from({ length: 200 }, () => {
  const traffic = gauss();
  const weather = gauss();
  const co2 = 0.85 * traffic + 0.35 * gauss();
  const values = [
    18 + 5 * (0.9 * weather + 0.45 * gauss()),
    60 - 12 * (0.65 * weather + 0.75 * gauss()),
    420 + 60 * co2,
    14 + 6 * (0.75 * traffic - 0.35 * weather + 0.5 * gauss()),
    55 + 7 * (0.7 * co2 + 0.15 * weather + 0.65 * gauss()),
    12 - 3 * (0.15 * traffic + 0.6 * weather - 0.75 * gauss()),
  ];
  return Object.fromEntries(VARIABLES.map((name, i) => [name, values[i]]));
});

// Plot: Pearson correlations computed from the observations
const variables = VARIABLES;
const N = variables.length;
const columns = variables.map((v) => data.map((d) => d[v]));

function pearson(x, y) {
  const mx = x.reduce((a, b) => a + b, 0) / x.length;
  const my = y.reduce((a, b) => a + b, 0) / y.length;
  let sxy = 0;
  let sxx = 0;
  let syy = 0;
  x.forEach((xi, i) => {
    sxy += (xi - mx) * (y[i] - my);
    sxx += (xi - mx) ** 2;
    syy += (y[i] - my) ** 2;
  });
  return sxy / Math.sqrt(sxx * syy);
}

// Imprint diverging fields ramp, interpolated between its stops (-1 .. +1)
const stops = t.divFields.map(([pos, hex]) => [pos, [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))]);
function rampRgb(value) {
  const pos = (value + 1) / 2;
  const k = Math.max(stops.findIndex(([p]) => p >= pos), 1);
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const f = (pos - p0) / (p1 - p0);
  return c0.map((c, i) => Math.round(c + (c1[i] - c) * f));
}
const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`;

// Text color with the higher WCAG contrast against the cell fill
function luminance(c) {
  const [r, g, b] = c.map((v) => {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
const DARK_TEXT = [26, 26, 23];
const LIGHT_TEXT = [240, 239, 232];
function textFor(fill) {
  const l = luminance(fill);
  const contrast = (c) => (Math.max(l, luminance(c)) + 0.05) / (Math.min(l, luminance(c)) + 0.05);
  return contrast(DARK_TEXT) >= contrast(LIGHT_TEXT) ? rgb(DARK_TEXT) : rgb(LIGHT_TEXT);
}

// Square plot area: the margins leave equal width and height on the square canvas
const MARGIN = [100, 60, 145, 185]; // top, right, bottom, left
const CELL_PX = (window.ANYPLOT_SIZE.width - MARGIN[1] - MARGIN[3]) / N;
const GUTTER = 3;
const CELL_RADIUS = CELL_PX / 2 - GUTTER / 2;

// Lower triangle with the diagonal: one square point per cell
const cells = [];
variables.forEach((rowName, row) => {
  for (let col = 0; col <= row; col++) {
    const r = row === col ? 1 : pearson(columns[row], columns[col]);
    const fill = row === col ? t.elevatedBg : rgb(rampRgb(r));
    const text = row === col ? t.inkSoft : textFor(rampRgb(r));
    cells.push({
      x: col,
      y: row,
      r,
      rowName,
      colName: variables[col],
      color: fill,
      marker: { fillColor: fill, lineColor: t.inkSoft, lineWidth: row === col ? 1 : 0 },
      dataLabels: { style: { color: text, fontSize: '18px', fontWeight: row === col ? '500' : '600', textOutline: 'none' } },
    });
  }
});

// Color key: a strip of small squares in the empty upper triangle
const SEG_PX = 12;
const BAR_ROWS = 3;
const SEG_UNITS = SEG_PX / CELL_PX;
const BAR_LEFT = N / 2 - 0.3;
const BAR_SEGMENTS = Math.round(((N / 2 - 0.7) * CELL_PX) / SEG_PX);
const BAR_TOP = 0.1;
const bar = [];
for (let row = 0; row < BAR_ROWS; row++) {
  for (let i = 0; i < BAR_SEGMENTS; i++) {
    const value = -1 + (2 * i) / (BAR_SEGMENTS - 1);
    const point = { x: BAR_LEFT + i * SEG_UNITS, y: BAR_TOP + row * SEG_UNITS, color: rgb(rampRgb(value)) };
    const keyLabel = (text, below) => ({
      enabled: true,
      format: text,
      verticalAlign: below ? 'top' : 'bottom',
      y: below ? 4 : -4,
      style: { color: t.inkSoft, fontSize: below ? '13px' : '14px', fontWeight: below ? '400' : '500', textOutline: 'none' },
    });
    if (row === 0 && i === Math.round((BAR_SEGMENTS - 1) / 2)) point.dataLabels = keyLabel('Correlation (r)', false);
    if (row === BAR_ROWS - 1 && i === 0) point.dataLabels = keyLabel('−1', true);
    if (row === BAR_ROWS - 1 && i === Math.round((BAR_SEGMENTS - 1) / 2)) point.dataLabels = keyLabel('0', true);
    if (row === BAR_ROWS - 1 && i === BAR_SEGMENTS - 1) point.dataLabels = keyLabel('+1', true);
    bar.push(point);
  }
}

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: 'transparent', animation: false, style: { fontFamily: 'inherit' }, margin: MARGIN },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: 'Air-Quality Sensor Correlations · heatmap-correlation · javascript · highcharts · anyplot.ai',
    style: { color: t.ink, fontSize: '19px', fontWeight: '600' },
  },
  subtitle: {
    text: `Pairwise Pearson correlation of ${N} sensor readings over ${data.length} observations (lower triangle shown)`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: {
    min: -0.5,
    max: N - 0.5,
    tickPositions: variables.map((_, i) => i),
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    labels: { formatter() { return variables[this.value]; }, rotation: -40, align: 'right', style: { color: t.inkSoft, fontSize: '15px' } },
  },
  yAxis: {
    min: -0.5,
    max: N - 0.5,
    tickPositions: variables.map((_, i) => i),
    reversed: true,
    title: { text: null },
    gridLineWidth: 0,
    startOnTick: false,
    endOnTick: false,
    labels: { formatter() { return variables[this.value]; }, style: { color: t.inkSoft, fontSize: '15px' } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '13px' },
    formatter() {
      return `<b>${this.point.rowName} × ${this.point.colName}</b><br/>r = ${this.point.r.toFixed(2)}`;
    },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
    scatter: { marker: { enabled: true, symbol: 'square' } },
  },
  series: [
    {
      type: 'scatter',
      name: 'Correlation',
      data: cells,
      marker: { radius: CELL_RADIUS },
      dataLabels: { enabled: true, formatter() { return this.point.r.toFixed(2); } },
    },
    {
      type: 'scatter',
      name: 'Correlation key',
      data: bar,
      enableMouseTracking: false,
      marker: { radius: SEG_PX / 2, lineWidth: 0 },
      dataLabels: { enabled: false },
    },
  ],
});
