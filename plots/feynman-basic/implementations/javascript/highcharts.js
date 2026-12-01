// anyplot.ai
// feynman-basic: Feynman Diagram for Particle Interactions
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-01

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
// off: label offset from the line midpoint, in pixels (x right, y down).
const legs = [
  { from: { x: 0, y: 3.4 }, to: A, style: "curly", label: "g", off: { x: -4, y: -26 } },
  { from: { x: 0, y: -3.4 }, to: B, style: "curly", label: "g", off: { x: -4, y: 40 } },
  { from: A, to: C, style: "straight", label: "t", off: { x: 4, y: -24 } },
  { from: C, to: B, style: "straight", label: "t", off: { x: 4, y: 40 } },
  { from: B, to: A, style: "straight", label: "t", off: { x: -26, y: 8 } },
  { from: C, to: D, style: "dashed", label: "H", off: { x: 0, y: -22 } },
  { from: D, to: E, style: "straight", label: "t", off: { x: -24, y: -14 } },
  { from: E, to: F, style: "straight", label: "t", off: { x: 24, y: 8 } },
  { from: F, to: D, style: "straight", label: "t", off: { x: -24, y: 30 } },
  { from: E, to: { x: 14, y: 3.4 }, style: "wavy", label: "γ", off: { x: 6, y: -28 } },
  { from: F, to: { x: 14, y: -3.4 }, style: "wavy", label: "γ", off: { x: -14, y: 64 } },
];

// --- Helpers -----------------------------------------------------------------
// Shapes are built in a pixel-like space (PX pixels per axis unit), so waves
// and loops keep their proportions, then handed to the line series in axis units.
const PX = { x: 100, y: 94 };
const COLOR = { straight: t.palette[0], wavy: t.palette[1], curly: t.palette[2], dashed: t.palette[3] };
const KEY_NAME = {
  straight: "Top quark (fermion, straight)",
  wavy: "Photon (γ, wavy)",
  curly: "Gluon (g, curly)",
  dashed: "Higgs boson (H, dashed)",
};

const toPx = (p) => ({ x: p.x * PX.x, y: p.y * PX.y });
const toAxis = (p) => [p.x / PX.x, p.y / PX.y];

// Sine wave along p1 -> p2 (pixel space).
function wavyPoints(p1, p2, amplitude, waves) {
  const dx = p2.x - p1.x;
  const dy = p2.y - p1.y;
  const len = Math.hypot(dx, dy);
  const ux = dx / len;
  const uy = dy / len;
  return Array.from({ length: 121 }, (_, i) => {
    const s = i / 120;
    const off = amplitude * Math.sin(2 * Math.PI * waves * s);
    return { x: p1.x + ux * len * s - uy * off, y: p1.y + uy * len * s + ux * off };
  });
}

// Prolate cycloid along p1 -> p2: the line steps back each turn, so it loops.
function curlyPoints(p1, p2, radius, loops) {
  const dx = p2.x - p1.x;
  const dy = p2.y - p1.y;
  const len = Math.hypot(dx, dy);
  const ux = dx / len;
  const uy = dy / len;
  const pitch = len / (2 * Math.PI * loops);
  return Array.from({ length: 241 }, (_, i) => {
    const s = i / 240;
    const theta = 2 * Math.PI * loops * s;
    const along = pitch * theta + radius * Math.sin(theta) - radius * Math.sin(0);
    const normal = radius * (1 - Math.cos(theta));
    return { x: p1.x + ux * along - uy * normal, y: p1.y + uy * along + ux * normal };
  });
}

// Closed triangular arrowhead centred on `mid`, pointing along p1 -> p2.
function arrowPoints(p1, p2, mid, size) {
  const angle = Math.atan2(p2.y - p1.y, p2.x - p1.x);
  const at = (back, side) => ({
    x: mid.x + back * Math.cos(angle) - side * Math.sin(angle),
    y: mid.y + back * Math.sin(angle) + side * Math.cos(angle),
  });
  const tip = at(size * 0.6, 0);
  return [tip, at(-size * 0.4, size * 0.5), at(-size * 0.4, -size * 0.5), tip];
}

const polyline = (points) => points.map(toAxis);
const shapeOf = (leg, p1, p2) =>
  leg.style === "wavy" ? wavyPoints(p1, p2, 14, 5)
    : leg.style === "curly" ? curlyPoints(p1, p2, 17, 5)
      : [p1, p2];

// One null-separated polyline series per line style, plus arrowheads and labels.
const lineData = (style) =>
  legs.filter((l) => l.style === style).flatMap((l, i) => [
    ...(i ? [null] : []),
    ...polyline(shapeOf(l, toPx(l.from), toPx(l.to))),
  ]);

const arrowData = legs.filter((l) => l.style === "straight").flatMap((l, i) => {
  const p1 = toPx(l.from);
  const p2 = toPx(l.to);
  const mid = { x: (p1.x + p2.x) / 2, y: (p1.y + p2.y) / 2 };
  return [...(i ? [null] : []), ...polyline(arrowPoints(p1, p2, mid, 20))];
});

const labelData = legs.map((l) => {
  const p1 = toPx(l.from);
  const p2 = toPx(l.to);
  return {
    x: (p1.x + p2.x) / 2 / PX.x + l.off.x / PX.x,
    y: (p1.y + p2.y) / 2 / PX.y - (l.off.y - 8) / PX.y,
    name: l.label,
    dataLabels: { style: { color: COLOR[l.style] } },
  };
});

// Legend key: a sample of each particle's own line shape, drawn with the same
// builders as the diagram.
function keyGlyph(style) {
  const pts = style === "wavy" ? wavyPoints({ x: 2, y: 12 }, { x: 62, y: 12 }, 5, 2.5)
    : style === "curly" ? curlyPoints({ x: 2, y: 12 }, { x: 62, y: 12 }, 4.5, 4)
      : [{ x: 2, y: 12 }, { x: 62, y: 12 }];
  const d = style === "dashed"
    ? "M2,12h12M22,12h12M42,12h12M58,12h4"
    : pts.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join("");
  return `<svg width="64" height="24" style="vertical-align:middle;margin-right:8px"><path d="${d}" fill="none" stroke="${COLOR[style]}" stroke-width="3"/></svg>`;
}

// --- Plot ----------------------------------------------------------------
// Axes are only the coordinate system (hidden). Every line of the diagram is a
// native line series; the legend, vertex dots and particle symbols are
// the chart's own legend, scatter markers and data labels.
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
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
    useHTML: true,
    labelFormatter() {
      return keyGlyph(this.userOptions.custom.style) + this.name;
    },
    symbolWidth: 0,
    symbolPadding: 0,
    itemStyle: { color: t.inkSoft, fontSize: "16px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
    itemDistance: 28,
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
      enableMouseTracking: false,
      marker: { enabled: false },
      cropThreshold: Infinity,
      lineWidth: 3,
      linecap: "round",
    },
  },
  series: [
    {
      name: KEY_NAME.straight,
      color: COLOR.straight,
      data: lineData("straight"),
      custom: { style: "straight" },
    },
    { name: KEY_NAME.wavy, color: COLOR.wavy, data: lineData("wavy"), custom: { style: "wavy" } },
    { name: KEY_NAME.curly, color: COLOR.curly, data: lineData("curly"), custom: { style: "curly" } },
    {
      name: KEY_NAME.dashed,
      color: COLOR.dashed,
      dashStyle: "Dash",
      data: lineData("dashed"),
      custom: { style: "dashed" },
    },
    { name: "Fermion arrows", color: COLOR.straight, data: arrowData, showInLegend: false, lineWidth: 3 },
    {
      type: "scatter",
      name: "Vertices",
      showInLegend: false,
      lineWidth: 0,
      color: t.ink,
      marker: { enabled: true, symbol: "circle", radius: 8, lineWidth: 0 },
      data: vertices.map((v) => [v.x, v.y]),
    },
    {
      type: "scatter",
      name: "Particle symbols",
      showInLegend: false,
      lineWidth: 0,
      data: labelData,
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        style: { fontSize: "22px", fontWeight: "600", fontStyle: "italic", textOutline: "none" },
      },
    },
  ],
});
