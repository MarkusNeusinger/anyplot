// anyplot.ai
// heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Imprint sequential ramp (fields stops) sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// C–G–Am–F progression, one second (20 frames) per chord
const progression = [
  { name: "C", tones: ["C", "E", "G"] },
  { name: "G", tones: ["D", "G", "B"] },
  { name: "Am", tones: ["C", "E", "A"] },
  { name: "F", tones: ["C", "F", "A"] },
];
const pitchClasses = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
// Deterministic LCG for reproducible noise (seed 42)
let seed = 42;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};

// Columns: set these to your data's column names
const TIME = "Time (seconds)"; // role: time
const PITCH = "Pitch class"; // role: pitch_class
const ENERGY = "Chroma energy"; // role: energy

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 80 }, (_, f) => f).flatMap((f) =>
  pitchClasses.map((pc) => {
    const isTone = progression[Math.floor(f / 20)].tones.includes(pc);
    const energy = isTone ? 0.55 + lcg() * 0.45 : lcg() * 0.18;
    return { [TIME]: f * 0.05, [PITCH]: pc, [ENERGY]: Math.round(energy * 1000) / 1000 };
  })
);

// Plot: reads only data and the constants above
const times = [...new Set(data.map((d) => d[TIME]))];
const pitches = [...new Set(data.map((d) => d[PITCH]))];
const maxEnergy = Math.max(...data.map((d) => d[ENERGY]).filter((v) => v != null));
const cells = data.map((d) => [times.indexOf(d[TIME]), pitches.indexOf(d[PITCH]), d[ENERGY]]);

// Tick label only at whole seconds
const timeLabels = times.map((s) => (s != null && Math.abs(s - Math.round(s)) < 1e-9 ? `${s.toFixed(1)}s` : ""));

// Chord sections: the progression spreads evenly over the frames
const framesPerChord = times.length / progression.length;
const sections = progression.map((c, i) => ({ name: c.name, start: i * framesPerChord, end: (i + 1) * framesPerChord - 1 }));

// Graphic overlay in CSS-px space of the mount, aligned to the grid
const { width: W, height: H } = window.ANYPLOT_SIZE;
const grid = { left: 82, right: 118, top: 112, bottom: 80 };
const gLeft = grid.left;
const gTop = grid.top;
const gBottom = H - grid.bottom;
const frameW = (W - grid.left - grid.right) / times.length;

const labelGraphics = sections.map((s) => ({
  type: "text",
  style: {
    text: s.name,
    fill: t.ink,
    fontSize: 15,
    fontWeight: "bold",
    textAlign: "center",
    textVerticalAlign: "bottom",
  },
  x: gLeft + frameW * ((s.start + s.end + 1) / 2),
  y: gTop - 5,
}));

const boundaryGraphics = sections.slice(1).map((s) => ({
  type: "line",
  shape: { x1: gLeft + frameW * s.start, y1: gTop, x2: gLeft + frameW * s.start, y2: gBottom },
  style: { stroke: t.inkSoft, lineWidth: 1, lineDash: [4, 3], opacity: 0.55 },
}));

// Color bar title naming the energy scale, centered above the bar
const scaleTitle = {
  type: "text",
  style: { text: ENERGY.replace(" ", "\n"), fill: t.inkSoft, fontSize: 15, fontWeight: "bold", textAlign: "center", textVerticalAlign: "bottom" },
  x: W - 47,
  y: H / 2 - 145,
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",

  title: {
    text: "heatmap-chromagram · javascript · echarts · anyplot.ai",
    subtext: "C–G–Am–F chord progression  |  4 seconds, 80 analysis frames",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },

  grid,

  xAxis: {
    type: "category",
    data: timeLabels,
    name: TIME,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 0 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  yAxis: {
    type: "category",
    data: pitches,
    name: PITCH,
    nameLocation: "middle",
    nameGap: 58,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  visualMap: {
    min: 0,
    max: maxEnergy,
    calculable: false,
    orient: "vertical",
    right: 18,
    top: "center",
    itemWidth: 22,
    itemHeight: 220,
    inRange: { color: ramp },
    text: [maxEnergy.toFixed(2), "0.00"],
    textGap: 8,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },

  graphic: [...labelGraphics, ...boundaryGraphics, scaleTitle],

  series: [
    {
      type: "heatmap",
      name: ENERGY,
      data: cells,
      itemStyle: { borderWidth: 0.5, borderColor: t.pageBg },
      emphasis: { disabled: true },
    },
  ],
});
