// anyplot.ai
// heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AMPLITUDE = 'Cycle amplitude, half-range (kN)'; // role: amplitude
const MEAN = 'Cycle mean load (kN)'; // role: mean
const COUNT = 'Cycles'; // role: count

// Constants
const N_AMP = 20; // amplitude bins
const N_MEAN = 20; // mean bins
const CHART_MARGIN = [130, 195, 150, 125]; // [top, right, bottom, left]
const BAR_SEGMENTS = 50;

// Seeded LCG: the browser has no seeded RNG.
let seed = 20260825;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// Turning points: keep only local extrema (drop monotonic run interiors).
function turningPoints(sig) {
  const tp = [sig[0]];
  for (let i = 1; i < sig.length - 1; i++) {
    const d1 = sig[i] - sig[i - 1];
    const d2 = sig[i + 1] - sig[i];
    if ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) tp.push(sig[i]);
  }
  tp.push(sig[sig.length - 1]);
  return tp;
}

// Four-point rainflow: a closed cycle is extracted whenever the middle range
// of the last four points read is no larger than either flanking range. Full
// cycles count as 1; the unresolved residual left on the stack is closed out
// as half-cycles (standard rainflow practice for a finite-length signal).
function rainflowCycles(points) {
  const found = [];
  const stack = [];
  for (const p of points) {
    stack.push(p);
    while (stack.length >= 4) {
      const n = stack.length;
      const [a, b, c, d] = [stack[n - 4], stack[n - 3], stack[n - 2], stack[n - 1]];
      const rangeAB = Math.abs(b - a);
      const rangeBC = Math.abs(c - b);
      const rangeCD = Math.abs(d - c);
      if (rangeBC <= rangeAB && rangeBC <= rangeCD) {
        found.push({ range: rangeBC, mean: (b + c) / 2, count: 1 });
        stack.splice(n - 3, 2); // discard b, c — keep a, d for the next window
      } else {
        break;
      }
    }
  }
  for (let k = 0; k < stack.length - 1; k++) {
    found.push({ range: Math.abs(stack[k + 1] - stack[k]), mean: (stack[k + 1] + stack[k]) / 2, count: 0.5 });
  }
  return found;
}

// Piecewise-linear color on the theme's imprint_seq fields stops.
function rampColor(f) {
  const stops = t.seqFields;
  let k = 1;
  while (k < stops.length - 1 && f > stops[k][0]) k++;
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const u = Math.min(Math.max((f - p0) / (p1 - p0), 0), 1);
  const channel = (hex, i) => parseInt(hex.slice(1 + 2 * i, 3 + 2 * i), 16);
  const rgb = [0, 1, 2].map((i) => Math.round(channel(c0, i) + (channel(c1, i) - channel(c0, i)) * u));
  return `rgb(${rgb.join(',')})`;
}

// Data: rainflow-counted suspension-strut load history. A synthetic
// variable-amplitude strut load (kN) is generated, its turning points
// extracted, and the four-point rainflow algorithm yields one row per cycle.
const N_SAMPLES = 4000;
const signal = Array.from({ length: N_SAMPLES }, (_, i) => {
  const tt = i / 40;
  // Slow envelope modulation mimics bursts of rough road between smooth stretches.
  const envelope = 8 + 6 * Math.sin(tt / 25) ** 2;
  const s1 = envelope * Math.sin(tt);
  const s2 = 0.4 * envelope * Math.sin(tt * 2.7 + 0.6);
  const s3 = 0.2 * envelope * Math.sin(tt * 5.3 + 1.1);
  return 12 + s1 + s2 + s3 + (rand() - 0.5) * 3; // 12 kN static preload
});
const data = rainflowCycles(turningPoints(signal)).map((c) => ({
  [AMPLITUDE]: c.range / 2,
  [MEAN]: c.mean,
  [COUNT]: c.count,
}));

// Plot: bin the cycles into an amplitude x mean matrix
const amps = data.map((d) => d[AMPLITUDE]);
const means = data.map((d) => d[MEAN]);
const AMP_MAX = Math.ceil(Math.max(...amps) * 1.05 * 10) / 10;
const MEAN_MIN = Math.floor(Math.min(...means) * 10) / 10;
const MEAN_MAX = Math.ceil(Math.max(...means) * 10) / 10;
const ampEdges = Array.from({ length: N_AMP + 1 }, (_, i) => (AMP_MAX * i) / N_AMP);
const meanEdges = Array.from({ length: N_MEAN + 1 }, (_, i) => MEAN_MIN + ((MEAN_MAX - MEAN_MIN) * i) / N_MEAN);

const matrix = Array.from({ length: N_AMP }, () => new Array(N_MEAN).fill(0));
data.forEach((d) => {
  const row = Math.min(Math.floor((d[AMPLITUDE] / AMP_MAX) * N_AMP), N_AMP - 1);
  const col = Math.min(Math.floor(((d[MEAN] - MEAN_MIN) / (MEAN_MAX - MEAN_MIN)) * N_MEAN), N_MEAN - 1);
  matrix[row][col] += d[COUNT];
});
const totalCycles = matrix.flat().reduce((a, b) => a + b, 0);
const maxCount = Math.max(...matrix.flat());
const peakRow = matrix.findIndex((r) => r.includes(maxCount));
const peakCol = matrix[peakRow].indexOf(maxCount);
const maxLog = Math.log10(maxCount + 1);
const countFill = (count) => rampColor(Math.log10(count + 1) / maxLog);

const TITLE_TEXT = 'Suspension-Strut Rainflow Matrix · heatmap-rainflow · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// Colorbar geometry: a narrow stacked column in the right margin, in axis units
// of one segment each, with a gap and a "0 cycles" swatch below the zero line.
const PLOT_H = window.ANYPLOT_SIZE.height - CHART_MARGIN[0] - CHART_MARGIN[2];
const PLOT_W = window.ANYPLOT_SIZE.width - CHART_MARGIN[1] - CHART_MARGIN[3];
const SEG_PX = (PLOT_H - 80) / BAR_SEGMENTS;
const BAR_MIN = -2.2;
const BAR_TICKS = [1, 10, 100, 1000].filter((v) => v < maxCount).concat(maxCount);
const barPos = (count) => (Math.log10(count + 1) / maxLog) * BAR_SEGMENTS;

const axisText = { color: t.inkSoft, fontSize: '14px' };
const axisTitle = { color: t.ink, fontSize: '16px' };

// One stacked-column series per amplitude bin, one unit-height cell per mean bin.
const matrixSeries = matrix.map((row, r) => ({
  type: 'column',
  name: `${ampEdges[r].toFixed(1)}–${ampEdges[r + 1].toFixed(1)} kN`,
  data: row.map((count, c) => ({
    y: 1,
    color: count > 0 ? countFill(count) : 'transparent',
    borderColor: count > 0 ? t.pageBg : t.grid,
    count,
    meanLo: meanEdges[c],
    meanHi: meanEdges[c + 1],
    dataLabels:
      r === peakRow && c === peakCol
        ? { enabled: true, format: String(Math.round(count)), style: { color: t.pageBg, fontSize: '14px', fontWeight: '700', textOutline: 'none' } }
        : undefined,
  })),
}));

const colorbarSeries = Array.from({ length: BAR_SEGMENTS }, (_, i) => ({
  type: 'column',
  xAxis: 1,
  yAxis: 1,
  name: `colorbar ${i}`,
  enableMouseTracking: false,
  borderWidth: 0,
  data: [{ x: 0, y: 1, color: rampColor((i + 0.5) / BAR_SEGMENTS) }],
}));
const swatchSeries = [
  { y: -0.6, color: 'transparent', borderWidth: 0 },
  { y: -1.6, color: 'transparent', borderWidth: 1, borderColor: t.grid },
].map((p, i) => ({
  type: 'column',
  xAxis: 1,
  yAxis: 1,
  name: `zero swatch ${i}`,
  clip: false,
  enableMouseTracking: false,
  data: [
    {
      x: 0,
      ...p,
    },
  ],
}));

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: { type: 'column', backgroundColor: 'transparent', animation: false, style: { fontFamily: 'inherit' }, margin: CHART_MARGIN },
  credits: { enabled: false },
  title: { text: TITLE_TEXT, style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' } },
  subtitle: {
    text: `Rainflow-counted cycles from a simulated highway load history · ${Math.round(totalCycles)} cycles across ${N_AMP}×${N_MEAN} bins · labelled cell: peak count`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: [
    {
      min: -0.5,
      max: N_MEAN - 0.5,
      tickPositions: Array.from({ length: N_MEAN / 4 + 1 }, (_, k) => k * 4 - 0.5),
      startOnTick: false,
      endOnTick: false,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      labels: { rotation: -40, align: 'right', style: axisText, formatter: function () { return meanEdges[Math.round(this.value + 0.5)].toFixed(1); } },
      title: { text: MEAN, margin: 28, style: axisTitle },
    },
    { min: -0.5, max: 0.5, visible: false, left: CHART_MARGIN[3] + PLOT_W + 45, width: 26 },
  ],
  yAxis: [
    {
      min: 0,
      max: N_AMP,
      tickPositions: Array.from({ length: N_AMP / 4 + 1 }, (_, k) => k * 4),
      startOnTick: false,
      endOnTick: false,
      reversedStacks: false,
      gridLineWidth: 0,
      lineWidth: 1,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      tickWidth: 1,
      labels: { style: axisText, formatter: function () { return ampEdges[this.value].toFixed(1); } },
      title: { text: AMPLITUDE, margin: 18, style: axisTitle },
    },
    {
      min: BAR_MIN,
      max: BAR_SEGMENTS,
      top: CHART_MARGIN[0] + 10,
      left: CHART_MARGIN[3] + PLOT_W + 45,
      width: 26,
      height: (BAR_SEGMENTS - BAR_MIN) * SEG_PX,
      opposite: true,
      reversedStacks: false,
      startOnTick: false,
      endOnTick: false,
      gridLineWidth: 0,
      tickPositions: [-1.4, ...BAR_TICKS.map(barPos)],
      lineWidth: 0,
      tickWidth: 4,
      tickColor: t.inkSoft,
      labels: {
        x: 8,
        style: { ...axisText, fontSize: '13px' },
        formatter: function () {
          if (this.value < 0) return '0 cycles';
          const hit = BAR_TICKS.find((c) => Math.abs(barPos(c) - this.value) < 1e-9);
          return hit >= 10 ? Math.round(hit).toLocaleString() : hit.toFixed(1);
        },
      },
      title: { text: 'Cycle count (log scale)', margin: 14, style: { color: t.inkSoft, fontSize: '14px', fontWeight: '500' } },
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
      return `<b>amplitude ${this.series.name}</b><br/>mean ${p.meanLo.toFixed(1)}–${p.meanHi.toFixed(1)} kN<br/>${p.count.toFixed(1)} cycles`;
    },
  },
  plotOptions: {
    series: { animation: false, stacking: 'normal', states: { hover: { enabled: false }, inactive: { enabled: false } } },
    column: { pointPadding: 0, groupPadding: 0, borderWidth: 1.5, dataLabels: { enabled: false } },
  },
  series: [...matrixSeries, ...colorbarSeries, ...swatchSeries],
});
