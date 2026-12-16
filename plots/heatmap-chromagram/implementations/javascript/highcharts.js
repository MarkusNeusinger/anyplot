// anyplot.ai
// heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: time
const PITCH = "Pitch class"; // role: pitch_class
const ENERGY = "Energy"; // role: energy

// Chord progression I-V-vi-IV in C: name and chord tones (pitch class indices)
const CHORDS = [
  { name: "C maj", tones: [0, 4, 7] },
  { name: "G maj", tones: [7, 11, 2] },
  { name: "Am", tones: [9, 0, 4] },
  { name: "F maj", tones: [5, 9, 0] },
];
const PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const FRAMES_PER_CHORD = 20;
const FRAME_SECONDS = 0.1;

// Deterministic LCG PRNG
let seed = 42;
function rand() {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
}

// Data: one record per frame and pitch class; chord tones are strong with an
// attack/decay envelope at chord boundaries, the other classes carry leakage
const data = CHORDS.flatMap((chord, ci) =>
  Array.from({ length: FRAMES_PER_CHORD }, (_, phi) => {
    const frame = ci * FRAMES_PER_CHORD + phi;
    const env = phi < 2 ? 0.65 + 0.175 * phi : phi > 17 ? 1.0 - 0.15 * (phi - 17) : 1.0;
    return PITCH_CLASSES.map((pc, p) => ({
      [TIME]: Math.round(frame * FRAME_SECONDS * 10) / 10,
      [PITCH]: pc,
      [ENERGY]: chord.tones.includes(p) ? Math.min(1.0, (0.6 + rand() * 0.35) * env) : 0.03 + rand() * 0.09,
    }));
  }).flat(),
);

// Plot: reads only data and the constants above
const pitches = [...new Set(data.map((d) => d[PITCH]))];
const times = [...new Set(data.map((d) => d[TIME]))];
const frameWidth = times[1] - times[0];
// Fixed margins make the plot width known, so each frame column gets its exact pixel width
const MARGIN_LEFT = 68;
const MARGIN_RIGHT = 120;
const plotWidth = window.ANYPLOT_SIZE.width - MARGIN_LEFT - MARGIN_RIGHT;
const duration =times[times.length - 1] + frameWidth;
const chordSpan = duration / CHORDS.length;
const energyMax = Math.max(...data.map((d) => d[ENERGY]));
const energyTop = Math.ceil(energyMax * 10) / 10;

// Piecewise-linear lookup on the theme's fields stops [position, hex]
function rampColor(v) {
  const stops = t.seqFields;
  const k = Math.max(1, stops.findIndex((s) => s[0] >= v));
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const f = Math.min(1, Math.max(0, (v - p0) / (p1 - p0)));
  const ch = (hex, i) => parseInt(hex.slice(1 + 2 * i, 3 + 2 * i), 16);
  return "#" + [0, 1, 2].map((i) => Math.round(ch(c0, i) + (ch(c1, i) - ch(c0, i)) * f).toString(16).padStart(2, "0")).join("");
}

const axisTitle = { color: t.inkSoft, fontSize: "16px" };
const tickLabels = { color: t.inkSoft, fontSize: "14px" };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [70, MARGIN_RIGHT, 65, MARGIN_LEFT],
  },
  credits: { enabled: false },
  title: {
    text: "heatmap-chromagram · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: [{
    min: 0,
    max: duration,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 1,
    title: { text: TIME, style: axisTitle },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    tickLength: 5,
    labels: { style: tickLabels },
    plotLines: CHORDS.slice(1).map((c, i) => ({
      value: (i + 1) * chordSpan,
      color: t.inkSoft,
      width: 1,
      dashStyle: "ShortDash",
      zIndex: 5,
    })),
    plotBands: CHORDS.map((c, i) => ({
      from: i * chordSpan,
      to: (i + 1) * chordSpan,
      color: "transparent",
      label: {
        text: c.name,
        align: "center",
        verticalAlign: "top",
        y: -8,
        style: { color: t.ink, fontSize: "14px", fontWeight: "600" },
      },
    })),
  }, { visible: false, min: -0.5, max: 0.5, left: "102%", width: "1.2%" }],
  yAxis: [{
    min: 0,
    max: pitches.length,
    startOnTick: false,
    endOnTick: false,
    reversedStacks: false,
    tickPositions: pitches.map((_, i) => i + 0.5),
    gridLineWidth: 0,
    title: { text: PITCH, style: axisTitle },
    lineColor: t.inkSoft,
    lineWidth: 1,
    tickColor: t.inkSoft,
    tickLength: 5,
    labels: {
      style: tickLabels,
      formatter() {
        return pitches[Math.floor(this.value)];
      },
    },
  }, {
    // Color bar scale: Energy
    opposite: true,
    min: 0,
    max: energyTop,
    startOnTick: false,
    endOnTick: false,
    tickPositions: [0, energyTop / 2, energyTop],
    gridLineWidth: 0,
    title: { text: ENERGY, style: axisTitle },
    lineColor: t.inkSoft,
    lineWidth: 0.5,
    tickColor: t.inkSoft,
    labels: { style: tickLabels, format: "{value:.1f}" },
    offset: 48,
  }],
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
    column: {
      stacking: "normal",
      pointPadding: 0,
      groupPadding: 0,
      borderWidth: 0,
      borderRadius: 0,
      pointWidth: plotWidth / times.length + 0.5,
      enableMouseTracking: false,
      showInLegend: false,
    },
  },
  series: pitches.map((pc) => ({
    type: "column",
    name: pc,
    data: data
      .filter((d) => d[PITCH] === pc)
      .map((d) => ({ x: d[TIME] + frameWidth / 2, y: 1, color: rampColor(d[ENERGY] / energyTop) })),
  })).concat([{
    type: "column",
    name: ENERGY,
    xAxis: 1,
    yAxis: 1,
    data: [{ x: 0, y: energyTop }],
    color: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqFields },
    pointWidth: 16,
  }]),
});
