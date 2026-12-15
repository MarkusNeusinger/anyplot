// anyplot.ai
// piano-roll-midi: MIDI Piano Roll Visualization
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Note name helpers
const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const pitchName = (p) => NOTE_NAMES[p % 12] + (Math.floor(p / 12) - 1);
const isBlackKey = (p) => [1, 3, 6, 8, 10].includes(p % 12);

// Imprint sequential ramp (marks stops of the theme): color at v (0..1) along [position, hex] stops
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return '#' + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, '0')).join('');
};

// Columns: set these to your data's column names
const START = 'start';  // role: start
const DURATION = 'duration';  // role: duration
const PITCH = 'pitch';  // role: pitch
const VELOCITY = 'velocity';  // role: velocity

// Data: 8-measure classical phrase in C major (4/4 time, 32 beats); rows are [start beat, duration beats, MIDI pitch, velocity]
const data = [
  // Measure 1: C major — rising arpeggio melody over held bass 5th
  [0, 4, 48, 72], [0, 4, 55, 68],
  [0, 0.5, 60, 90], [0.5, 0.5, 64, 82], [1, 0.5, 67, 87], [1.5, 0.5, 72, 93],
  [2, 0.5, 74, 98], [2.5, 0.5, 72, 88], [3, 0.5, 69, 82], [3.5, 0.5, 67, 77],
  // Measure 2: A minor — stepwise melody with lyrical shaping
  [4, 4, 45, 70], [4, 4, 52, 65],
  [4, 0.5, 64, 83], [4.5, 0.5, 65, 78], [5, 0.5, 67, 86], [5.5, 0.5, 69, 91],
  [6, 1, 72, 94], [7, 0.5, 69, 80], [7.5, 0.5, 67, 74],
  // Measure 3: F major — wider leap to high register
  [8, 4, 41, 73], [8, 4, 53, 68],
  [8, 0.5, 65, 87], [8.5, 0.5, 67, 82], [9, 0.5, 69, 89], [9.5, 0.5, 72, 84],
  [10, 1, 74, 96], [11, 0.5, 72, 84], [11.5, 0.5, 69, 76],
  // Measure 4: G dominant — leading tone tension to first climax
  [12, 4, 43, 78], [12, 4, 50, 70],
  [12, 1, 67, 88], [13, 0.5, 69, 84], [13.5, 0.5, 71, 87], [14, 1, 72, 100], [15, 1, 71, 79],
  // Measure 5: C major — harmonized dyads (parallel 3rds)
  [16, 4, 48, 68], [16, 4, 55, 63],
  [16, 1, 60, 83], [16, 1, 64, 80], [17, 1, 64, 78], [17, 1, 67, 76], [18, 2, 67, 86], [18, 2, 72, 84],
  // Measure 6: A minor — 16th-note ornament + descending close
  [20, 4, 45, 66], [20, 4, 52, 62],
  [20, 0.25, 72, 92], [20.25, 0.25, 74, 88], [20.5, 0.25, 72, 85], [20.75, 0.25, 69, 80],
  [21, 0.5, 67, 83], [21.5, 0.5, 65, 78], [22, 1, 64, 82], [23, 1, 60, 72],
  // Measure 7: F → G — building intensity toward the final climax (E5 at beat 26 is the peak)
  [24, 2, 41, 78], [24, 2, 53, 73], [26, 2, 43, 83], [26, 2, 50, 76],
  [24, 0.5, 69, 88], [24.5, 0.5, 71, 92], [25, 0.5, 72, 96], [25.5, 0.5, 74, 100],
  [26, 1, 76, 105], [27, 0.5, 74, 93], [27.5, 0.5, 72, 87],
  // Measure 8: C major — descending resolution over final chord
  [28, 4, 48, 83], [28, 4, 55, 78], [28, 4, 60, 72],
  [28, 0.5, 72, 88], [28.5, 0.5, 71, 84], [29, 0.5, 69, 80], [29.5, 0.5, 67, 75],
  [30, 2, 64, 82], [30, 2, 67, 80], [30, 2, 72, 86],
].map(([start, duration, pitch, velocity]) => ({ [START]: start, [DURATION]: duration, [PITCH]: pitch, [VELOCITY]: velocity }));

// Plot: reads only data and the constants above
// Pitch display range with margins (integer bounds so stepSize:1 generates integer ticks)
const DISPLAY_MIN = Math.min(...data.map((d) => d[PITCH])) - 2;
const DISPLAY_MAX = Math.max(...data.map((d) => d[PITCH])) + 2;
const MIN_VEL = Math.min(...data.map((d) => d[VELOCITY]));
const MAX_VEL = Math.max(...data.map((d) => d[VELOCITY]));

// Velocity → opaque Imprint marks ramp (soft = low end, loud = high end)
const velColor = (vel) => rampAt(t.seqMarks, (vel - MIN_VEL) / (MAX_VEL - MIN_VEL));

// Colour-bar ticks: both data extremes plus the round tens between them
const VEL_TICKS = [MIN_VEL, ...[70, 80, 90, 100].filter((v) => v > MIN_VEL + 3 && v < MAX_VEL - 3), MAX_VEL];

// Time extent: last note end, rounded up to whole 4/4 measures
const MEASURES = Math.ceil(Math.max(...data.map((d) => d[START] + d[DURATION])) / 4);
const MAX_BEAT = MEASURES * 4;

// Mount
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// Custom plugin: piano key backgrounds + beat grid behind the notes, velocity colour bar below
const pianoRollPlugin = {
  id: 'pianoRoll',
  beforeDraw(chart) {
    const { ctx, chartArea: { left, right, top, bottom }, scales: { x, y } } = chart;

    // Black key row shading
    for (let p = Math.floor(y.min); p <= Math.ceil(y.max); p++) {
      if (isBlackKey(p)) {
        const rowTop = y.getPixelForValue(p + 0.5);
        const rowBottom = y.getPixelForValue(p - 0.5);
        ctx.fillStyle = THEME === 'light'
          ? 'rgba(26,26,23,0.07)'
          : 'rgba(240,239,232,0.07)';
        ctx.fillRect(left, rowTop, right - left, rowBottom - rowTop);
      }
    }

    // Beat gridlines (between measure boundaries)
    ctx.lineWidth = 0.5;
    ctx.strokeStyle = THEME === 'light'
      ? 'rgba(26,26,23,0.10)'
      : 'rgba(240,239,232,0.10)';
    for (let beat = 1; beat < MAX_BEAT; beat++) {
      if (beat % 4 !== 0) {
        const px = x.getPixelForValue(beat);
        ctx.beginPath();
        ctx.moveTo(px, top);
        ctx.lineTo(px, bottom);
        ctx.stroke();
      }
    }

    // Measure boundary lines (stronger)
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = THEME === 'light'
      ? 'rgba(26,26,23,0.22)'
      : 'rgba(240,239,232,0.22)';
    for (let m = 0; m <= MEASURES; m++) {
      const px = x.getPixelForValue(m * 4);
      ctx.beginPath();
      ctx.moveTo(px, top);
      ctx.lineTo(px, bottom);
      ctx.stroke();
    }
  },
  afterDraw(chart) {
    const { ctx, chartArea: { left, right } } = chart;

    // --- Velocity colorbar ---
    const cbW = right - left;
    const cbH = 16;
    const cbTop = chart.height - 62;

    const grad = ctx.createLinearGradient(left, 0, left + cbW, 0);
    t.seqMarks.forEach(([pos, hex]) => grad.addColorStop(pos, hex));
    ctx.fillStyle = grad;
    ctx.fillRect(left, cbTop, cbW, cbH);
    ctx.strokeStyle = THEME === 'light' ? 'rgba(26,26,23,0.20)' : 'rgba(240,239,232,0.20)';
    ctx.lineWidth = 0.5;
    ctx.strokeRect(left, cbTop, cbW, cbH);

    // Numeric velocity ticks along the bar, positioned by the data's velocity range
    ctx.fillStyle = t.inkSoft;
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.font = '14px sans-serif';
    ctx.textBaseline = 'top';
    ctx.textAlign = 'center';
    VEL_TICKS.forEach((v) => {
      const px = left + ((v - MIN_VEL) / (MAX_VEL - MIN_VEL)) * cbW;
      ctx.beginPath();
      ctx.moveTo(px, cbTop + cbH);
      ctx.lineTo(px, cbTop + cbH + 4);
      ctx.stroke();
      ctx.fillText(String(v), px, cbTop + cbH + 6);
    });
    ctx.font = '16px sans-serif';
    ctx.fillStyle = t.ink;
    ctx.fillText('Velocity (MIDI, soft → loud)', left + cbW / 2, cbTop + cbH + 26);
  },
};

// Title length scaling (per plot-generator.md)
const title = 'piano-roll-midi · javascript · chartjs · anyplot.ai';
const titleSize = Math.max(18, Math.round(22 * Math.min(1, 67 / title.length)));

new Chart(canvas, {
  type: 'bar',
  // Each note is a floating horizontal bar: x = [onset, end] in beats, y = MIDI pitch row
  data: {
    datasets: [{
      label: 'Notes',
      data: data.map((d) => ({ x: [d[START], d[START] + d[DURATION]], y: d[PITCH] })),
      backgroundColor: data.map((d) => velColor(d[VELOCITY])),
      borderColor: THEME === 'light' ? 'rgba(26,26,23,0.45)' : 'rgba(240,239,232,0.45)',
      borderWidth: 0.5,
      borderSkipped: false,
      barPercentage: 0.76,
      categoryPercentage: 1,
    }],
  },
  plugins: [pianoRollPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    indexAxis: 'y',
    layout: { padding: { top: 16, right: 32, bottom: 85, left: 0 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleSize },
        padding: { bottom: 14 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: 'linear',
        min: 0,
        max: MAX_BEAT,
        grid: { display: false },
        border: { color: t.inkSoft },
        ticks: {
          stepSize: 4,
          callback: (val) => (val % 4 === 0 && val < MAX_BEAT) ? `M${val / 4 + 1}` : null,
          color: t.inkSoft,
          font: { size: 14 },
          maxRotation: 0,
          autoSkip: false,
        },
        title: {
          display: true,
          text: 'Time (Measures, 4/4)',
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        type: 'linear',
        offset: false,
        min: DISPLAY_MIN,
        max: DISPLAY_MAX,
        grid: { display: false },
        border: { color: t.inkSoft },
        ticks: {
          stepSize: 1,
          callback: (val) => (Number.isInteger(val) && !isBlackKey(val)) ? pitchName(val) : null,
          color: t.inkSoft,
          font: { size: 13 },
          autoSkip: false,
          maxTicksLimit: 100,
        },
        title: {
          display: true,
          text: 'Pitch',
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
