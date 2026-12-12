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

// MIDI data: 8-measure classical phrase in C major (4/4 time, 32 beats total)
// Fields: start (beat), duration (beats), pitch (MIDI number), velocity (0–127)
const notes = [
  // Measure 1: C major — rising arpeggio melody over held bass 5th
  { start: 0,    duration: 4,    pitch: 48, velocity: 72 },  // C3 whole
  { start: 0,    duration: 4,    pitch: 55, velocity: 68 },  // G3 whole
  { start: 0,    duration: 0.5,  pitch: 60, velocity: 90 },  // C4
  { start: 0.5,  duration: 0.5,  pitch: 64, velocity: 82 },  // E4
  { start: 1,    duration: 0.5,  pitch: 67, velocity: 87 },  // G4
  { start: 1.5,  duration: 0.5,  pitch: 72, velocity: 93 },  // C5
  { start: 2,    duration: 0.5,  pitch: 74, velocity: 98 },  // D5
  { start: 2.5,  duration: 0.5,  pitch: 72, velocity: 88 },  // C5
  { start: 3,    duration: 0.5,  pitch: 69, velocity: 82 },  // A4
  { start: 3.5,  duration: 0.5,  pitch: 67, velocity: 77 },  // G4

  // Measure 2: A minor — stepwise melody with lyrical shaping
  { start: 4,    duration: 4,    pitch: 45, velocity: 70 },  // A2 whole
  { start: 4,    duration: 4,    pitch: 52, velocity: 65 },  // E3 whole
  { start: 4,    duration: 0.5,  pitch: 64, velocity: 83 },  // E4
  { start: 4.5,  duration: 0.5,  pitch: 65, velocity: 78 },  // F4
  { start: 5,    duration: 0.5,  pitch: 67, velocity: 86 },  // G4
  { start: 5.5,  duration: 0.5,  pitch: 69, velocity: 91 },  // A4
  { start: 6,    duration: 1,    pitch: 72, velocity: 94 },  // C5 quarter
  { start: 7,    duration: 0.5,  pitch: 69, velocity: 80 },  // A4
  { start: 7.5,  duration: 0.5,  pitch: 67, velocity: 74 },  // G4

  // Measure 3: F major — wider leap to high register
  { start: 8,    duration: 4,    pitch: 41, velocity: 73 },  // F2 whole
  { start: 8,    duration: 4,    pitch: 53, velocity: 68 },  // F3 whole
  { start: 8,    duration: 0.5,  pitch: 65, velocity: 87 },  // F4
  { start: 8.5,  duration: 0.5,  pitch: 67, velocity: 82 },  // G4
  { start: 9,    duration: 0.5,  pitch: 69, velocity: 89 },  // A4
  { start: 9.5,  duration: 0.5,  pitch: 72, velocity: 84 },  // C5
  { start: 10,   duration: 1,    pitch: 74, velocity: 96 },  // D5 quarter
  { start: 11,   duration: 0.5,  pitch: 72, velocity: 84 },  // C5
  { start: 11.5, duration: 0.5,  pitch: 69, velocity: 76 },  // A4

  // Measure 4: G dominant — leading tone tension to first climax
  { start: 12,   duration: 4,    pitch: 43, velocity: 78 },  // G2 whole
  { start: 12,   duration: 4,    pitch: 50, velocity: 70 },  // D3 whole
  { start: 12,   duration: 1,    pitch: 67, velocity: 88 },  // G4 quarter
  { start: 13,   duration: 0.5,  pitch: 69, velocity: 84 },  // A4
  { start: 13.5, duration: 0.5,  pitch: 71, velocity: 87 },  // B4
  { start: 14,   duration: 1,    pitch: 72, velocity: 100 }, // C5 — forte
  { start: 15,   duration: 1,    pitch: 71, velocity: 79 },  // B4 quarter

  // Measure 5: C major — harmonized dyads (parallel 3rds)
  { start: 16,   duration: 4,    pitch: 48, velocity: 68 },  // C3 whole
  { start: 16,   duration: 4,    pitch: 55, velocity: 63 },  // G3 whole
  { start: 16,   duration: 1,    pitch: 60, velocity: 83 },  // C4 with E4
  { start: 16,   duration: 1,    pitch: 64, velocity: 80 },  // E4
  { start: 17,   duration: 1,    pitch: 64, velocity: 78 },  // E4 with G4
  { start: 17,   duration: 1,    pitch: 67, velocity: 76 },  // G4
  { start: 18,   duration: 2,    pitch: 67, velocity: 86 },  // G4 half with C5
  { start: 18,   duration: 2,    pitch: 72, velocity: 84 },  // C5

  // Measure 6: A minor — 16th-note ornament + descending close
  { start: 20,   duration: 4,    pitch: 45, velocity: 66 },  // A2 whole
  { start: 20,   duration: 4,    pitch: 52, velocity: 62 },  // E3 whole
  { start: 20,   duration: 0.25, pitch: 72, velocity: 92 },  // C5 16th
  { start: 20.25,duration: 0.25, pitch: 74, velocity: 88 },  // D5 16th
  { start: 20.5, duration: 0.25, pitch: 72, velocity: 85 },  // C5 16th
  { start: 20.75,duration: 0.25, pitch: 69, velocity: 80 },  // A4 16th
  { start: 21,   duration: 0.5,  pitch: 67, velocity: 83 },  // G4
  { start: 21.5, duration: 0.5,  pitch: 65, velocity: 78 },  // F4
  { start: 22,   duration: 1,    pitch: 64, velocity: 82 },  // E4 quarter
  { start: 23,   duration: 1,    pitch: 60, velocity: 72 },  // C4 quarter

  // Measure 7: F → G — building intensity toward final climax
  { start: 24,   duration: 2,    pitch: 41, velocity: 78 },  // F2 half
  { start: 24,   duration: 2,    pitch: 53, velocity: 73 },  // F3 half
  { start: 26,   duration: 2,    pitch: 43, velocity: 83 },  // G2 half
  { start: 26,   duration: 2,    pitch: 50, velocity: 76 },  // D3 half
  { start: 24,   duration: 0.5,  pitch: 69, velocity: 88 },  // A4
  { start: 24.5, duration: 0.5,  pitch: 71, velocity: 92 },  // B4
  { start: 25,   duration: 0.5,  pitch: 72, velocity: 96 },  // C5
  { start: 25.5, duration: 0.5,  pitch: 74, velocity: 100 }, // D5
  { start: 26,   duration: 1,    pitch: 76, velocity: 105 }, // E5 — peak
  { start: 27,   duration: 0.5,  pitch: 74, velocity: 93 },  // D5
  { start: 27.5, duration: 0.5,  pitch: 72, velocity: 87 },  // C5

  // Measure 8: C major — descending resolution over final chord
  { start: 28,   duration: 4,    pitch: 48, velocity: 83 },  // C3 whole
  { start: 28,   duration: 4,    pitch: 55, velocity: 78 },  // G3 whole
  { start: 28,   duration: 4,    pitch: 60, velocity: 72 },  // C4 whole (chord)
  { start: 28,   duration: 0.5,  pitch: 72, velocity: 88 },  // C5
  { start: 28.5, duration: 0.5,  pitch: 71, velocity: 84 },  // B4
  { start: 29,   duration: 0.5,  pitch: 69, velocity: 80 },  // A4
  { start: 29.5, duration: 0.5,  pitch: 67, velocity: 75 },  // G4
  { start: 30,   duration: 2,    pitch: 64, velocity: 82 },  // E4 half
  { start: 30,   duration: 2,    pitch: 67, velocity: 80 },  // G4 half (chord)
  { start: 30,   duration: 2,    pitch: 72, velocity: 86 },  // C5 half (chord)
];

// Pitch display range with margins
const MIN_PITCH = Math.min(...notes.map((n) => n.pitch)) - 1;
const MAX_PITCH = Math.max(...notes.map((n) => n.pitch)) + 1;
const MIN_VEL = Math.min(...notes.map((n) => n.velocity));
const MAX_VEL = Math.max(...notes.map((n) => n.velocity));

// Velocity → opaque Imprint marks ramp (soft = low end, loud = high end)
const velColor = (vel) => rampAt(t.seqMarks, (vel - MIN_VEL) / (MAX_VEL - MIN_VEL));

// Colour-bar ticks: both data extremes plus the round tens between them
const VEL_TICKS = [MIN_VEL, ...[70, 80, 90, 100].filter((v) => v > MIN_VEL + 3 && v < MAX_VEL - 3), MAX_VEL];

// Time extent: last note end, rounded up to whole 4/4 measures
const MEASURES = Math.ceil(Math.max(...notes.map((n) => n.start + n.duration)) / 4);
const MAX_BEAT = MEASURES * 4;

// Integer bounds so stepSize:1 generates integer ticks (non-integer min+stepSize = non-integer ticks)
const DISPLAY_MIN = MIN_PITCH - 1;
const DISPLAY_MAX = MAX_PITCH + 1;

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
    ctx.fillText('Velocity (MIDI, soft \u2192 loud)', left + cbW / 2, cbTop + cbH + 26);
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
      data: notes.map((n) => ({ x: [n.start, n.start + n.duration], y: n.pitch })),
      backgroundColor: notes.map((n) => velColor(n.velocity)),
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
