// anyplot.ai
// feynman-basic: Feynman Diagram for Particle Interactions
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// --- Helpers -----------------------------------------------------------------
// Shapes are built in a pixel-like space (PX pixels per axis unit), so waves
// and loops keep their proportions, then handed to the line series in axis units.
const PX = { x: 100, y: 94 };
const COLOR = { fermion: t.palette[0], photon: t.palette[1], gluon: t.palette[2], boson: t.palette[3] };
const KEY_NAME = {
  fermion: "Top quark (fermion, straight)",
  photon: "Photon (γ, wavy)",
  gluon: "Gluon (g, curly)",
  boson: "Higgs boson (H, dashed)",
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
    const along = pitch * theta + radius * Math.sin(theta);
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

// Legend key: a sample of each particle's own line shape, drawn with the same
// builders as the diagram.
function keyGlyph(type) {
  const a = { x: 2, y: 12 };
  const b = { x: 62, y: 12 };
  const pts = type === "photon" ? wavyPoints(a, b, 5, 2.5)
    : type === "gluon" ? curlyPoints(a, b, 4.5, 4)
      : [a, b];
  const d = type === "boson"
    ? "M2,12h12M22,12h12M42,12h12M58,12h4"
    : pts.map((p, i) => `${i ? "L" : "M"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join("");
  return `<svg width="64" height="24" style="vertical-align:middle;margin-right:8px"><path d="${d}" fill="none" stroke="${COLOR[type]}" stroke-width="3"/></svg>`;
}

// Constants
const ARROWED_TYPE = "fermion";  // the particle type drawn with direction arrows

// Columns: one row per propagator
const FROM = "From vertex";  // role: propagators
const TO = "To vertex";  // role: vertices
const TYPE = "Particle type";  // role: particles
const LABEL = "Particle symbol";  // role: extra
const OFFSET = "Label offset (px)";  // role: extra

// Data: gg -> H -> gamma gamma (gluon fusion through top-quark loops).
// Coordinates are a schematic grid (time runs left to right); only which lines
// meet at which vertex carries meaning. Vertices are the points shared by two
// or more propagators: A, B, C bound the first top-quark triangle (gluon
// vertices A, B, Higgs vertex C), D, E, F the second (Higgs vertex D, photon
// vertices E, F). Fermion arrows run A -> C -> B -> A and D -> E -> F -> D,
// one direction around each closed top-quark loop.
const A = { x: 3, y: 2.2 };
const B = { x: 3, y: -2.2 };
const C = { x: 5.4, y: 0 };
const D = { x: 8.6, y: 0 };
const E = { x: 11, y: 2.2 };
const F = { x: 11, y: -2.2 };
const data = [
  { [FROM]: { x: 0, y: 3.4 }, [TO]: A, [TYPE]: "gluon", [LABEL]: "g", [OFFSET]: { x: -4, y: -26 } },
  { [FROM]: { x: 0, y: -3.4 }, [TO]: B, [TYPE]: "gluon", [LABEL]: "g", [OFFSET]: { x: -4, y: 40 } },
  { [FROM]: A, [TO]: C, [TYPE]: "fermion", [LABEL]: "t", [OFFSET]: { x: 4, y: -24 } },
  { [FROM]: C, [TO]: B, [TYPE]: "fermion", [LABEL]: "t", [OFFSET]: { x: 4, y: 54 } },
  { [FROM]: B, [TO]: A, [TYPE]: "fermion", [LABEL]: "t", [OFFSET]: { x: -26, y: 8 } },
  { [FROM]: C, [TO]: D, [TYPE]: "boson", [LABEL]: "H", [OFFSET]: { x: 0, y: -22 } },
  { [FROM]: D, [TO]: E, [TYPE]: "fermion", [LABEL]: "t", [OFFSET]: { x: -24, y: -14 } },
  { [FROM]: E, [TO]: F, [TYPE]: "fermion", [LABEL]: "t", [OFFSET]: { x: 24, y: 8 } },
  { [FROM]: F, [TO]: D, [TYPE]: "fermion", [LABEL]: "t", [OFFSET]: { x: -24, y: 30 } },
  { [FROM]: E, [TO]: { x: 14, y: 3.4 }, [TYPE]: "photon", [LABEL]: "γ", [OFFSET]: { x: 6, y: -28 } },
  { [FROM]: F, [TO]: { x: 14, y: -3.4 }, [TYPE]: "photon", [LABEL]: "γ", [OFFSET]: { x: -14, y: 64 } },
];

// Plot: reads only data and the constants above
const polyline = (points) => points.map(toAxis);
const shapeOf = (d, p1, p2) =>
  d[TYPE] === "photon" ? wavyPoints(p1, p2, 14, 5)
    : d[TYPE] === "gluon" ? curlyPoints(p1, p2, 17, 5)
      : [p1, p2];

// Interaction points: the end points that two or more propagators share.
const endpoints = data.flatMap((d) => [d[FROM], d[TO]]);
const vertices = endpoints.filter(
  (p, i) => endpoints.findIndex((q) => q.x === p.x && q.y === p.y) === i
    && endpoints.filter((q) => q.x === p.x && q.y === p.y).length > 1,
);

// One null-separated polyline series per line style, plus arrowheads and labels.
const lineData = (type) =>
  data.filter((d) => d[TYPE] === type).flatMap((d, i) => [
    ...(i ? [null] : []),
    ...polyline(shapeOf(d, toPx(d[FROM]), toPx(d[TO]))),
  ]);

const arrowData = data.filter((d) => d[TYPE] === ARROWED_TYPE).flatMap((d, i) => {
  const p1 = toPx(d[FROM]);
  const p2 = toPx(d[TO]);
  const mid = { x: (p1.x + p2.x) / 2, y: (p1.y + p2.y) / 2 };
  return [...(i ? [null] : []), ...polyline(arrowPoints(p1, p2, mid, 20))];
});

const labelData = data.map((d) => {
  const p1 = toPx(d[FROM]);
  const p2 = toPx(d[TO]);
  return {
    x: (p1.x + p2.x) / 2 / PX.x + d[OFFSET].x / PX.x,
    y: (p1.y + p2.y) / 2 / PX.y - (d[OFFSET].y - 8) / PX.y,
    name: d[LABEL],
    dataLabels: { style: { color: COLOR[d[TYPE]] } },
  };
});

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
      return keyGlyph(this.userOptions.custom.type) + this.name;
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
      name: KEY_NAME.fermion,
      color: COLOR.fermion,
      data: lineData("fermion"),
      custom: { type: "fermion" },
    },
    { name: KEY_NAME.photon, color: COLOR.photon, data: lineData("photon"), custom: { type: "photon" } },
    { name: KEY_NAME.gluon, color: COLOR.gluon, data: lineData("gluon"), custom: { type: "gluon" } },
    {
      name: KEY_NAME.boson,
      color: COLOR.boson,
      dashStyle: "Dash",
      data: lineData("boson"),
      custom: { type: "boson" },
    },
    { name: "Fermion arrows", color: COLOR.fermion, data: arrowData, showInLegend: false },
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
