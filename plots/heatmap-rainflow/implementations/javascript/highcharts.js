// anyplot.ai
// heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AMPLITUDE = 'Cycle amplitude, half-range (kN)'; // role: amplitude
const MEAN = 'Cycle mean load (kN)'; // role: mean
const COUNT = 'Cycles'; // role: count

// Constants: a 20 x 20 matrix, inside the spec's 10x10 to 64x64 range
const N_AMP = 20;
const N_MEAN = 20;

// Data: rainflow-counted suspension-strut load history. Replace this block
// with your own cycles, one object per counted cycle (amplitude, mean, count).
// A synthetic variable-amplitude strut load (kN) is generated, its turning
// points extracted, and a four-point rainflow algorithm closes the cycles.
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}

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

// A cycle closes whenever the middle range of the last four points is no
// larger than either flanking range; the residual left on the stack counts as
// half-cycles, as usual for a finite signal.
function rainflowCycles(points) {
  const cycles = [];
  const stack = [];
  for (const p of points) {
    stack.push(p);
    while (stack.length >= 4) {
      const n = stack.length;
      const [a, b, c, d] = [stack[n - 4], stack[n - 3], stack[n - 2], stack[n - 1]];
      const rangeBC = Math.abs(c - b);
      if (rangeBC <= Math.abs(b - a) && rangeBC <= Math.abs(d - c)) {
        cycles.push({ [AMPLITUDE]: rangeBC / 2, [MEAN]: (b + c) / 2, [COUNT]: 1 });
        stack.splice(n - 3, 2);
      } else {
        break;
      }
    }
  }
  for (let k = 0; k < stack.length - 1; k++) {
    cycles.push({
      [AMPLITUDE]: Math.abs(stack[k + 1] - stack[k]) / 2,
      [MEAN]: (stack[k + 1] + stack[k]) / 2,
      [COUNT]: 0.5,
    });
  }
  return cycles;
}

const rand = makeLcg(20260825);
const signal = Array.from({ length: 4000 }, (_, i) => {
  const tt = i / 40;
  // Slow envelope modulation mimics bursts of rough road between smooth stretches.
  const envelope = 8 + 6 * Math.sin(tt / 25) ** 2;
  const s1 = envelope * Math.sin(tt);
  const s2 = 0.4 * envelope * Math.sin(tt * 2.7 + 0.6);
  const s3 = 0.2 * envelope * Math.sin(tt * 5.3 + 1.1);
  return 12 + s1 + s2 + s3 + (rand() - 0.5) * 3; // 12 kN static preload
});
const data = rainflowCycles(turningPoints(signal));

// Plot: reads only data and the constants above
// Bin the cycles into the amplitude x mean matrix.
const rows = data.filter((d) => d[AMPLITUDE] != null && d[MEAN] != null && d[COUNT] != null);
const amps = rows.map((d) => d[AMPLITUDE]);
const means = rows.map((d) => d[MEAN]);
const AMP_MAX = Math.ceil(Math.max(...amps) * 1.05 * 10) / 10;
const MEAN_MIN = Math.floor(Math.min(...means) * 10) / 10;
const MEAN_MAX = Math.ceil(Math.max(...means) * 10) / 10;
const ampStep = AMP_MAX / N_AMP;
const meanStep = (MEAN_MAX - MEAN_MIN) / N_MEAN;
const binOf = (value, lo, step, n) => Math.min(Math.max(Math.floor((value - lo) / step), 0), n - 1);

const matrix = Array.from({ length: N_AMP }, () => new Array(N_MEAN).fill(0));
rows.forEach((d) => {
  matrix[binOf(d[AMPLITUDE], 0, ampStep, N_AMP)][binOf(d[MEAN], MEAN_MIN, meanStep, N_MEAN)] += d[COUNT];
});
const totalCycles = matrix.flat().reduce((a, b) => a + b, 0);
const maxCount = Math.max(...matrix.flat());
const peakRow = matrix.findIndex((r) => r.includes(maxCount));
const peakCol = matrix[peakRow].indexOf(maxCount);
const maxLog = Math.log10(maxCount + 1);

// Imprint sequential ramp (fields stops), applied on a log scale because the
// cycle counts are heavily skewed.
const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
function countFill(count) {
  const f = Math.log10(count + 1) / maxLog;
  const k = t.seqFields.findIndex(([pos]) => pos >= f);
  const [p1, c1] = t.seqFields[Math.max(k, 1)];
  const [p0, c0] = t.seqFields[Math.max(k, 1) - 1];
  const w = (f - p0) / (p1 - p0);
  return `rgb(${rgb(c0).map((v, i) => Math.round(v + (rgb(c1)[i] - v) * w))})`;
}

// Title (fontsize scaled off the 67-char baseline)
const TITLE_TEXT = 'Suspension-Strut Rainflow Matrix · heatmap-rainflow · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// One stacked-column series per amplitude bin (row 0 at the bottom); every
// column is one mean bin, every cell one stacked point of height 1.
const series = matrix.map((row, r) => ({
  type: 'column',
  name: `${(r * ampStep).toFixed(1)}–${((r + 1) * ampStep).toFixed(1)} kN`,
  data: row.map((count, c) => ({
    y: 1,
    count,
    meanLo: MEAN_MIN + c * meanStep,
    color: count > 0 ? countFill(count) : 'transparent',
    borderColor: count > 0 ? t.pageBg : t.grid,
    borderWidth: count > 0 ? 1.5 : 1,
    // The densest cell carries the story: outline it in ink.
    ...(r === peakRow && c === peakCol ? { borderColor: t.ink, borderWidth: 3 } : {}),
  })),
}));

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [130, 195, 150, 125], // [top, right, bottom, left]: the right margin holds the colorbar
    events: {
      load: function () {
        const chart = this;
        const r = chart.renderer;
        const cellW = chart.plotWidth / N_MEAN;
        const cellH = chart.plotHeight / N_AMP;

        // Callout line and label in the empty space beside the peak cell.
        const peakX = chart.plotLeft + (peakCol + 0.5) * cellW;
        const clear = (row) => matrix[row].slice(Math.max(0, peakCol - 2), peakCol + 3).every((v) => v === 0);
        let clearRow = peakRow;
        while (clearRow + 1 < N_AMP && !clear(clearRow + 1)) clearRow++;
        const topY = chart.plotTop + (N_AMP - 1 - peakRow) * cellH;
        const boundaryY = chart.plotTop + (N_AMP - 1 - clearRow) * cellH;
        const labelY = Math.max(boundaryY - 24, chart.plotTop + 14);
        r.path(['M', peakX, boundaryY, 'L', peakX, Math.min(topY, labelY + 12)])
          .attr({ stroke: t.ink, 'stroke-width': 1, zIndex: 5 })
          .add();
        r.text(`Peak: ${Math.round(maxCount)} cycles`, peakX, labelY)
          .attr({ align: 'center', zIndex: 5 })
          .css({ color: t.ink, fontSize: '13px', fontWeight: '600' })
          .add();

        // Log-scaled colorbar in the right margin.
        const barLeft = chart.plotLeft + chart.plotWidth + 45;
        const barTop = chart.plotTop + 10;
        const barWidth = 26;
        const barHeight = chart.plotHeight - 20;
        const segments = 50;
        const segH = barHeight / segments;
        for (let i = 0; i < segments; i++) {
          const count = Math.pow(10, (1 - i / (segments - 1)) * maxLog) - 1;
          r.rect(barLeft, barTop + i * segH, barWidth, segH + 0.5).attr({ fill: countFill(count), zIndex: 2 }).add();
        }
        r.rect(barLeft, barTop, barWidth, barHeight).attr({ fill: 'none', stroke: t.inkSoft, 'stroke-width': 1, zIndex: 2 }).add();
        const fracOf = (count) => 1 - Math.log10(count + 1) / maxLog;
        // Powers of ten below the maximum, skipping one that crowds the max label.
        const tickCounts = [1, 10, 100, 1000].filter((v) => v < maxCount && fracOf(v) - fracOf(maxCount) > 0.06);
        tickCounts.push(maxCount);
        tickCounts.forEach((count) => {
          r.text(count >= 10 ? Math.round(count).toLocaleString() : count.toFixed(1), barLeft + barWidth + 10, barTop + fracOf(count) * barHeight + 5)
            .attr({ align: 'left', zIndex: 2 })
            .css({ color: t.inkSoft, fontSize: '13px' })
            .add();
        });
        r.text('Cycle count (log scale)', barLeft, barTop - 16)
          .attr({ align: 'left', zIndex: 2 })
          .css({ color: t.inkSoft, fontSize: '14px', fontWeight: '500' })
          .add();
        r.rect(barLeft, barTop + barHeight + 10, barWidth, barWidth * 0.6)
          .attr({ fill: 'transparent', stroke: t.grid, 'stroke-width': 1, zIndex: 2 })
          .add();
        r.text('0 cycles', barLeft + barWidth + 10, barTop + barHeight + 10 + barWidth * 0.35 + 4)
          .attr({ align: 'left', zIndex: 2 })
          .css({ color: t.inkSoft, fontSize: '13px' })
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
    text: `Rainflow-counted cycles from a simulated highway load history · ${Math.round(totalCycles)} cycles across ${N_AMP}×${N_MEAN} bins`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: {
    categories: Array.from({ length: N_MEAN }, (_, c) => (MEAN_MIN + (c + 0.5) * meanStep).toFixed(1)),
    title: { text: MEAN, margin: 14, style: { color: t.ink, fontSize: '16px' } },
    labels: { step: 2, style: { color: t.inkSoft, fontSize: '14px' } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
  },
  yAxis: {
    min: 0,
    max: N_AMP,
    tickInterval: 4,
    gridLineWidth: 0,
    reversedStacks: false,
    title: { text: AMPLITUDE, margin: 14, style: { color: t.ink, fontSize: '16px' } },
    labels: {
      formatter: function () {
        return (this.value * ampStep).toFixed(1);
      },
      style: { color: t.inkSoft, fontSize: '14px' },
    },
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
        `<b>amplitude ${this.series.name}</b><br/>` +
        `mean ${p.meanLo.toFixed(1)}–${(p.meanLo + meanStep).toFixed(1)} kN<br/>` +
        `${p.count.toFixed(1)} cycles`
      );
    },
  },
  plotOptions: {
    series: { animation: false, stacking: 'normal', states: { inactive: { opacity: 1 } } },
    column: { pointPadding: 0, groupPadding: 0, borderRadius: 1 },
  },
  series,
});
