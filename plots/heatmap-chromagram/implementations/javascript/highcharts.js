// anyplot.ai
// heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
// Library: highcharts 13.1.1 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = 'Time (s)'; // role: time
const PITCH_CLASS = 'Pitch Class'; // role: pitch_class
const ENERGY = 'Energy'; // role: energy
const CHORD = 'Chord'; // role: extra

// Data: replace this block with your own records, one object per frame and pitch class
const data = (() => {
  const rows = [];
  // Example: I-V-vi-IV progression, C → G → Am → F
  const pitchNames = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  const chords = [
    { name: 'C maj', tones: [0, 4, 7] },
    { name: 'G maj', tones: [7, 11, 2] },
    { name: 'Am', tones: [9, 0, 4] },
    { name: 'F maj', tones: [5, 9, 0] },
  ];
  const framesPerChord = 20;
  const frameSeconds = 0.1;
  // Deterministic LCG, seed 42
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  for (let f = 0; f < framesPerChord * chords.length; f++) {
    const chord = chords[Math.floor(f / framesPerChord)];
    const phi = f % framesPerChord;
    // Attack / decay envelope at chord boundaries
    const env = phi < 2 ? 0.65 + 0.175 * phi : phi > 17 ? 1.0 - 0.15 * (phi - 17) : 1.0;
    pitchNames.forEach((name, p) => {
      const energy = chord.tones.includes(p)
        ? Math.min(1.0, (0.6 + rand() * 0.35) * env)
        : 0.03 + rand() * 0.09;
      rows.push({
        [TIME]: Math.round(f * frameSeconds * 10) / 10,
        [PITCH_CLASS]: name,
        [ENERGY]: energy,
        [CHORD]: chord.name,
      });
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const pitchClasses = [...new Set(data.map((d) => d[PITCH_CLASS]))];
const times = [...new Set(data.map((d) => d[TIME]))];
const nFrames = times.length;
const frameStep = (times[nFrames - 1] - times[0]) / (nFrames - 1);
const tMin = times[0];
const tMax = times[nFrames - 1] + frameStep;
const energies = data.map((d) => d[ENERGY]).filter((v) => v != null);
const eMin = Math.min(...energies);
const eMax = Math.max(...energies);

// Chord sections: consecutive frames sharing a chord label
const sections = [];
times.forEach((tm) => {
  const label = data.find((d) => d[TIME] === tm)[CHORD];
  const last = sections[sections.length - 1];
  if (last && last.label === label) last.end = tm + frameStep;
  else sections.push({ label, start: tm, end: tm + frameStep });
});

// Interpolate the Imprint sequential (fields) stops, low → high
function seqColor(v) {
  const stops = t.seqFields;
  const x = (v - eMin) / (eMax - eMin);
  let i = 1;
  while (i < stops.length - 1 && x > stops[i][0]) i++;
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const k = Math.max(0, Math.min(1, (x - p0) / (p1 - p0)));
  const ch = (hex, o) => parseInt(hex.slice(o, o + 2), 16);
  return '#' + [1, 3, 5]
    .map((o) => Math.round(ch(c0, o) + (ch(c1, o) - ch(c0, o)) * k).toString(16).padStart(2, '0'))
    .join('');
}

const TITLE = 'heatmap-chromagram · javascript · highcharts · anyplot.ai';
const axisTitle = (text) => ({ text, style: { color: t.inkSoft, fontSize: '16px' } });

const chart = Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [60, 115, 65, 68],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE, style: { color: t.ink, fontSize: '22px', fontWeight: '600' } },
  xAxis: {
    min: tMin,
    max: tMax,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 1,
    title: axisTitle(TIME),
    lineColor: t.inkSoft,
    lineWidth: 1,
    tickColor: t.inkSoft,
    tickLength: 5,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  yAxis: {
    categories: pitchClasses,
    min: 0,
    max: pitchClasses.length - 1,
    startOnTick: false,
    endOnTick: false,
    title: axisTitle(PITCH_CLASS),
    lineColor: t.inkSoft,
    lineWidth: 1,
    tickColor: t.inkSoft,
    tickLength: 5,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  legend: { enabled: false },
  // Invisible scatter series: it makes Highcharts lay out and draw both axes
  series: [{
    type: 'scatter',
    data: pitchClasses.map((_, i) => ({ x: (tMin + tMax) / 2, y: i })),
    enableMouseTracking: false,
    color: 'transparent',
    marker: { enabled: false },
    states: { hover: { enabled: false }, inactive: { opacity: 1 } },
  }],
  plotOptions: { series: { animation: false } },
  tooltip: { enabled: false },
});

const ren = chart.renderer;
const { plotLeft: px, plotTop: py, plotWidth: pw, plotHeight: ph } = chart;
const cellW = pw / nFrames;
const cellH = ph / pitchClasses.length;
const xOf = (tm) => px + ((tm - tMin) / (tMax - tMin)) * pw;

// Heatmap cells go into the series group so they sit behind the axes.
// The first pitch class is the bottom row, as on the category axis.
const cellsGroup = ren.g('chroma-cells').add(chart.seriesGroup);
data.forEach((d) => {
  if (d[ENERGY] == null) return;
  const row = pitchClasses.indexOf(d[PITCH_CLASS]);
  ren.rect(xOf(d[TIME]), py + ph - (row + 1) * cellH, cellW + 0.5, cellH + 0.5)
    .attr({ fill: seqColor(d[ENERGY]), 'stroke-width': 0 })
    .add(cellsGroup);
});

// Frame around the heatmap (top and right; the axes draw left and bottom)
ren.path(['M', px, py, 'L', px + pw, py, 'L', px + pw, py + ph])
  .attr({ stroke: t.inkSoft, 'stroke-width': 0.75 })
  .add();

// Colorbar: one gradient rect on the same ramp, low energy at the bottom
const cbX = px + pw + 28;
const cbW = 16;
ren.rect(cbX, py, cbW, ph)
  .attr({
    fill: {
      linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 },
      stops: t.seqFields,
    },
    stroke: t.inkSoft,
    'stroke-width': 0.5,
  })
  .add();

// Colorbar ticks and labels at the data's low, middle and high energy
const lx = cbX + cbW + 9;
const labelStyle = { color: t.inkSoft, fontSize: '14px' };
[[eMax, py], [(eMin + eMax) / 2, py + ph / 2], [eMin, py + ph]].forEach(([v, y]) => {
  ren.path(['M', cbX + cbW, y, 'L', cbX + cbW + 4, y])
    .attr({ stroke: t.inkSoft, 'stroke-width': 1 })
    .add();
  ren.text(v.toFixed(2), lx, y + 5).css(labelStyle).attr({ align: 'left' }).add();
});
ren.text(ENERGY, cbX + cbW / 2, py - 10)
  .css(labelStyle)
  .attr({ align: 'center' })
  .add();

// Chord names above their sections, dashed dividers at each chord change
sections.forEach((s, i) => {
  if (i > 0) {
    ren.path(['M', xOf(s.start), py, 'L', xOf(s.start), py + ph])
      .attr({ stroke: t.inkSoft, 'stroke-width': 1, dashstyle: 'ShortDash', opacity: 0.65 })
      .add();
  }
  ren.text(s.label, (xOf(s.start) + xOf(s.end)) / 2, py - 8)
    .css({ color: t.ink, fontSize: '14px', fontWeight: '600' })
    .attr({ align: 'center' })
    .add();
});
