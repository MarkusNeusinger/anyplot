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
const TYPE_COLOR = { fermion: FERMION_COLOR, photon: PHOTON_COLOR, gluon: GLUON_COLOR, boson: BOSON_COLOR };

// Constants
const FERMION = "fermion";
const PHOTON = "photon";
const GLUON = "gluon";
const BOSON = "boson";
// Line style of each particle symbol
const TYPE_OF = { g: GLUON, t: FERMION, H: BOSON, "γ": PHOTON };

// Columns: set these to your data's column names
const PARTICLE = "Particle"; // role: particles
const VERTICES = "Vertices"; // role: vertices

// Data: one propagator per row, gg -> H -> gamma gamma. Gluons (curly) enter a
// top-quark loop, a Higgs (dashed) links it to a second loop, photons (wavy)
// leave. Fermion arrows run counter-clockwise around both loops.
const data = [
  { [PARTICLE]: "g", [VERTICES]: { from: [0.8, 6.1], to: [2.6, 5.0], labelAt: [0.55, 6.25] } },
  { [PARTICLE]: "g", [VERTICES]: { from: [0.8, 0.9], to: [2.6, 2.0], labelAt: [0.55, 0.75] } },
  { [PARTICLE]: "t", [VERTICES]: { from: [2.6, 5.0], to: [2.6, 2.0], labelAt: [2.35, 3.5] } },
  { [PARTICLE]: "t", [VERTICES]: { from: [2.6, 2.0], to: [4.4, 3.5], labelAt: [3.75, 2.55] } },
  { [PARTICLE]: "t", [VERTICES]: { from: [4.4, 3.5], to: [2.6, 5.0], labelAt: [3.75, 4.45] } },
  { [PARTICLE]: "H", [VERTICES]: { from: [4.4, 3.5], to: [5.6, 3.5], labelAt: [5.0, 3.9] } },
  { [PARTICLE]: "t", [VERTICES]: { from: [5.6, 3.5], to: [7.4, 2.0], labelAt: [6.25, 2.55] } },
  { [PARTICLE]: "t", [VERTICES]: { from: [7.4, 2.0], to: [7.4, 5.0], labelAt: [7.65, 3.5] } },
  { [PARTICLE]: "t", [VERTICES]: { from: [7.4, 5.0], to: [5.6, 3.5], labelAt: [6.25, 4.45] } },
  { [PARTICLE]: "γ", [VERTICES]: { from: [7.4, 5.0], to: [9.4, 6.1], labelAt: [9.6, 6.25] } },
  { [PARTICLE]: "γ", [VERTICES]: { from: [7.4, 2.0], to: [9.4, 0.9], labelAt: [9.6, 0.75] } },
];

// Plot: schematic units become pixel-like units (1 unit = 1 CSS px), so wave
// and curl shapes keep their proportions on both axes
const SX = 146;
const SY = 112;
const px = (x, y) => [x * SX, y * SY];

const WAVE_AMPLITUDE = 10;
const WAVELENGTH = 24;
const CURL_PERIOD = 34;
const CURL_RADIUS = 13;

// Photon: sine wave along the line, a whole number of wavelengths
const waveOffsets = (length) => {
  const waves = Math.max(1, Math.round(length / WAVELENGTH));
  const steps = Math.ceil(length / 2);
  return Array.from({ length: steps + 1 }, (_, i) => {
    const s = (i / steps) * length;
    return [s, WAVE_AMPLITUDE * Math.sin((2 * Math.PI * waves * s) / length)];
  });
};

// Gluon: prolate trochoid, a curled path whose loops cross back over themselves
const curlOffsets = (length) => {
  const loops = Math.max(3, Math.round(length / CURL_PERIOD));
  const r = length / loops / (2 * Math.PI);
  const steps = loops * 40;
  return Array.from({ length: steps + 1 }, (_, i) => {
    const phi = (i / steps) * 2 * Math.PI * loops;
    return [r * phi - CURL_RADIUS * Math.sin(phi), CURL_RADIUS * (1 - Math.cos(phi)) - CURL_RADIUS];
  });
};

// Rotate an (along, across) path onto the segment between two points
const onSegment = (offsets, [x1, y1], [x2, y2]) => {
  const length = Math.hypot(x2 - x1, y2 - y1);
  const [ux, uy] = [(x2 - x1) / length, (y2 - y1) / length];
  return offsets.map(([a, b]) => ({ x: x1 + a * ux - b * uy, y: y1 + a * uy + b * ux }));
};

// One dataset per line style; NaN rows break a dataset into separate segments
const segments = (type, path) =>
  data
    .filter((d) => TYPE_OF[d[PARTICLE]] === type)
    .flatMap((d) => [...path(px(...d[VERTICES].from), px(...d[VERTICES].to)), { x: NaN, y: NaN }]);

const lineDataset = (type, path, extra = {}) => ({
  data: segments(type, path),
  showLine: true,
  pointRadius: 0,
  borderColor: TYPE_COLOR[type],
  borderWidth: 3.5,
  borderJoinStyle: "round",
  borderCapStyle: "round",
  spanGaps: false,
  tension: 0,
  ...extra,
});
const straight = (a, b) => [{ x: a[0], y: a[1] }, { x: b[0], y: b[1] }];
const wavy = (kind) => (a, b) => onSegment(kind(Math.hypot(b[0] - a[0], b[1] - a[1])), a, b);

// Fermion arrowheads: triangles at each midpoint, turned along the line (a
// triangle points up at rotation 0 and rotates clockwise on screen)
const fermions = data.filter((d) => TYPE_OF[d[PARTICLE]] === FERMION);
const arrowAngle = (d) => {
  const [[x1, y1], [x2, y2]] = [d[VERTICES].from, d[VERTICES].to];
  return (Math.atan2(-(y2 - y1) * SY, (x2 - x1) * SX) * 180) / Math.PI + 90;
};

// Vertices: every end point where at least two propagators meet
const ends = data.flatMap((d) => [String(d[VERTICES].from), String(d[VERTICES].to)]);
const vertexKeys = [...new Set(ends.filter((k) => ends.filter((e) => e === k).length > 1))];

// Time arrow along the bottom
const [timeX1, timeY] = px(1.5, 0.4);
const [timeX2] = px(8.5, 0.4);

const labelPlugin = {
  id: "particleLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "bold 22px 'Helvetica Neue', Helvetica, Arial, sans-serif";
    data.forEach((d) => {
      const [x, y] = px(...d[VERTICES].labelAt);
      ctx.fillStyle = TYPE_COLOR[TYPE_OF[d[PARTICLE]]];
      ctx.fillText(d[PARTICLE], scales.x.getPixelForValue(x), scales.y.getPixelForValue(y));
    });
    ctx.font = "italic 20px 'Helvetica Neue', Helvetica, Arial, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "top";
    ctx.fillText("time", scales.x.getPixelForValue((timeX1 + timeX2) / 2), scales.y.getPixelForValue(timeY) + 12);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      lineDataset(FERMION, straight),
      lineDataset(GLUON, wavy(curlOffsets)),
      lineDataset(PHOTON, wavy(waveOffsets)),
      lineDataset(BOSON, straight, { borderDash: [12, 8] }),
      {
        data: fermions.map((d) => ({ x: ((d[VERTICES].from[0] + d[VERTICES].to[0]) / 2) * SX, y: ((d[VERTICES].from[1] + d[VERTICES].to[1]) / 2) * SY })),
        pointStyle: "triangle",
        pointRadius: 11,
        pointRotation: fermions.map(arrowAngle),
        backgroundColor: FERMION_COLOR,
        borderWidth: 0,
      },
      {
        data: vertexKeys.map((k) => {
          const [x, y] = k.split(",").map(Number);
          const [vx, vy] = px(x, y);
          return { x: vx, y: vy };
        }),
        pointStyle: "circle",
        pointRadius: 7,
        backgroundColor: t.ink,
        borderWidth: 0,
      },
      {
        data: [{ x: timeX1, y: timeY }, { x: timeX2 - 8, y: timeY }],
        showLine: true,
        pointRadius: 0,
        borderColor: t.inkSoft,
        borderWidth: 1.5,
        borderDash: [6, 6],
      },
      {
        data: [{ x: timeX2, y: timeY }],
        pointStyle: "triangle",
        pointRotation: 90,
        pointRadius: 8,
        backgroundColor: t.inkSoft,
        borderWidth: 0,
      },
    ],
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
        font: { size: 24, weight: "600" },
        padding: { top: 20, bottom: 14 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { min: -80, max: 1540, display: false },
      y: { min: -20, max: 800, display: false },
    },
    layout: { padding: { left: 20, right: 20, top: 10, bottom: 20 } },
  },
  plugins: [labelPlugin],
});
