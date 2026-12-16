// anyplot.ai
// heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants: the matrix resolution (spec: 10x10 to 64x64 bins typical)
const N_AMP = 20;
const N_MEAN = 20;

// Columns: one record per counted cycle
const AMPLITUDE = "Cycle amplitude, half-range (kN)"; // role: amplitude
const MEAN = "Cycle mean load (kN)"; // role: mean
const COUNT = "Cycle count"; // role: count

// Data: rainflow-counted suspension-strut load history
// A synthetic variable-amplitude strut load (kN) is generated, its turning
// points extracted, and a four-point rainflow algorithm counts the cycles, so
// the matrix is genuine counted output, not a hand-drawn distribution.
let seed = 20260825;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

const N_SAMPLES = 4000;
const signal = new Float64Array(N_SAMPLES);
for (let i = 0; i < N_SAMPLES; i++) {
  const tt = i / 40;
  // Slow envelope modulation mimics bursts of rough road between smooth stretches.
  const envelope = 8 + 6 * Math.sin(tt / 25) ** 2;
  const s1 = envelope * Math.sin(tt);
  const s2 = 0.4 * envelope * Math.sin(tt * 2.7 + 0.6);
  const s3 = 0.2 * envelope * Math.sin(tt * 5.3 + 1.1);
  const noise = (rand() - 0.5) * 3;
  signal[i] = 12 + s1 + s2 + s3 + noise; // 12 kN static preload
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
        found.push({ [AMPLITUDE]: rangeBC / 2, [MEAN]: (b + c) / 2, [COUNT]: 1 });
        stack.splice(n - 3, 2); // discard b, c — keep a, d for the next window
      } else {
        break;
      }
    }
  }
  for (let k = 0; k < stack.length - 1; k++) {
    found.push({
      [AMPLITUDE]: Math.abs(stack[k + 1] - stack[k]) / 2,
      [MEAN]: (stack[k + 1] + stack[k]) / 2,
      [COUNT]: 0.5,
    });
  }
  return found;
}

const data = rainflowCycles(turningPoints(signal));

// Plot: reads only data and the constants above
// Binning: amplitude x mean on edges derived from the data's range.
const maxAmp = Math.max(...data.map((d) => d[AMPLITUDE]));
const minMean = Math.min(...data.map((d) => d[MEAN]));
const maxMean = Math.max(...data.map((d) => d[MEAN]));
const ampTop = Math.ceil(maxAmp * 1.05 * 10) / 10;
const meanLow = Math.floor(minMean * 10) / 10;
const meanHigh = Math.ceil(maxMean * 10) / 10;
const ampEdges = Array.from({ length: N_AMP + 1 }, (_, i) => (ampTop * i) / N_AMP);
const meanEdges = Array.from({ length: N_MEAN + 1 }, (_, i) => meanLow + ((meanHigh - meanLow) * i) / N_MEAN);

const matrix = Array.from({ length: N_AMP }, () => new Array(N_MEAN).fill(0));
const binOf = (value, low, high, n) => Math.min(Math.floor(((value - low) / (high - low)) * n), n - 1);
data.forEach((d) => {
  matrix[binOf(d[AMPLITUDE], 0, ampTop, N_AMP)][binOf(d[MEAN], meanLow, meanHigh, N_MEAN)] += d[COUNT];
});
const totalCycles = data.reduce((sum, d) => sum + d[COUNT], 0);

let maxCount = 0;
let peakRow = 0;
let peakCol = 0;
matrix.forEach((row, r) =>
  row.forEach((v, c) => {
    if (v > maxCount) {
      maxCount = v;
      peakRow = r;
      peakCol = c;
    }
  })
);
const maxLog = Math.log10(maxCount + 1);

// Color: the theme's imprint_seq fields stops on a log scale, because cycle
// counts are heavily skewed. Position f in 0..1 interpolates between stops.
function hexToRgb(hex) {
  return [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];
}
function rampColor(f) {
  const stops = t.seqFields;
  let k = 0;
  while (k < stops.length - 2 && f > stops[k + 1][0]) k++;
  const [p0, c0] = stops[k];
  const [p1, c1] = stops[k + 1];
  const u = Math.min(Math.max((f - p0) / (p1 - p0), 0), 1);
  const lo = hexToRgb(c0);
  const hi = hexToRgb(c1);
  return `rgb(${lo.map((v, i) => Math.round(v + (hi[i] - v) * u)).join(",")})`;
}
const countColor = (count) => rampColor(Math.log10(count + 1) / maxLog);

// Title (fontsize scaled off the 67-char baseline)
const TITLE_TEXT = "Suspension-Strut Rainflow Matrix · heatmap-rainflow · javascript · highcharts · anyplot.ai";
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// One stacked-column series per amplitude bin (bottom to top); each series has
// one unit-high cell per mean bin, colored by its count. Empty bins stay
// transparent with a grid outline so they read apart from rare bins.
const series = matrix.map((row, r) => ({
  type: "column",
  name: `${ampEdges[r].toFixed(1)}–${ampEdges[r + 1].toFixed(1)} kN`,
  data: row.map((count, c) => {
    const isPeak = r === peakRow && c === peakCol;
    return {
      x: c + 0.5,
      y: 1,
      count,
      meanLo: meanEdges[c],
      meanHi: meanEdges[c + 1],
      color: count > 0 ? countColor(count) : "transparent",
      borderColor: isPeak ? t.ink : count > 0 ? t.pageBg : t.grid,
      borderWidth: isPeak ? 4 : count > 0 ? 1.5 : 1,
      dataLabels: isPeak
        ? { enabled: true, format: String(Math.round(count)), style: { color: t.pageBg, fontSize: "14px", fontWeight: "700", textOutline: "none" } }
        : { enabled: false },
    };
  }),
}));

const CHART_MARGIN = [100, 200, 130, 110]; // [top, right, bottom, left]

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: CHART_MARGIN,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE_TEXT, style: { color: t.ink, fontSize: TITLE_FS + "px", fontWeight: "600" } },
  subtitle: {
    text: `Rainflow-counted cycles from a simulated highway load history · ${Math.round(totalCycles)} cycles across ${N_AMP}×${N_MEAN} bins`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: 0,
    max: N_MEAN,
    tickPositions: Array.from({ length: N_MEAN / 4 + 1 }, (_, i) => i * 4),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      rotation: -40,
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return meanEdges[this.value].toFixed(1);
      },
    },
    title: { text: MEAN, margin: 14, style: { color: t.ink, fontSize: "16px" } },
  },
  yAxis: {
    min: 0,
    max: N_AMP,
    tickPositions: Array.from({ length: N_AMP / 4 + 1 }, (_, i) => i * 4),
    startOnTick: false,
    endOnTick: false,
    reversedStacks: false,
    gridLineWidth: 0,
    lineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return ampEdges[this.value].toFixed(1);
      },
    },
    title: { text: AMPLITUDE, margin: 14, style: { color: t.ink, fontSize: "16px" } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: "13px" },
    formatter: function () {
      const p = this.point;
      return (
        `<b>amplitude ${this.series.name}</b><br/>` +
        `mean ${p.meanLo.toFixed(1)}–${p.meanHi.toFixed(1)} kN<br/>` +
        `${p.count.toFixed(1)} cycles`
      );
    },
  },
  plotOptions: {
    series: { animation: false, stacking: "normal", pointRange: 1, pointPadding: 0, groupPadding: 0, borderRadius: 0, states: { hover: { enabled: false }, inactive: { enabled: false } } },
  },
  series,
});

// Colorbar: a log-scaled gradient in the right margin, with its own tick
// labels set well clear of the bar, and a separate swatch for empty bins.
const r = chart.renderer;
const barLeft = chart.plotLeft + chart.plotWidth + 40;
const barTop = chart.plotTop + 14;
const barWidth = 26;
const barHeight = chart.plotHeight - 70;
const gradientStops = Array.from({ length: 33 }, (_, i) => {
  const f = i / 32; // 0 = top (max count)
  return [f, countColor(Math.pow(10, (1 - f) * maxLog) - 1)];
});
r.rect(barLeft, barTop, barWidth, barHeight)
  .attr({ fill: { linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 }, stops: gradientStops }, stroke: t.inkSoft, "stroke-width": 1, zIndex: 3 })
  .add();
const tickCounts = [1, 10, 100].filter((v) => v < maxCount * 0.8);
tickCounts.push(maxCount);
tickCounts.forEach((count) => {
  const y = barTop + (1 - Math.log10(count + 1) / maxLog) * barHeight;
  r.text(count >= 10 ? String(Math.round(count)) : count.toFixed(1), barLeft + barWidth + 14, y + 5)
    .attr({ zIndex: 3 })
    .css({ color: t.inkSoft, fontSize: "13px" })
    .add();
});
r.text("Cycle count (log scale)", barLeft, barTop - 14)
  .attr({ zIndex: 3 })
  .css({ color: t.inkSoft, fontSize: "14px", fontWeight: "500" })
  .add();
r.rect(barLeft, barTop + barHeight + 22, barWidth, barWidth * 0.6)
  .attr({ fill: "transparent", stroke: t.grid, "stroke-width": 1, zIndex: 3 })
  .add();
r.text("0 cycles", barLeft + barWidth + 14, barTop + barHeight + 22 + barWidth * 0.35 + 4)
  .attr({ zIndex: 3 })
  .css({ color: t.inkSoft, fontSize: "13px" })
  .add();
