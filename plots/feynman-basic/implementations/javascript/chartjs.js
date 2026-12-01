// anyplot.ai
// feynman-basic: Feynman Diagram for Particle Interactions
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03

const t = window.ANYPLOT_TOKENS;

// Imprint palette: fermion=green, photon=lavender, gluon=blue, scalar boson=ochre
const FERMION_COLOR = t.palette[0]; // #009E73
const PHOTON_COLOR  = t.palette[1]; // #C475FD
const GLUON_COLOR   = t.palette[2]; // #4467A3
const BOSON_COLOR   = t.palette[3]; // #BD8233

// One process, gg -> H -> gamma gamma, showing all four line types:
// gluons (curly) enter a top-quark loop, a Higgs (dashed) links it to a second
// top-quark loop, and photons (wavy) leave. Quark loops run in one direction.

const vertices = [
  { x: 2.6, y: 5.0 }, // A: g + t t̄ (top-left corner of loop 1)
  { x: 2.6, y: 2.0 }, // B: g + t t̄ (bottom-left corner of loop 1)
  { x: 4.4, y: 3.5 }, // C: t t̄ + H
  { x: 5.6, y: 3.5 }, // D: H + t t̄
  { x: 7.4, y: 5.0 }, // E: t t̄ + γ
  { x: 7.4, y: 2.0 }, // F: t t̄ + γ
];

const lines = [
  // incoming gluons
  { from: [0.8, 6.1], to: [2.6, 5.0], type: "gluon",   color: GLUON_COLOR,   arrowDir: "none",    label: "g", labelAt: [0.55, 6.25] },
  { from: [0.8, 0.9], to: [2.6, 2.0], type: "gluon",   color: GLUON_COLOR,   arrowDir: "none",    label: "g", labelAt: [0.55, 0.75] },
  // top-quark loop 1 (counter-clockwise)
  { from: [2.6, 5.0], to: [2.6, 2.0], type: "fermion", color: FERMION_COLOR, arrowDir: "forward", label: "t", labelAt: [2.4, 3.5] },
  { from: [2.6, 2.0], to: [4.4, 3.5], type: "fermion", color: FERMION_COLOR, arrowDir: "forward", label: "t", labelAt: [3.75, 2.6] },
  { from: [4.4, 3.5], to: [2.6, 5.0], type: "fermion", color: FERMION_COLOR, arrowDir: "forward", label: "t", labelAt: [3.75, 4.4] },
  // Higgs
  { from: [4.4, 3.5], to: [5.6, 3.5], type: "boson",   color: BOSON_COLOR,   arrowDir: "none",    label: "H", labelAt: [5.0, 3.85] },
  // top-quark loop 2 (counter-clockwise)
  { from: [5.6, 3.5], to: [7.4, 2.0], type: "fermion", color: FERMION_COLOR, arrowDir: "forward", label: "t", labelAt: [6.25, 2.6] },
  { from: [7.4, 2.0], to: [7.4, 5.0], type: "fermion", color: FERMION_COLOR, arrowDir: "forward", label: "t", labelAt: [7.6, 3.5] },
  { from: [7.4, 5.0], to: [5.6, 3.5], type: "fermion", color: FERMION_COLOR, arrowDir: "forward", label: "t", labelAt: [6.25, 4.4] },
  // outgoing photons
  { from: [7.4, 5.0], to: [9.4, 6.1], type: "photon",  color: PHOTON_COLOR,  arrowDir: "none",    label: "γ", labelAt: [9.6, 6.25] },
  { from: [7.4, 2.0], to: [9.4, 0.9], type: "photon",  color: PHOTON_COLOR,  arrowDir: "none",    label: "γ", labelAt: [9.6, 0.75] },
];

function toPx(chart, dx, dy) {
  return [chart.scales.x.getPixelForValue(dx), chart.scales.y.getPixelForValue(dy)];
}

function arrowHead(ctx, mx, my, ax, ay, bx, by, color, sz) {
  const angle = Math.atan2(by - ay, bx - ax);
  ctx.save();
  ctx.translate(mx, my);
  ctx.rotate(angle);
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(-sz, -sz * 0.38);
  ctx.lineTo(-sz,  sz * 0.38);
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();
  ctx.restore();
}

function fermionLine(ctx, x1, y1, x2, y2, color, lw, arrowDir) {
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.setLineDash([]);
  ctx.stroke();
  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2;
  if (arrowDir === "forward")  arrowHead(ctx, mx, my, x1, y1, x2, y2, color, 13);
  if (arrowDir === "backward") arrowHead(ctx, mx, my, x2, y2, x1, y1, color, 13);
  ctx.restore();
}

function photonLine(ctx, x1, y1, x2, y2, color, lw) {
  const dx = x2 - x1, dy = y2 - y1;
  const length = Math.sqrt(dx * dx + dy * dy);
  const angle  = Math.atan2(dy, dx);
  const amp = 10;
  const wl = length / Math.max(1, Math.round(length / 24));
  const steps = Math.ceil(length * 1.2);
  ctx.save();
  ctx.translate(x1, y1);
  ctx.rotate(angle);
  ctx.beginPath();
  ctx.moveTo(0, 0);
  for (let i = 1; i <= steps; i++) {
    const xp = (i / steps) * length;
    ctx.lineTo(xp, amp * Math.sin(2 * Math.PI * xp / wl));
  }
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.setLineDash([]);
  ctx.stroke();
  ctx.restore();
}

// Gluon: curly/looped line — series of semicircular arcs below the line axis
function gluonLine(ctx, x1, y1, x2, y2, color, lw) {
  const dx = x2 - x1, dy = y2 - y1;
  const length = Math.sqrt(dx * dx + dy * dy);
  const angle = Math.atan2(dy, dx);
  const loopR = 11;
  const nLoops = Math.max(4, Math.round(length / (2.2 * loopR)));
  const step = length / nLoops;
  const r = step / 2;

  ctx.save();
  ctx.translate(x1, y1);
  ctx.rotate(angle);
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.setLineDash([]);
  ctx.beginPath();
  for (let i = 0; i < nLoops; i++) {
    const cx = (i + 0.5) * step;
    // anticlockwise=true in canvas → loops droop below the line axis
    ctx.arc(cx, 0, r, Math.PI, 0, true);
  }
  ctx.stroke();
  ctx.restore();
}

// Scalar boson: dashed straight line
function bosonLine(ctx, x1, y1, x2, y2, color, lw) {
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.strokeStyle = color;
  ctx.lineWidth = lw;
  ctx.setLineDash([10, 7]);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.restore();
}

const feynmanPlugin = {
  id: "feynman",
  beforeDraw(chart) {
    const { ctx } = chart;
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, chart.width, chart.height);
  },
  afterDraw(chart) {
    const { ctx } = chart;
    ctx.save();

    const lw = 3.5;

    // Draw propagators
    lines.forEach(line => {
      const [x1, y1] = toPx(chart, line.from[0], line.from[1]);
      const [x2, y2] = toPx(chart, line.to[0],   line.to[1]);
      if      (line.type === "fermion") fermionLine(ctx, x1, y1, x2, y2, line.color, lw, line.arrowDir);
      else if (line.type === "photon")  photonLine( ctx, x1, y1, x2, y2, line.color, lw);
      else if (line.type === "gluon")   gluonLine(  ctx, x1, y1, x2, y2, line.color, lw);
      else if (line.type === "boson")   bosonLine(  ctx, x1, y1, x2, y2, line.color, lw);
    });

    // Vertex dots
    vertices.forEach(v => {
      const [px, py] = toPx(chart, v.x, v.y);
      ctx.beginPath();
      ctx.arc(px, py, 6, 0, 2 * Math.PI);
      ctx.fillStyle = t.ink;
      ctx.fill();
    });

    // Particle labels
    ctx.font = "bold 20px 'Helvetica Neue', Helvetica, Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    lines.forEach(line => {
      const [lx, ly] = toPx(chart, line.labelAt[0], line.labelAt[1]);
      ctx.fillStyle = line.color;
      ctx.fillText(line.label, lx, ly);
    });

    // Time direction indicator
    const [tx1, ty] = toPx(chart, 1.5, 0.4);
    const [tx2]     = toPx(chart, 8.5, 0.4);
    ctx.beginPath();
    ctx.moveTo(tx1, ty);
    ctx.lineTo(tx2 - 6, ty);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([5, 5]);
    ctx.stroke();
    ctx.setLineDash([]);
    arrowHead(ctx, tx2, ty, tx1, ty, tx2, ty, t.inkSoft, 8);
    ctx.font = "italic 18px 'Helvetica Neue', Helvetica, Arial, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText("time", (tx1 + tx2) / 2, ty + 8);

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [{
      data: [{ x: 0, y: 0 }, { x: 10, y: 7 }],
      pointRadius: 0,
      borderWidth: 0,
      backgroundColor: "transparent",
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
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
      x: { min: 0, max: 10, display: false },
      y: { min: 0, max: 7,  display: false },
    },
    layout: {
      padding: { left: 60, right: 60, top: 10, bottom: 30 },
    },
  },
  plugins: [feynmanPlugin],
});
