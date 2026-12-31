// anyplot.ai
// piano-roll-midi: MIDI Piano Roll Visualization
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31

const t = window.ANYPLOT_TOKENS;

// Constants
const BEATS_PER_MEASURE = 4; // 4/4 time: one measure line every four beats
const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const BLACK_KEYS = [1, 3, 6, 8, 10]; // pitch classes of the black keys
// Dynamic markings with their reference velocities, for naming the ends of the color bar
const DYNAMICS = [['pp', 33], ['p', 49], ['mp', 64], ['mf', 80], ['f', 96], ['ff', 112]];

// Columns: set these to your data's column names
const START = 'Measure'; // role: start
const DURATION = 'Duration (beats)'; // role: duration
const PITCH = 'Pitch'; // role: pitch
const VELOCITY = 'Velocity'; // role: velocity

// Data: C major composition — melody + triads, 4 measures (16 beats); replace with your own notes, one object per row
const data = [
  // Melody (measures 1–2): ascending scale then descent
  [0.0, 0.5, 72, 88], [0.5, 0.5, 74, 78],
  [1.0, 0.5, 76, 96], [1.5, 0.5, 74, 74],
  [2.0, 1.0, 72, 102], [3.0, 0.5, 71, 68],
  [3.5, 0.5, 69, 62],
  [4.0, 0.5, 67, 84], [4.5, 0.5, 69, 78],
  [5.0, 0.5, 71, 91], [5.5, 0.5, 72, 97],
  [6.0, 1.0, 74, 104], [7.0, 1.0, 72, 85],
  // Block chords (measure 3): C major then D minor
  [8.0, 2.0, 60, 78], [8.0, 2.0, 64, 73], [8.0, 2.0, 67, 68],
  [10.0, 2.0, 62, 80], [10.0, 2.0, 65, 75], [10.0, 2.0, 69, 70],
  // Final cadence (measure 4)
  [12.0, 0.5, 72, 112], [12.5, 0.5, 71, 94],
  [13.0, 0.5, 69, 84], [13.5, 0.5, 67, 72],
  [14.0, 2.0, 60, 104],
].map(([start, duration, pitch, velocity]) => ({
  [START]: start,
  [DURATION]: duration,
  [PITCH]: pitch,
  [VELOCITY]: velocity,
}));

// Plot: reads only data and the constants above
const totalBeats = Math.ceil(Math.max(...data.map((d) => d[START] + d[DURATION])) / BEATS_PER_MEASURE) * BEATS_PER_MEASURE;
const minPitch = Math.min(...data.map((d) => d[PITCH])) - 1; // one semitone margin
const maxPitch = Math.max(...data.map((d) => d[PITCH])) + 1;

function noteName(midi) {
  return NOTE_NAMES[midi % 12] + (Math.floor(midi / 12) - 1);
}

function isBlackKey(midi) {
  return BLACK_KEYS.includes(midi % 12);
}

// Imprint marks ramp (t.seqMarks stops), sampled at a normalised value 0..1
function rampAt(v) {
  const stops = t.seqMarks;
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return '#' + [0, 1, 2].map(k => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, '0')).join('');
}

// Dynamic marking nearest to a velocity, with the velocity in brackets
function dynamicLabel(vel) {
  const [name] = DYNAMICS.reduce((a, b) => (Math.abs(b[1] - vel) < Math.abs(a[1] - vel) ? b : a));
  return `${name} (${vel})`;
}

// Velocity spans the data's own range so the whole ramp is used
const velocities = data.map((d) => d[VELOCITY]);
const minVel = Math.min(...velocities);
const maxVel = Math.max(...velocities);
const velColor = vel => rampAt((vel - minVel) / (maxVel - minVel));

const isDark = window.ANYPLOT_THEME === 'dark';
// Subtle shading for black-key rows (mirrors DAW piano keyboard layout)
const blackKeyBg = isDark ? 'rgba(240,239,232,0.11)' : 'rgba(26,26,23,0.11)';

// Black-key pitches in the display range
const blackKeyPitches = [];
for (let p = minPitch; p <= maxPitch; p++) {
  if (isBlackKey(p)) blackKeyPitches.push([p]);
}

// Render a shaded band covering the full time range for a black key row
function renderBgItem(params, api) {
  const pitch = api.value(0);
  const tl = api.coord([0, pitch + 0.5]);
  const br = api.coord([totalBeats, pitch - 0.5]);
  return {
    type: 'rect',
    shape: { x: tl[0], y: tl[1], width: br[0] - tl[0], height: br[1] - tl[1] },
    style: { fill: blackKeyBg },
    z2: 0,
  };
}

// Render each MIDI note as a horizontal bar colored by velocity
function renderNoteItem(params, api) {
  const start = api.value(0);
  const dur   = api.value(1);
  const pitch = api.value(2);
  const vel   = api.value(3);
  const pad   = 0.28;  // vertical padding: bar occupies 72% of the row height
  const tl = api.coord([start, pitch + pad]);
  const br = api.coord([start + dur, pitch - pad]);
  return {
    type: 'rect',
    shape: {
      x: tl[0] + 1,
      y: tl[1],
      width: Math.max(br[0] - tl[0] - 2, 3),
      height: br[1] - tl[1],
    },
    style: {
      fill: velColor(vel),
      stroke: isDark ? 'rgba(0,0,0,0.3)' : 'rgba(255,255,255,0.4)',
      lineWidth: 1,
    },
    z2: 2,
  };
}

const chart = echarts.init(document.getElementById('container'));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: 'transparent',

  title: {
    text: 'piano-roll-midi · javascript · echarts · anyplot.ai',
    left: 'center',
    top: 16,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 'bold' },
  },

  grid: { left: 100, right: 130, top: 80, bottom: 75 },

  xAxis: {
    type: 'value',
    min: 0,
    max: totalBeats,
    interval: BEATS_PER_MEASURE,
    minorTick: { show: true, splitNumber: BEATS_PER_MEASURE },
    name: START,
    nameLocation: 'middle',
    nameGap: 52,
    nameTextStyle: { color: t.ink, fontSize: 20 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 16,
      // Label each measure start: M1 … M5
      formatter: val => val <= totalBeats ? `M${val / BEATS_PER_MEASURE + 1}` : '',
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    // Strong lines at measure boundaries
    splitLine: {
      show: true,
      lineStyle: { color: t.grid, width: 1.5 },
    },
    // Lighter lines at each beat
    minorSplitLine: {
      show: true,
      lineStyle: { color: t.grid, width: 0.7 },
    },
  },

  yAxis: {
    type: 'value',
    min: minPitch,
    max: maxPitch,
    interval: 1,
    name: PITCH,
    nameLocation: 'middle',
    nameGap: 76,
    nameTextStyle: { color: t.ink, fontSize: 20 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 15,
      // Show note name only for white keys; leave black-key rows unlabeled
      formatter: val => {
        const m = Math.round(val);
        return isBlackKey(m) ? '' : noteName(m);
      },
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: {
      show: true,
      lineStyle: { color: t.grid, width: 0.5 },
    },
  },

  // Velocity color ramp legend (positioned in the right margin)
  graphic: [
    {
      type: 'text',
      right: 22, top: 86,
      style: { text: VELOCITY, fill: t.ink, fontSize: 16, fontWeight: 'bold' },
    },
    {
      type: 'text',
      right: 40, top: 112,
      style: { text: dynamicLabel(maxVel), fill: t.inkSoft, fontSize: 14 },
    },
    {
      type: 'rect',
      right: 44, top: 134,
      shape: { width: 28, height: 140 },
      style: {
        fill: {
          type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          // loud at the top, soft at the bottom, on the marks ramp
          colorStops: [...t.seqMarks].reverse().map(([p, c]) => ({ offset: 1 - p, color: c })),
        },
      },
    },
    // Round velocity ticks beside the bar, placed on the same min..max scale as the ramp
    ...Array.from({ length: Math.floor(maxVel / 10) - Math.ceil(minVel / 10) + 1 }, (_, i) => (Math.ceil(minVel / 10) + i) * 10).map(v => ({
      type: 'text',
      right: 8, top: 134 + ((maxVel - v) / (maxVel - minVel)) * 140 - 8,
      style: { text: String(v), fill: t.inkSoft, fontSize: 14 },
    })),
    {
      type: 'text',
      right: 40, top: 282,
      style: { text: dynamicLabel(minVel), fill: t.inkSoft, fontSize: 14 },
    },
  ],

  series: [
    // Black-key row shading (background layer)
    {
      type: 'custom',
      renderItem: renderBgItem,
      data: blackKeyPitches,
      encode: { x: 0, y: 0 },
      silent: true,
      z: 0,
    },
    // MIDI note bars (foreground layer)
    {
      type: 'custom',
      renderItem: renderNoteItem,
      data: data.map((d) => [d[START], d[DURATION], d[PITCH], d[VELOCITY]]),
      encode: { x: [0], y: 2 },
      z: 2,
    },
  ],
});
