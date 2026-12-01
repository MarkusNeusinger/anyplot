// anyplot.ai
// feynman-basic: Feynman Diagram for Particle Interactions
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-01

const t = window.ANYPLOT_TOKENS;

// Imprint palette: fermion=green, photon=lavender, gluon=blue, scalar boson=ochre
const FERMION_COLOR = t.palette[0]; // #009E73
const PHOTON_COLOR = t.palette[1]; // #C475FD
const GLUON_COLOR = t.palette[2]; // #4467A3
const BOSON_COLOR = t.palette[3]; // #BD8233

// One process, gg -> H -> gamma gamma, showing all four line types:
// gluons (curly) enter a top-quark loop, a Higgs (dashed) links it to a second
// top-quark loop, and photons (wavy) leave. Quark loops run in one direction.

// Data
const vertices = [
  { x: 2.6, y: 5.0 }, // A: g + t t̄ (top-left corner of loop 1)
  { x: 2.6, y: 2.0 }, // B: g + t t̄ (bottom-left corner of loop 1)
  { x: 4.4, y: 3.5 }, // C: t t̄ + H
  { x: 5.6, y: 3.5 }, // D: H + t t̄
  { x: 7.4, y: 5.0 }, // E: t t̄ + γ
  { x: 7.4, y: 2.0 }, // F: t t̄ + γ
];

const propagators = [
  // incoming gluons
  { from: [0.8, 6.1], to: [2.6, 5.0], type: "gluon", label: "g", labelAt: [0.55, 6.25] },
  { from: [0.8, 0.9], to: [2.6, 2.0], type: "gluon", label: "g", labelAt: [0.55, 0.75] },
  // top-quark loop 1 (counter-clockwise)
  { from: [2.6, 5.0], to: [2.6, 2.0], type: "fermion", label: "t", labelAt: [2.35, 3.5] },
  { from: [2.6, 2.0], to: [4.4, 3.5], type: "fermion", label: "t", labelAt: [3.75, 2.55] },
  { from: [4.4, 3.5], to: [2.6, 5.0], type: "fermion", label: "t", labelAt: [3.75, 4.45] },
  // Higgs
  { from: [4.4, 3.5], to: [5.6, 3.5], type: "boson", label: "H", labelAt: [5.0, 3.85] },
  // top-quark loop 2 (counter-clockwise)
  { from: [5.6, 3.5], to: [7.4, 2.0], type: "fermion", label: "t", labelAt: [6.25, 2.55] },
  { from: [7.4, 2.0], to: [7.4, 5.0], type: "fermion", label: "t", labelAt: [7.65, 3.5] },
  { from: [7.4, 5.0], to: [5.6, 3.5], type: "fermion", label: "t", labelAt: [6.25, 4.45] },
  // outgoing photons
  { from: [7.4, 5.0], to: [9.4, 6.1], type: "photon", label: "γ", labelAt: [9.65, 6.25] },
  { from: [7.4, 2.0], to: [9.4, 0.9], type: "photon", label: "γ", labelAt: [9.65, 0.75] },
];

const colorOf = { fermion: FERMION_COLOR, photon: PHOTON_COLOR, gluon: GLUON_COLOR, boson: BOSON_COLOR };
const X_MAX = 10;
const Y_MAX = 6.6;

// Unit scale: both axes share one pixels-per-unit value, so waves and loops keep their shape
const SIZE = window.ANYPLOT_SIZE;
const TOP_PAD = 100; // chart title block
const BOTTOM_PAD = 70; // "time" axis title block
const unit = (SIZE.height - TOP_PAD - BOTTOM_PAD) / Y_MAX;
const sidePad = (SIZE.width - unit * X_MAX) / 2;

// Path points for one propagator, sampled in data units, ending with a null gap
function lineSegment({ from, to, type }) {
  const dx = to[0] - from[0], dy = to[1] - from[1];
  const len = Math.hypot(dx, dy);
  const ux = dx / len, uy = dy / len;
  const at = (s, p) => ({ x: from[0] + ux * s - uy * p, y: from[1] + uy * s + ux * p });
  const pts = [];
  if (type === "photon") {
    const cycles = Math.round(len / 0.32);
    for (let i = 0; i <= cycles * 24; i++) pts.push(at((i / (cycles * 24)) * len, 0.085 * Math.sin((i / 24) * 2 * Math.PI)));
  } else if (type === "gluon") {
    const loops = Math.round(len / 0.26), v = len / (2 * Math.PI * loops);
    for (let i = 0; i <= loops * 36; i++) {
      const th = (i / 36) * 2 * Math.PI;
      pts.push(at(v * th - 1.75 * v * Math.sin(th), 2.4 * v * (Math.cos(th) - 1)));
    }
  } else {
    pts.push(at(0, 0), at(len, 0));
  }
  return [...pts, { x: null, y: null }];
}

const styled = (type, extra = {}) => ({
  type: "scatter",
  showLine: true,
  pointRadius: 0,
  borderColor: colorOf[type],
  borderWidth: 3.5,
  tension: 0,
  borderJoin: "round",
  data: propagators.filter((p) => p.type === type).flatMap(lineSegment),
  order: 3,
  ...extra,
});

// Arrowheads: one triangle marker on each fermion midpoint, rotated along its line
const fermions = propagators.filter((p) => p.type === "fermion");
const arrows = {
  type: "scatter",
  data: fermions.map((p) => ({ x: (p.from[0] + p.to[0]) / 2, y: (p.from[1] + p.to[1]) / 2 })),
  pointStyle: "triangle",
  pointRadius: 11,
  pointRotation: fermions.map((p) => (Math.atan2(p.to[0] - p.from[0], p.to[1] - p.from[1]) * 180) / Math.PI),
  backgroundColor: FERMION_COLOR,
  borderWidth: 0,
  order: 2,
};

// Time direction: dashed arrow left to right along the bottom
const TIME_Y = 0.2;
const timeArrow = {
  type: "scatter",
  showLine: true,
  data: [{ x: 1.5, y: TIME_Y }, { x: 8.5, y: TIME_Y }],
  borderColor: t.inkSoft,
  borderWidth: 1.5,
  borderDash: [5, 5],
  pointStyle: "triangle",
  pointRadius: [0, 8],
  pointRotation: 90,
  backgroundColor: t.inkSoft,
  order: 3,
};

const vertexDots = {
  type: "scatter",
  data: vertices,
  pointRadius: 6,
  backgroundColor: t.ink,
  borderWidth: 0,
  order: 1,
};

// Particle symbols beside their own lines (Chart.js core has no data-label feature)
const labelPlugin = {
  id: "particleLabels",
  beforeDraw(chart) {
    chart.ctx.fillStyle = t.pageBg;
    chart.ctx.fillRect(0, 0, chart.width, chart.height);
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "bold 20px 'Helvetica Neue', Helvetica, Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    propagators.forEach((p) => {
      ctx.fillStyle = colorOf[p.type];
      ctx.fillText(p.label, scales.x.getPixelForValue(p.labelAt[0]), scales.y.getPixelForValue(p.labelAt[1]));
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  data: {
    datasets: [styled("fermion"), styled("photon"), styled("gluon"), styled("boson", { borderDash: [10, 7] }), arrows, timeArrow, vertexDots],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    events: [],
    plugins: {
      title: {
        display: true,
        text: "feynman-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 20, bottom: 14 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        min: 0,
        max: X_MAX,
        grid: { display: false },
        border: { display: false },
        ticks: { display: false },
        title: { display: true, text: "time", color: t.inkSoft, font: { size: 18, style: "italic" }, padding: { top: 6 } },
      },
      y: { min: 0, max: Y_MAX, display: false },
    },
    layout: { padding: { left: sidePad, right: sidePad, top: 0, bottom: 10 } },
  },
  plugins: [labelPlugin],
});
