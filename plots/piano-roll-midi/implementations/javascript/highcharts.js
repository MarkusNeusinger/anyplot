// anyplot.ai
// piano-roll-midi: MIDI Piano Roll Visualization
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const BEATS_PER_MEASURE = 4;
const NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const BLACK_KEY_CLASSES = [1, 3, 6, 8, 10];

// Columns: set these to your data's column names
const START = "Start (beats)"; // role: start
const DURATION = "Duration (beats)"; // role: duration
const PITCH = "Pitch"; // role: pitch
const VELOCITY = "Velocity"; // role: velocity

// Data: an 8-measure phrase (4/4, quarter = 1 beat): a sustained chord pad
// (soft, low register) plus a scale-wise melody on top
const chords = [
  { start: 0, pitches: [48, 52, 55], velocity: 46 }, // C major  (C3 E3 G3)
  { start: 8, pitches: [43, 47, 50], velocity: 52 }, // G major  (G2 B2 D3)
  { start: 16, pitches: [45, 48, 52], velocity: 58 }, // A minor (A2 C3 E3)
  { start: 24, pitches: [41, 45, 48], velocity: 64 }, // F major (F2 A2 C3)
];
const melodyPitches = [
  67, 69, 71, 72, 74, 72, 71, 69, 67, 65, 64, 62, 60, 62, 64, 65, 67, 69, 71,
  72, 74, 76, 74, 72, 71, 69, 67, 65, 64, 62, 60, 59,
];
const melodyDurations = [0.5, 0.5, 1, 2]; // repeats every 4-beat measure
const melodyLengths = melodyPitches.map((_, i) => melodyDurations[i % melodyDurations.length]);
const data = [
  ...chords.flatMap((chord) =>
    chord.pitches.map((pitch) => ({
      [START]: chord.start, [DURATION]: 8, [PITCH]: pitch, [VELOCITY]: chord.velocity,
    })),
  ),
  ...melodyPitches.map((pitch, i) => ({
    [START]: melodyLengths.slice(0, i).reduce((sum, len) => sum + len, 0),
    [DURATION]: melodyLengths[i],
    [PITCH]: pitch,
    [VELOCITY]: Math.round(40 + 70 * Math.sin((Math.PI * i) / (melodyPitches.length - 1))),
  })),
];

// Plot: reads only data and the constants above
const notes = data.filter((d) => [START, DURATION, PITCH].every((k) => d[k] != null));
const minPitch = Math.min(...notes.map((d) => d[PITCH]));
const maxPitch = Math.max(...notes.map((d) => d[PITCH]));
const maxEnd = Math.max(...notes.map((d) => d[START] + d[DURATION]));
const MEASURES = Math.ceil(maxEnd / BEATS_PER_MEASURE);
const TOTAL_BEATS = MEASURES * BEATS_PER_MEASURE;
const maxVelocity = Math.max(...data.map((d) => d[VELOCITY] ?? 0), 127);

function noteName(pitch) {
  const octave = Math.floor(pitch / 12) - 1;
  return NOTE_NAMES[pitch % 12] + octave;
}

function hexToRgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

const [inkR, inkG, inkB] = hexToRgb(t.ink);
const blackKeyRowFill = `rgba(${inkR}, ${inkG}, ${inkB}, 0.05)`;

// velocity -> Imprint diverging marks ramp: soft (low) is blue, loud (high) is red
function velocityColor(velocity) {
  if (velocity == null) return t.inkSoft;
  const pos = 1 - velocity / maxVelocity;
  const stops = t.divMarks;
  let i = 0;
  while (i < stops.length - 2 && pos > stops[i + 1][0]) i++;
  const [p0, c0] = stops[i];
  const [p1, c1] = stops[i + 1];
  const frac = Math.min(1, Math.max(0, (pos - p0) / (p1 - p0)));
  const a = hexToRgb(c0);
  const b = hexToRgb(c1);
  const c = a.map((v, k) => Math.round(v + (b[k] - v) * frac));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}

const velocities = data.map((d) => d[VELOCITY]).filter((v) => v != null);
const keyVelocities = [0, 1, 2, 3, 4].map((i) =>
  Math.round(Math.min(...velocities) + (i * (Math.max(...velocities) - Math.min(...velocities))) / 4),
);

// Row geometry: fixed margins give a known plot height, so a note's line is as thick as its row
const MARGIN = { top: 70, right: 30, bottom: 80, left: 90 };
const rowPx = (window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom) / (maxPitch - minPitch + 2);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // butt caps keep each note's ends exactly at its onset and end beat
      load() {
        this.series.forEach((s) => s.graph && s.graph.attr({ "stroke-linecap": "butt" }));
      },
    },
    marginTop: MARGIN.top,
    marginRight: MARGIN.right,
    marginBottom: MARGIN.bottom,
    marginLeft: MARGIN.left,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "piano-roll-midi · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: "Beat", style: { color: t.inkSoft, fontSize: "16px" } },
    min: -0.5,
    max: TOTAL_BEATS + 0.5,
    tickInterval: 1,
    gridLineWidth: 1,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return this.value % BEATS_PER_MEASURE === 0 ? String(this.value) : "";
      },
    },
    plotLines: Array.from({ length: MEASURES + 1 }, (_, m) => ({
      value: m * BEATS_PER_MEASURE,
      color: t.inkSoft,
      width: m % 2 === 0 ? 2 : 1,
      zIndex: 1,
    })),
  },
  yAxis: {
    title: { text: PITCH, style: { color: t.inkSoft, fontSize: "16px" } },
    min: minPitch - 1,
    max: maxPitch + 1,
    tickInterval: 1,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return BLACK_KEY_CLASSES.includes(this.value % 12) ? "" : noteName(this.value);
      },
    },
    plotBands: Array.from(
      { length: maxPitch - minPitch + 3 },
      (_, i) => minPitch - 1 + i,
    ).map((pitch) => ({
      from: pitch - 0.5,
      to: pitch + 0.5,
      color: BLACK_KEY_CLASSES.includes(((pitch % 12) + 12) % 12) ? blackKeyRowFill : "transparent",
      zIndex: 0,
    })),
  },
  legend: {
    enabled: true,
    layout: "horizontal",
    align: "right",
    verticalAlign: "top",
    floating: true,
    y: 30,
    symbolWidth: 28,
    symbolHeight: 14,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
  },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false },
    line: {
      lineWidth: rowPx * 0.8,
      linecap: "butt",
      marker: { enabled: false },
      states: { inactive: { opacity: 1 } },
    },
  },
  // One line series per note: it runs from the onset to the end of the note at the note's pitch
  series: [
    // empty series whose only job is the soft-to-loud velocity key in the legend
    ...keyVelocities.map((v, i) => ({
      type: "line",
      data: [],
      color: velocityColor(v),
      showInLegend: true,
      name: i === 0 ? `${VELOCITY} ${v} (soft)` : i === keyVelocities.length - 1 ? `${v} (loud)` : `${v}`,
    })),
    ...notes.map((d) => ({
    data: [
      [d[START], d[PITCH]],
      [d[START] + d[DURATION], d[PITCH]],
    ],
    color: velocityColor(d[VELOCITY]),
    showInLegend: false,
  })),
  ],
});
