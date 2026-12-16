// anyplot.ai
// heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (seconds)";  // role: time
const PITCH_CLASS = "Pitch Class";  // role: pitch_class
const ENERGY = "Energy";  // role: energy
const CHORD = "Chord";  // role: extra

// Data: replace this block with your own records, one object per row (deterministic chord simulation)
const data = (() => {
  const pitchNames = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
  const chords = [
    { label: "C maj", profile: [0.90, 0.05, 0.05, 0.05, 0.76, 0.05, 0.05, 0.82, 0.05, 0.05, 0.05, 0.05] }, // C E G
    { label: "G maj", profile: [0.05, 0.05, 0.76, 0.05, 0.05, 0.05, 0.05, 0.90, 0.05, 0.05, 0.05, 0.79] }, // G B D
    { label: "A min", profile: [0.70, 0.05, 0.05, 0.05, 0.73, 0.05, 0.05, 0.05, 0.05, 0.88, 0.05, 0.05] }, // A C E
    { label: "F maj", profile: [0.66, 0.05, 0.05, 0.05, 0.05, 0.88, 0.05, 0.05, 0.05, 0.74, 0.05, 0.05] }, // F A C
  ];
  const numFrames = 80;
  let seed = 42;
  const lcg = () => { seed = (seed * 1664525 + 1013904223) & 0xffffffff; return (seed >>> 0) / 4294967295; };
  const rows = [];
  for (let f = 0; f < numFrames; f++) {
    const chord = chords[Math.floor(f / 20) % chords.length];
    pitchNames.forEach((name, p) => {
      rows.push({
        [TIME]: Math.round(f * 10) / 100,
        [PITCH_CLASS]: name,
        [ENERGY]: Math.min(1, Math.max(0, chord.profile[p] + (lcg() - 0.5) * 0.10)),
        [CHORD]: chord.label,
      });
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
// the color at v (0..1) along the theme's [position, hex] field stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// a row without a time has no place on the axis
const timed = data.filter((d) => d[TIME] != null);
const times = [...new Set(timed.map((d) => d[TIME]))];
const pitches = [...new Set(timed.map((d) => d[PITCH_CLASS]))];
const frameDur = times.length > 1 ? times[1] - times[0] : 1;
const tEnd = times[times.length - 1] + frameDur;

// One stacked dataset per time frame: a column of 12 equal-width bars, one per pitch class
const datasets = times.map((time) => {
  const frame = pitches.map((p) => timed.find((d) => d[TIME] === time && d[PITCH_CLASS] === p));
  return {
    label: `${time.toFixed(1)} s`,
    data: frame.map(() => frameDur),
    backgroundColor: frame.map((d) => rampAt(t.seqFields, d?.[ENERGY])),
    borderColor: t.pageBg,
    borderWidth: { top: 0.8, bottom: 0.8, left: 0, right: 0 },
    borderSkipped: false,
    barPercentage: 1,
    categoryPercentage: 1,
  };
});

// Chord spans: consecutive frames that share a chord label
const spans = [];
times.forEach((time) => {
  const label = timed.find((d) => d[TIME] === time)[CHORD];
  const last = spans[spans.length - 1];
  if (last && last.label === label) last.end = time + frameDur;
  else spans.push({ label, start: time, end: time + frameDur });
});

// Plugin: chord headers, chord-change rules and the color bar
const chromagramPlugin = {
  id: "chromagram",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const { x: xScale, y: yScale } = chart.scales;

    // Chord-change rules
    ctx.save();
    ctx.globalAlpha = 0.55;
    ctx.strokeStyle = t.pageBg;
    ctx.lineWidth = 2;
    spans.slice(1).forEach((s) => {
      const x = xScale.getPixelForValue(s.start);
      ctx.beginPath();
      ctx.moveTo(x, yScale.top);
      ctx.lineTo(x, yScale.bottom);
      ctx.stroke();
    });
    ctx.restore();

    // Chord headers above each span
    ctx.fillStyle = t.ink;
    ctx.font = "bold 14px system-ui, sans-serif";
    ctx.textAlign = "center";
    spans.forEach((s) => {
      ctx.fillText(s.label, (xScale.getPixelForValue(s.start) + xScale.getPixelForValue(s.end)) / 2, yScale.top - 8);
    });

    // Color bar
    const cbX = xScale.right + 22;
    const cbY = yScale.top;
    const cbH = yScale.bottom - yScale.top;
    const cbW = 16;
    const grad = ctx.createLinearGradient(0, cbY + cbH, 0, cbY);
    for (let i = 0; i <= 20; i++) grad.addColorStop(i / 20, rampAt(t.seqFields, i / 20));
    ctx.fillStyle = grad;
    ctx.fillRect(cbX, cbY, cbW, cbH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 0.5;
    ctx.strokeRect(cbX, cbY, cbW, cbH);

    // Color bar ticks
    ctx.fillStyle = t.inkSoft;
    ctx.font = "12px system-ui, sans-serif";
    ctx.textAlign = "left";
    for (let i = 0; i <= 4; i++) {
      const v = i / 4;
      ctx.fillText(v.toFixed(2), cbX + cbW + 4, cbY + cbH - v * cbH + 4);
    }

    // Color bar title (rotated)
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "13px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.translate(cbX + cbW + 46, cbY + cbH / 2);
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
    layout: {
      padding: { top: 10, right: 110, bottom: 10, left: 10 },
    },
    plugins: {
      title: {
        display: true,
        text: "heatmap-chromagram · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { bottom: 28 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        stacked: true,
        min: 0,
        max: tEnd,
        title: { display: true, text: TIME, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1, callback: (v) => `${v.toFixed(1)}s` },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "category",
        stacked: true,
        reverse: true,
        title: { display: true, text: PITCH_CLASS, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, autoSkip: false },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
