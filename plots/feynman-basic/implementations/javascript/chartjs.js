// anyplot.ai
// feynman-basic: Feynman Diagram for Particle Interactions
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-01

const t = window.ANYPLOT_TOKENS;

// Imprint palette: fermion=green, photon=lavender, gluon=blue, scalar boson=ochre
const KIND_COLOR = {
  fermion: t.palette[0], // #009E73
  photon: t.palette[1], // #C475FD
  gluon: t.palette[2], // #4467A3
  boson: t.palette[3], // #BD8233
};
const KIND_DASH = { boson: [10, 7] }; // scalar bosons are dashed, every other line is solid

// Columns: one row per propagator of gg -> H -> gamma gamma; each holds an object (particles: type and label, vertices: from and to as schematic x, y, propagators: arrow flag and label position)
const PARTICLES = "particles"; // role: particles
const VERTICES = "vertices"; // role: vertices
const PROPAGATORS = "propagators"; // role: propagators

// Data: gluons (curly) enter a top-quark loop, a Higgs (dashed) links it to a
// second top-quark loop, and photons (wavy) leave. Quark loops run in one direction.
const row = (label, type, from, to, labelAt, arrow) => ({
  [PARTICLES]: { type, label },
  [VERTICES]: { from, to },
  [PROPAGATORS]: { arrow, labelAt },
});
const data = [
  row("g", "gluon", [0.8, 6.1], [2.6, 5.0], [0.55, 6.25], false),
  row("g", "gluon", [0.8, 0.9], [2.6, 2.0], [0.55, 0.75], false),
  row("t", "fermion", [2.6, 5.0], [2.6, 2.0], [2.4, 3.5], true),
  row("t", "fermion", [2.6, 2.0], [4.4, 3.5], [3.75, 2.6], true),
  row("t", "fermion", [4.4, 3.5], [2.6, 5.0], [3.75, 4.4], true),
  row("H", "boson", [4.4, 3.5], [5.6, 3.5], [5.0, 3.85], false),
  row("t", "fermion", [5.6, 3.5], [7.4, 2.0], [6.25, 2.6], true),
  row("t", "fermion", [7.4, 2.0], [7.4, 5.0], [7.6, 3.5], true),
  row("t", "fermion", [7.4, 5.0], [5.6, 3.5], [6.25, 4.4], true),
  row("γ", "photon", [7.4, 5.0], [9.4, 6.1], [9.6, 6.25], false),
  row("γ", "photon", [7.4, 2.0], [9.4, 0.9], [9.6, 0.75], false),
];

// Plot: reads only data and the constants above
const X_MAX = Math.ceil(Math.max(...data.flatMap((d) => [d[VERTICES].to[0], d[PROPAGATORS].labelAt[0]])) + 0.4);
const Y_MAX = Math.ceil(Math.max(...data.flatMap((d) => [d[VERTICES].from[1], d[PROPAGATORS].labelAt[1]])) + 0.8);
const { width: W, height: H } = window.ANYPLOT_SIZE;
const SX = (W - 120) / X_MAX; // approximate pixels per data unit, to draw waves at a fixed pixel size
const SY = (H - 110) / Y_MAX;

// Path of a wavy or curly line from (x1,y1) to (x2,y2), built in pixel-like space and mapped back
function wavePath(d, curly) {
  const p1 = [d[VERTICES].from[0] * SX, d[VERTICES].from[1] * SY];
  const dx = d[VERTICES].to[0] * SX - p1[0], dy = d[VERTICES].to[1] * SY - p1[1];
  const len = Math.hypot(dx, dy), ux = dx / len, uy = dy / len;
  const cycles = Math.max(curly ? 4 : 1, Math.round(len / (curly ? 28 : 24)));
  const pitch = len / (2 * Math.PI * cycles), radius = 2.3 * pitch;
  const steps = cycles * 72;
  return Array.from({ length: steps + 1 }, (_, i) => {
    const th = (2 * Math.PI * cycles * i) / steps;
    const along = curly ? pitch * th - radius * Math.sin(th) : (len * i) / steps;
    const across = curly ? radius * (1 - Math.cos(th)) : 10 * Math.sin(th);
    return { x: (p1[0] + ux * along - uy * across) / SX, y: (p1[1] + uy * along + ux * across) / SY };
  });
}

const midpoint = (d) => ({ x: (d[VERTICES].from[0] + d[VERTICES].to[0]) / 2, y: (d[VERTICES].from[1] + d[VERTICES].to[1]) / 2, d });
const pathOf = (d) =>
  d[PARTICLES].type === "photon" ? wavePath(d, false)
  : d[PARTICLES].type === "gluon" ? wavePath(d, true)
  : [{ x: d[VERTICES].from[0], y: d[VERTICES].from[1] }, { x: d[VERTICES].to[0], y: d[VERTICES].to[1] }];

// A vertex is any point where two or more propagators meet
const ends = data.flatMap((d) => [`${d[VERTICES].from[0]},${d[VERTICES].from[1]}`, `${d[VERTICES].to[0]},${d[VERTICES].to[1]}`]);
const vertices = [...new Set(ends)]
  .filter((p) => ends.filter((e) => e === p).length > 1)
  .map((p) => { const [x, y] = p.split(",").map(Number); return { x, y }; });

const propagators = data.map((d) => ({
  data: pathOf(d),
  borderColor: KIND_COLOR[d[PARTICLES].type],
  borderWidth: 3.5,
  borderJoinStyle: "round",
  borderCapStyle: "round",
  borderDash: KIND_DASH[d[PARTICLES].type] ?? [],
  pointRadius: 0,
  showLine: true,
  tension: 0,
  order: 3,
}));

// One filled triangle at the middle of each fermion line, turned along the line (screen space)
const arrows = {
  data: data.filter((d) => d[PROPAGATORS].arrow).map(midpoint),
  showLine: false,
  backgroundColor: KIND_COLOR.fermion,
  borderWidth: 0,
  pointStyle: "triangle",
  pointRadius: 9,
  pointRotation: (c) => {
    const { x, y } = c.chart.scales;
    const d = c.raw.d;
    return (Math.atan2(x.getPixelForValue(d[VERTICES].to[0]) - x.getPixelForValue(d[VERTICES].from[0]), -(y.getPixelForValue(d[VERTICES].to[1]) - y.getPixelForValue(d[VERTICES].from[1]))) * 180) / Math.PI;
  },
  order: 2,
};

const vertexDots = { data: vertices, showLine: false, backgroundColor: t.ink, borderWidth: 0, pointRadius: 6, order: 1 };

// Dashed arrow along the bottom: time runs left to right
const TIME_Y = 0.4;
const timeArrow = {
  data: [{ x: 1.5, y: TIME_Y }, { x: 8.5, y: TIME_Y }],
  showLine: true,
  borderColor: t.inkSoft,
  borderWidth: 1.5,
  borderDash: [5, 5],
  backgroundColor: t.inkSoft,
  pointStyle: "triangle",
  pointRadius: [0, 8],
  pointRotation: 90,
  order: 4,
};

// Particle symbols and the time caption: Chart.js has no text marks
const labelPlugin = {
  id: "particleLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "bold 20px 'Helvetica Neue', Helvetica, Arial, sans-serif";
    data.forEach((d) => {
      ctx.fillStyle = KIND_COLOR[d[PARTICLES].type];
      ctx.fillText(d[PARTICLES].label, x.getPixelForValue(d[PROPAGATORS].labelAt[0]), y.getPixelForValue(d[PROPAGATORS].labelAt[1]));
    });
    ctx.font = "italic 18px 'Helvetica Neue', Helvetica, Arial, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "top";
    ctx.fillText("time", x.getPixelForValue(5), y.getPixelForValue(TIME_Y) + 10);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...propagators, arrows, vertexDots, timeArrow] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    clip: false,
    plugins: {
      title: {
        display: true,
        text: "feynman-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 20, bottom: 14 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { min: 0, max: X_MAX, display: false },
      y: { min: 0, max: Y_MAX, display: false },
    },
    layout: { padding: { left: 60, right: 60, top: 10, bottom: 30 } },
  },
  plugins: [labelPlugin],
});
