// anyplot.ai
// heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants: chord progression, one chord per two seconds, and a fixed-seed generator for the chroma noise
const PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const CHORDS = [
  { name: "C maj", profile: { C: 0.9, E: 0.76, G: 0.82 } },
  { name: "G maj", profile: { G: 0.9, B: 0.79, D: 0.76 } },
  { name: "A min", profile: { A: 0.88, C: 0.7, E: 0.73 } },
  { name: "F maj", profile: { F: 0.88, A: 0.74, C: 0.66 } },
];
let seed = 42;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) & 0xffffffff;
  return (seed >>> 0) / 4294967295;
};

// Columns: set these to your data's column names
const TIME = "Time (seconds)"; // role: time
const PITCH = "Pitch class"; // role: pitch_class
const ENERGY = "Energy"; // role: energy

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 80 }, (_, f) => f).flatMap((f) =>
  PITCH_CLASSES.map((pc) => ({
    [TIME]: f / 10,
    [PITCH]: pc,
    [ENERGY]: Math.round(Math.min(1, Math.max(0, (CHORDS[Math.floor(f / 20) % CHORDS.length].profile[pc] ?? 0.05) + (lcg() - 0.5) * 0.1)) * 1000) / 1000,
  })),
);

// Plot: reads only data and the constants above
const times = [...new Set(data.map((d) => d[TIME]))].sort((a, b) => a - b);
const pitches = [...new Set(data.map((d) => d[PITCH]))];
const frame = times.length > 1 ? (times[times.length - 1] - times[0]) / (times.length - 1) : 1;
const energies = data.map((d) => d[ENERGY]).filter((v) => v != null);
const lo = Math.min(...energies);
const hi = Math.max(...energies);

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorOf = (v) => rampAt(t.seqFields, hi > lo ? (v - lo) / (hi - lo) : 0);

// One stacked horizontal bar per pitch class; one dataset per time frame supplies one cell of each bar
const datasets = times.map((time) => ({
  label: String(time),
  data: pitches.map(() => frame),
  backgroundColor: pitches.map((pc) => {
    const row = data.find((d) => d[TIME] === time && d[PITCH] === pc);
    return row ? colorOf(row[ENERGY]) : "transparent";
  }),
  borderColor: t.pageBg,
  borderWidth: { top: 0.8, bottom: 0.8, left: 0, right: 0 },
  borderSkipped: false,
  barPercentage: 1,
  categoryPercentage: 1,
}));

// Chord spans: two seconds per chord, labelled from the progression above
const spans = CHORDS.map((c, i) => ({ name: c.name, start: times[0] + i * 20 * frame, end: times[0] + (i + 1) * 20 * frame }))
  .filter((s) => s.start <= times[times.length - 1]);

// Plugin: chord labels and change markers over the cells, plus a colorbar in the right padding
const chromagramPlugin = {
  id: "chromagram",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const { x: xScale, y: yScale } = chart.scales;

    ctx.save();
    ctx.globalAlpha = 0.55;
    ctx.strokeStyle = t.pageBg;
    ctx.lineWidth = 2;
    for (const s of spans.slice(1)) {
      const x = xScale.getPixelForValue(s.start);
      ctx.beginPath();
      ctx.moveTo(x, yScale.top);
      ctx.lineTo(x, yScale.bottom);
      ctx.stroke();
    }
    ctx.restore();

    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "bold 16px system-ui, sans-serif";
    ctx.textAlign = "center";
    for (const s of spans) {
      const cx = (xScale.getPixelForValue(s.start) + xScale.getPixelForValue(s.end)) / 2;
      ctx.fillText(s.name, cx, yScale.top - 10);
    }
    ctx.restore();

    ctx.save();
    const cbX = xScale.right + 24;
    const cbY = yScale.top;
    const cbH = yScale.bottom - yScale.top;
    const cbW = 22;
    const grad = ctx.createLinearGradient(0, cbY + cbH, 0, cbY);
    for (let i = 0; i <= 20; i++) grad.addColorStop(i / 20, rampAt(t.seqFields, i / 20));
    ctx.fillStyle = grad;
    ctx.fillRect(cbX, cbY, cbW, cbH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 0.5;
    ctx.strokeRect(cbX, cbY, cbW, cbH);

    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px system-ui, sans-serif";
    ctx.textAlign = "left";
    for (let i = 0; i <= 4; i++) {
      const v = i / 4;
      ctx.fillText((lo + v * (hi - lo)).toFixed(2), cbX + cbW + 6, cbY + cbH - v * cbH + 5);
    }

    ctx.fillStyle = t.ink;
    ctx.font = "16px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.translate(cbX + cbW + 62, cbY + cbH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(ENERGY, 0, 0);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: { labels: pitches, datasets },
  plugins: [chromagramPlugin],
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 120, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-chromagram · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { bottom: 32 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        stacked: true,
        min: times[0],
        max: times[times.length - 1] + frame,
        title: { display: true, text: TIME, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${Number(v.toFixed(1))}s` },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        stacked: true,
        title: { display: true, text: PITCH, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
