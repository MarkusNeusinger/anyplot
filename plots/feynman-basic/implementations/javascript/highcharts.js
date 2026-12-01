// anyplot.ai
// feynman-basic: Feynman Diagram for Particle Interactions
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-20

const t = window.ANYPLOT_TOKENS;

// --- Data: gg -> H -> gamma gamma (gluon fusion through top-quark loops) ---
// Six vertices, eleven propagators. Coordinates are a schematic grid (time runs
// left to right); only which lines meet at which vertex carries meaning.
const A = { x: 3, y: 2.2 };   // top-quark triangle 1: gluon vertices A, B, Higgs vertex C
const B = { x: 3, y: -2.2 };
const C = { x: 5.4, y: 0 };
const D = { x: 8.6, y: 0 };   // top-quark triangle 2: Higgs vertex D, photon vertices E, F
const E = { x: 11, y: 2.2 };
const F = { x: 11, y: -2.2 };
const vertices = [A, B, C, D, E, F];

// style: straight | wavy | curly | dashed. Fermion arrows run A -> C -> B -> A
// and D -> E -> F -> D, one direction around each closed top-quark loop.
// off: label offset in px from the line midpoint.
const legs = [
  { from: { x: 0, y: 3.4 }, to: A, style: "curly", kind: 2, label: "g", off: { x: -4, y: -26 } },
  { from: { x: 0, y: -3.4 }, to: B, style: "curly", kind: 2, label: "g", off: { x: -4, y: 40 } },
  { from: A, to: C, style: "straight", kind: 0, label: "t", off: { x: 4, y: -24 }, arrow: true },
  { from: C, to: B, style: "straight", kind: 0, label: "t", off: { x: 4, y: 40 }, arrow: true },
  { from: B, to: A, style: "straight", kind: 0, label: "t", off: { x: -26, y: 8 }, arrow: true },
  { from: C, to: D, style: "dashed", kind: 3, label: "H", off: { x: 0, y: -22 } },
  { from: D, to: E, style: "straight", kind: 0, label: "t", off: { x: -24, y: -14 }, arrow: true },
  { from: E, to: F, style: "straight", kind: 0, label: "t", off: { x: 24, y: 8 }, arrow: true },
  { from: F, to: D, style: "straight", kind: 0, label: "t", off: { x: -24, y: 30 }, arrow: true },
  { from: E, to: { x: 14, y: 3.4 }, style: "wavy", kind: 1, label: "γ", off: { x: 6, y: -28 } },
  { from: F, to: { x: 14, y: -3.4 }, style: "wavy", kind: 1, label: "γ", off: { x: 6, y: 44 } },
];

// --- Helpers -----------------------------------------------------------------

function toPx(chart, point) {
  return {
    x: chart.xAxis[0].toPixels(point.x, false),
    y: chart.yAxis[0].toPixels(point.y, false),
  };
}

function straightPath(p1, p2) {
  return ["M", p1.x, p1.y, "L", p2.x, p2.y];
}

function wavyPath(p1, p2, amplitude, wavelengths) {
  const dx = p2.x - p1.x;
  const dy = p2.y - p1.y;
  const len = Math.sqrt(dx * dx + dy * dy);
  const ux = dx / len;
  const uy = dy / len;
  const nx = -uy;
  const ny = ux;
  const steps = 120;
  const path = ["M", p1.x, p1.y];
  for (let i = 1; i <= steps; i++) {
    const s = i / steps;
    const offset = amplitude * Math.sin(2 * Math.PI * wavelengths * s);
    path.push("L", p1.x + ux * len * s + nx * offset, p1.y + uy * len * s + ny * offset);
  }
  return path;
}

function curlyPath(p1, p2, amplitude, loops) {
  const dx = p2.x - p1.x;
  const dy = p2.y - p1.y;
  const len = Math.sqrt(dx * dx + dy * dy);
  const ux = dx / len;
  const uy = dy / len;
  const nx = -uy;
  const ny = ux;
  const steps = 160;
  const path = ["M", p1.x, p1.y];
  for (let i = 1; i <= steps; i++) {
    const s = i / steps;
    const along = len * s - amplitude * 0.6 * (1 - Math.cos(2 * Math.PI * loops * s));
    const normal = amplitude * Math.sin(2 * Math.PI * loops * s);
    path.push("L", p1.x + ux * along + nx * normal, p1.y + uy * along + ny * normal);
  }
  return path;
}

// Arrowhead centred on (cx, cy), pointing along `angle` (radians).
function arrowPath(cx, cy, angle, size) {
  const half = size * 0.55;
  const tipX = cx + size * 0.6 * Math.cos(angle);
  const tipY = cy + size * 0.6 * Math.sin(angle);
  const baseX = cx - size * 0.4 * Math.cos(angle);
  const baseY = cy - size * 0.4 * Math.sin(angle);
  const perp = angle + Math.PI / 2;
  const leftX = baseX + half * Math.cos(perp);
  const leftY = baseY + half * Math.sin(perp);
  const rightX = baseX - half * Math.cos(perp);
  const rightY = baseY - half * Math.sin(perp);
  return ["M", tipX, tipY, "L", leftX, leftY, "L", rightX, rightY, "Z"];
}

function drawDiagram(chart) {
  const renderer = chart.renderer;
  const group = renderer.g("feynman-diagram").add();

  legs.forEach((leg) => {
    const p1 = toPx(chart, leg.from);
    const p2 = toPx(chart, leg.to);
    const color = t.palette[leg.kind];

    // Straight and dashed lines are the chart's own series; only the wavy
    // photon and curly gluon shapes are drawn with the renderer.
    if (leg.style === "wavy") {
      renderer.path(wavyPath(p1, p2, 14, 5))
        .attr({ stroke: color, "stroke-width": 3, fill: "none", "stroke-linejoin": "round" }).add(group);
    } else if (leg.style === "curly") {
      renderer.path(curlyPath(p1, p2, 12, 6))
        .attr({ stroke: color, "stroke-width": 3, fill: "none", "stroke-linejoin": "round" }).add(group);
    }

    const mid = { x: (p1.x + p2.x) / 2, y: (p1.y + p2.y) / 2 };
    if (leg.arrow) {
      const angle = Math.atan2(p2.y - p1.y, p2.x - p1.x);
      renderer.path(arrowPath(mid.x, mid.y, angle, 20))
        .attr({ fill: color, stroke: "none" })
        .add(group);
    }

    renderer.text(leg.label, mid.x + leg.off.x, mid.y + leg.off.y)
      .attr({ align: "center" })
      .css({ color, fontSize: "22px", fontWeight: "600", fontStyle: "italic" })
      .add(group);
  });

  vertices.forEach((vertex) => {
    const p = toPx(chart, vertex);
    renderer.circle(p.x, p.y, 8).attr({ fill: t.ink, stroke: "none" }).add(group);
  });
}

// --- Chart ---------------------------------------------------------------
// Axes are used purely as the data-to-pixel coordinate system (hidden line,
// ticks, gridlines) — the diagram itself is drawn with the SVG renderer in
// the `load` event so lines/arrows can follow arbitrary particle-line
// geometry (straight with arrowheads, sine-wave photon) that no built-in
// series type expresses.
Highcharts.chart("container", {
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        drawDiagram(this);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "feynman-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    min: -0.5,
    max: 14.5,
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: "time →", style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: -4,
    max: 4,
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    layout: "horizontal",
    itemStyle: { color: t.inkSoft, fontSize: "16px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, enableMouseTracking: false, marker: { enabled: false } } },
  series: [
    {
      name: "Top quark (fermion, straight)",
      color: t.palette[0],
      lineWidth: 3,
      data: [[A.x, A.y], [C.x, C.y], [B.x, B.y], [A.x, A.y], null, [D.x, D.y], [E.x, E.y], [F.x, F.y], [D.x, D.y]],
    },
    { name: "Photon (γ, wavy)", color: t.palette[1], lineWidth: 3, data: [] },
    { name: "Gluon (g, curly)", color: t.palette[2], lineWidth: 3, data: [] },
    { name: "Higgs boson (H, dashed)", color: t.palette[3], lineWidth: 3, dashStyle: "Dash", data: [[C.x, C.y], [D.x, D.y]] },
  ],
});
